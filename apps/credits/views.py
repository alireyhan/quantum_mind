from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from django.conf import settings
from django.db import transaction
import requests
import stripe
from .models import CreditTransaction, CreditPackage, AppleIAPTransaction
from .serializers import (
    CreditTransactionSerializer,
    CreditPackageSerializer,
    CreditBalanceSerializer,
    StripePaymentVerifySerializer,
    AppleReceiptVerifySerializer,
)
from .services import CreditService


class CreditBalanceView(APIView):
    """GET /api/credits/balance/ — Return the user's current credit balance."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        free_remaining = max(0, settings.FREE_TIER_MINUTES - user.free_minutes_used)
        data = {
            'free_minutes_total': settings.FREE_TIER_MINUTES,
            'free_minutes_used': user.free_minutes_used,
            'free_minutes_remaining': free_remaining,
            'purchased_credits': user.purchased_credits,
            'total_available': free_remaining + user.purchased_credits,
        }
        serializer = CreditBalanceSerializer(data)
        return Response(serializer.data)


class CreditTransactionListView(generics.ListAPIView):
    """GET /api/credits/transactions/ — Paginated credit transaction history."""
    serializer_class = CreditTransactionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return CreditTransaction.objects.filter(user=self.request.user)


class CreditPackageListView(generics.ListAPIView):
    """GET /api/credits/packages/ — List available credit packages for purchase."""
    serializer_class = CreditPackageSerializer
    permission_classes = [IsAuthenticated]
    queryset = CreditPackage.objects.filter(is_active=True)


class VerifyStripePaymentView(APIView):
    """POST /api/credits/verify-payment/ — Verify a Stripe Checkout Session or
    PaymentIntent and add purchased credits to the user's account.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = StripePaymentVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        stripe_session_id = serializer.validated_data['stripe_session_id']
        package_id = serializer.validated_data['package_id']

        try:
            package = CreditPackage.objects.get(id=package_id, is_active=True)
        except CreditPackage.DoesNotExist:
            return Response({'error': True, 'detail': 'Invalid package.'}, status=status.HTTP_400_BAD_REQUEST)

        if not settings.STRIPE_SECRET_KEY:
            return Response({'error': True, 'detail': 'Stripe not configured on server.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        stripe.api_key = settings.STRIPE_SECRET_KEY

        payment_completed = False
        if stripe_session_id.startswith('cs_'):
            try:
                session = stripe.checkout.Session.retrieve(stripe_session_id)
                payment_status = getattr(session, 'payment_status', None)
                if payment_status == 'paid' or getattr(session, 'status', None) == 'complete':
                    payment_completed = True
                else:
                    # Try verifying the PaymentIntent as a fallback
                    payment_intent_id = getattr(session, 'payment_intent', None)
                    if payment_intent_id:
                        intent = stripe.PaymentIntent.retrieve(payment_intent_id)
                        if intent.status == 'succeeded':
                            payment_completed = True
            except Exception as e:
                return Response({'error': True, 'detail': f'Stripe lookup failed: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)
        elif stripe_session_id.startswith('pi_'):
            try:
                intent = stripe.PaymentIntent.retrieve(stripe_session_id)
                if intent.status == 'succeeded':
                    payment_completed = True
            except Exception as e:
                return Response({'error': True, 'detail': f'Stripe lookup failed: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)
        else:
            return Response({'error': True, 'detail': 'Invalid Stripe ID format. Must start with cs_ or pi_.'}, status=status.HTTP_400_BAD_REQUEST)

        if not payment_completed:
            return Response({'error': True, 'detail': 'Payment not completed.'}, status=status.HTTP_400_BAD_REQUEST)

        # Add purchased credits
        credit_service = CreditService()
        credit_service.add_credits(
            request.user,
            package.minutes,
            transaction_type='purchase',
            description=f'Purchase via Stripe ID {stripe_session_id} (package {package.id})',
        )

        return Response({'ok': True, 'minutes_added': package.minutes}, status=status.HTTP_200_OK)


class VerifyApplePurchaseView(APIView):
    """POST /api/credits/verify-apple-purchase/ — Verify an Apple App Store
    receipt and add purchased credits to the user's account.
    """
    permission_classes = [IsAuthenticated]

    APPLE_VERIFY_URL_PRODUCTION = 'https://buy.itunes.apple.com/verifyReceipt'
    APPLE_VERIFY_URL_SANDBOX = 'https://sandbox.itunes.apple.com/verifyReceipt'

    def post(self, request):
        serializer = AppleReceiptVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        receipt_data = serializer.validated_data['receipt_data']
        package_id = serializer.validated_data['package_id']

        try:
            package = CreditPackage.objects.get(id=package_id, is_active=True)
        except CreditPackage.DoesNotExist:
            return Response({'error': True, 'detail': 'Invalid package.'}, status=status.HTTP_400_BAD_REQUEST)

        if not package.apple_product_id:
            return Response(
                {'error': True, 'detail': 'This package is not configured for Apple In-App Purchase.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Verify receipt with Apple
        apple_response, environment = self._verify_receipt_with_apple(receipt_data)
        if not apple_response:
            return Response(
                {'error': True, 'detail': 'Unable to verify receipt with Apple.'},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        status_code = apple_response.get('status')
        if status_code != 0:
            return Response(
                {'error': True, 'detail': f'Apple receipt verification failed (status {status_code}).'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Find a matching in_app transaction for this package's Apple product ID
        in_app_purchases = apple_response.get('receipt', {}).get('in_app', [])
        matching_purchases = [
            item for item in in_app_purchases
            if item.get('product_id') == package.apple_product_id
        ]

        if not matching_purchases:
            return Response(
                {'error': True, 'detail': f'No purchase found for product ID {package.apple_product_id}.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Use the most recent matching purchase
        purchase = max(matching_purchases, key=lambda item: int(item.get('purchase_date_ms', 0)))

        original_transaction_id = purchase.get('original_transaction_id')
        transaction_id = purchase.get('transaction_id')
        product_id = purchase.get('product_id')
        quantity = int(purchase.get('quantity', 1))

        if not original_transaction_id:
            return Response(
                {'error': True, 'detail': 'Invalid Apple receipt: missing original_transaction_id.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Idempotency: prevent granting credits twice for the same Apple transaction
        if AppleIAPTransaction.objects.filter(original_transaction_id=original_transaction_id).exists():
            return Response(
                {'error': True, 'detail': 'This purchase has already been credited.'},
                status=status.HTTP_409_CONFLICT,
            )

        # Grant credits atomically
        with transaction.atomic():
            AppleIAPTransaction.objects.create(
                user=request.user,
                package=package,
                transaction_id=transaction_id,
                original_transaction_id=original_transaction_id,
                product_id=product_id,
                quantity=quantity,
                environment=environment,
                receipt_data=receipt_data,
            )

            credit_service = CreditService()
            credit_service.add_credits(
                request.user,
                package.minutes,
                transaction_type='purchase',
                description=f'Apple IAP purchase {product_id} (tx {transaction_id})',
            )

        return Response(
            {'ok': True, 'minutes_added': package.minutes, 'product_id': product_id},
            status=status.HTTP_200_OK,
        )

    def _verify_receipt_with_apple(self, receipt_data):
        """Send receipt to Apple. Try production first, fallback to sandbox on 21007."""
        payload = {'receipt-data': receipt_data}
        if getattr(settings, 'APPLE_SHARED_SECRET', None):
            payload['password'] = settings.APPLE_SHARED_SECRET

        try:
            response = requests.post(
                self.APPLE_VERIFY_URL_PRODUCTION,
                json=payload,
                timeout=20,
            )
            response.raise_for_status()
            data = response.json()
        except requests.RequestException:
            return None, None

        status_code = data.get('status')

        # 21007 = sandbox receipt sent to production
        if status_code == 21007:
            try:
                response = requests.post(
                    self.APPLE_VERIFY_URL_SANDBOX,
                    json=payload,
                    timeout=20,
                )
                response.raise_for_status()
                data = response.json()
                return data, 'Sandbox'
            except requests.RequestException:
                return None, None

        environment = data.get('environment', 'Production')
        return data, environment
