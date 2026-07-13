from rest_framework import serializers
from .models import CreditTransaction, CreditPackage, AppleIAPTransaction


class CreditTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CreditTransaction
        fields = [
            'id', 'transaction_type', 'minutes_amount',
            'description', 'session_id', 'created_at',
        ]
        read_only_fields = fields


class CreditPackageSerializer(serializers.ModelSerializer):
    price_dollars = serializers.FloatField(read_only=True)

    class Meta:
        model = CreditPackage
        fields = [
            'id', 'name', 'minutes', 'price_cents', 'price_dollars',
            'apple_product_id', 'sort_order',
        ]


class CreditBalanceSerializer(serializers.Serializer):
    free_minutes_total = serializers.IntegerField()
    free_minutes_used = serializers.IntegerField()
    free_minutes_remaining = serializers.IntegerField()
    purchased_credits = serializers.IntegerField()
    total_available = serializers.IntegerField()


class StripePaymentVerifySerializer(serializers.Serializer):
    stripe_session_id = serializers.CharField()
    package_id = serializers.IntegerField()


class AppleReceiptVerifySerializer(serializers.Serializer):
    receipt_data = serializers.CharField(
        help_text='Base64-encoded Apple App Store receipt data.'
    )
    package_id = serializers.IntegerField(
        help_text='Internal credit package ID being purchased.'
    )


class AppleIAPTransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AppleIAPTransaction
        fields = [
            'id', 'package_id', 'transaction_id', 'original_transaction_id',
            'product_id', 'quantity', 'environment', 'created_at',
        ]
        read_only_fields = fields
