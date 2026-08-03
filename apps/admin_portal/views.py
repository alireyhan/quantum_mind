from rest_framework import generics, status, filters
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser
from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from django.db.models import Count, Sum, Q, Avg
from django.utils import timezone
from datetime import timedelta

from apps.sessions.models import TherapySession
from apps.intake.models import IntakeResponse
from apps.intake.serializers import IntakeResponseListSerializer, IntakeResponseSerializer
from apps.credits.models import CreditTransaction, CreditPackage, AppleIAPTransaction
from apps.credits.serializers import (
    CreditPackageSerializer,
    AppleIAPTransactionSerializer,
)
from apps.credits.services import CreditService
from apps.feedback.models import MoodEntry, SessionFeedback, TherapeuticProfile
from apps.feedback.serializers import (
    MoodEntrySerializer,
    SessionFeedbackSerializer,
    TherapeuticProfileSerializer,
)
from apps.programs.models import UserProgramEnrollment, TherapyProgram
from apps.programs.serializers import UserProgramEnrollmentSerializer, TherapyProgramSerializer

from .serializers import (
    AdminUserListSerializer,
    AdminUserDetailSerializer,
    AdminGrantCreditsSerializer,
    AdminSessionRefundSerializer,
    AdminTherapeuticProfileSerializer,
    AdminTherapySessionListSerializer,
    AdminTherapySessionSerializer,
    AdminCreditTransactionSerializer,
    AdminAssignFreeMinutesSerializer,
)
from .services import grant_free_minutes

User = get_user_model()


# ──────────────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────────────

def _user_qs_by_email(queryset, email):
    if email:
        return queryset.filter(user__email__icontains=email)
    return queryset


# ──────────────────────────────────────────────────────────────────────────────
# Users
# ──────────────────────────────────────────────────────────────────────────────

class AdminUserListView(generics.ListAPIView):
    """
    GET /api/admin/users/
    List all clients (users). Search by email/name, filter by active/premium,
    sort by date_joined/last_login.
    """
    serializer_class = AdminUserListSerializer
    permission_classes = [IsAdminUser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['email', 'first_name', 'last_name']
    ordering_fields = ['date_joined', 'last_login', 'email', 'purchased_credits']
    ordering = ['-date_joined']

    def get_queryset(self):
        qs = User.objects.annotate(session_count=Count('therapy_sessions'))

        is_active = self.request.query_params.get('is_active')
        if is_active is not None:
            qs = qs.filter(is_active=is_active.lower() in ('true', '1', 'yes'))

        is_premium = self.request.query_params.get('is_premium')
        if is_premium is not None:
            qs = qs.filter(is_premium=is_premium.lower() in ('true', '1', 'yes'))

        return qs


class AdminUserDetailView(generics.RetrieveAPIView):
    """
    GET /api/admin/users/<id>/
    Full client profile with all related data nested.
    """
    serializer_class = AdminUserDetailSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        return User.objects.prefetch_related(
            'therapy_sessions',
            'intakes',
            'credit_transactions',
            'mood_entries',
            'program_enrollments',
            'apple_iap_transactions',
        ).select_related('therapeutic_profile')


class AdminUserActivateView(APIView):
    """POST /api/admin/users/<id>/activate/"""
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        user.is_active = True
        user.save(update_fields=['is_active'])
        return Response({'ok': True, 'is_active': True}, status=status.HTTP_200_OK)


class AdminUserDeactivateView(APIView):
    """POST /api/admin/users/<id>/deactivate/"""
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        user.is_active = False
        user.save(update_fields=['is_active'])
        return Response({'ok': True, 'is_active': False}, status=status.HTTP_200_OK)


class AdminUserGrantCreditsView(APIView):
    """
    POST /api/admin/users/<id>/grant-credits/
    Grant free minutes to a user as a donation/bonus.
    Body: {"minutes": 30, "reason": "support refund"}
    """
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        serializer = AdminGrantCreditsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        minutes = serializer.validated_data['minutes']
        reason = serializer.validated_data.get('reason', '')

        grant_free_minutes(user, minutes, reason, request.user)

        return Response(
            {'ok': True, 'minutes_granted': minutes, 'user_id': user.id, 'email': user.email},
            status=status.HTTP_200_OK,
        )


class AdminAssignFreeMinutesView(APIView):
    """
    POST /api/admin/free-minutes/assign/
    Assign free minutes by email. Useful for admin quick-actions.
    Body: {"email": "client@example.com", "minutes": 30, "reason": "support refund"}
    """
    permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = AdminAssignFreeMinutesSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']
        minutes = serializer.validated_data['minutes']
        reason = serializer.validated_data.get('reason', '')

        user = get_object_or_404(User, email__iexact=email)
        grant_free_minutes(user, minutes, reason, request.user)

        return Response(
            {'ok': True, 'minutes_granted': minutes, 'user_id': user.id, 'email': user.email},
            status=status.HTTP_200_OK,
        )


# ──────────────────────────────────────────────────────────────────────────────
# User-specific drill-down lists
# ──────────────────────────────────────────────────────────────────────────────

class AdminUserSessionsListView(generics.ListAPIView):
    """GET /api/admin/users/<id>/sessions/"""
    serializer_class = AdminTherapySessionListSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        user = get_object_or_404(User, pk=self.kwargs['pk'])
        return TherapySession.objects.filter(user=user).order_by('-created_at')


class AdminUserIntakesListView(generics.ListAPIView):
    """GET /api/admin/users/<id>/intakes/"""
    serializer_class = IntakeResponseSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        user = get_object_or_404(User, pk=self.kwargs['pk'])
        return IntakeResponse.objects.filter(user=user).order_by('-created_at')


class AdminUserCreditsListView(generics.ListAPIView):
    """GET /api/admin/users/<id>/credits/"""
    serializer_class = AdminCreditTransactionSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        user = get_object_or_404(User, pk=self.kwargs['pk'])
        return CreditTransaction.objects.filter(user=user).order_by('-created_at')


class AdminUserMoodListView(generics.ListAPIView):
    """GET /api/admin/users/<id>/mood/"""
    serializer_class = MoodEntrySerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        user = get_object_or_404(User, pk=self.kwargs['pk'])
        return MoodEntry.objects.filter(user=user).order_by('-created_at')


class AdminUserFeedbackListView(generics.ListAPIView):
    """GET /api/admin/users/<id>/feedback/"""
    serializer_class = SessionFeedbackSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        user = get_object_or_404(User, pk=self.kwargs['pk'])
        return SessionFeedback.objects.filter(session__user=user).order_by('-created_at')


class AdminUserProfileView(APIView):
    """GET /api/admin/users/<id>/profile/"""
    permission_classes = [IsAdminUser]

    def get(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        profile, _ = TherapeuticProfile.objects.get_or_create(user=user)
        return Response(TherapeuticProfileSerializer(profile).data)


class AdminUserProgramsListView(generics.ListAPIView):
    """GET /api/admin/users/<id>/programs/"""
    serializer_class = UserProgramEnrollmentSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        user = get_object_or_404(User, pk=self.kwargs['pk'])
        return UserProgramEnrollment.objects.filter(user=user).select_related('program').prefetch_related('program__days')


class AdminUserAppleIAPListView(generics.ListAPIView):
    """GET /api/admin/users/<id>/apple-iap/"""
    serializer_class = AppleIAPTransactionSerializer
    permission_classes = [IsAdminUser]

    def get_queryset(self):
        user = get_object_or_404(User, pk=self.kwargs['pk'])
        return AppleIAPTransaction.objects.filter(user=user).order_by('-created_at')


# ──────────────────────────────────────────────────────────────────────────────
# Global admin lists
# ──────────────────────────────────────────────────────────────────────────────

class AdminSessionListView(generics.ListAPIView):
    """GET /api/admin/sessions/"""
    serializer_class = AdminTherapySessionListSerializer
    permission_classes = [IsAdminUser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['user__email', 'problem_category']
    ordering_fields = ['created_at', 'status', 'duration_minutes']
    ordering = ['-created_at']

    def get_queryset(self):
        qs = TherapySession.objects.all().select_related('user')

        status_filter = self.request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)

        category = self.request.query_params.get('problem_category')
        if category:
            qs = qs.filter(problem_category__icontains=category)

        is_hidden = self.request.query_params.get('is_hidden')
        if is_hidden is not None:
            qs = qs.filter(is_hidden=is_hidden.lower() in ('true', '1', 'yes'))

        user_email = self.request.query_params.get('user_email')
        if user_email:
            qs = qs.filter(user__email__icontains=user_email)

        return qs


class AdminSessionDetailView(generics.RetrieveAPIView):
    """GET /api/admin/sessions/<id>/"""
    serializer_class = AdminTherapySessionSerializer
    permission_classes = [IsAdminUser]
    queryset = TherapySession.objects.all().select_related('user', 'audio_asset')


class AdminSessionHideView(APIView):
    """POST /api/admin/sessions/<id>/hide/"""
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        session = get_object_or_404(TherapySession, pk=pk)
        session.is_hidden = True
        session.save(update_fields=['is_hidden', 'updated_at'])
        return Response({'ok': True, 'is_hidden': True}, status=status.HTTP_200_OK)


class AdminSessionUnhideView(APIView):
    """POST /api/admin/sessions/<id>/unhide/"""
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        session = get_object_or_404(TherapySession, pk=pk)
        session.is_hidden = False
        session.save(update_fields=['is_hidden', 'updated_at'])
        return Response({'ok': True, 'is_hidden': False}, status=status.HTTP_200_OK)


class AdminSessionRefundView(APIView):
    """
    POST /api/admin/sessions/<id>/refund/
    Refund the credits used by a session back to the user.
    Idempotent: fails if the session was already refunded.
    """
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        session = get_object_or_404(TherapySession, pk=pk)
        serializer = AdminSessionRefundSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if not session.credits_used:
            return Response(
                {'error': True, 'detail': 'Session has no credits to refund.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if CreditTransaction.objects.filter(session=session, transaction_type='refund').exists():
            return Response(
                {'error': True, 'detail': 'Session was already refunded.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        reason = serializer.validated_data.get('reason', 'Admin refund')
        credit_service = CreditService()
        credit_service.refund_credits(session.user, session, reason)

        return Response(
            {'ok': True, 'minutes_refunded': session.credits_used},
            status=status.HTTP_200_OK,
        )


class AdminCreditTransactionListView(generics.ListAPIView):
    """GET /api/admin/credits/transactions/"""
    serializer_class = AdminCreditTransactionSerializer
    permission_classes = [IsAdminUser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['user__email', 'description']
    ordering_fields = ['created_at', 'minutes_amount']
    ordering = ['-created_at']

    def get_queryset(self):
        qs = CreditTransaction.objects.all().select_related('user')

        tx_type = self.request.query_params.get('transaction_type')
        if tx_type:
            qs = qs.filter(transaction_type=tx_type)

        user_email = self.request.query_params.get('user_email')
        if user_email:
            qs = qs.filter(user__email__icontains=user_email)

        return qs


class AdminCreditPackageListView(generics.ListAPIView):
    """GET /api/admin/credits/packages/"""
    serializer_class = CreditPackageSerializer
    permission_classes = [IsAdminUser]
    queryset = CreditPackage.objects.all().order_by('sort_order', 'price_cents')


class AdminCreditPackageCreateView(generics.CreateAPIView):
    """POST /api/admin/credits/packages/"""
    serializer_class = CreditPackageSerializer
    permission_classes = [IsAdminUser]


class AdminCreditPackageUpdateView(generics.RetrieveUpdateAPIView):
    """GET/PATCH/PUT /api/admin/credits/packages/<id>/"""
    serializer_class = CreditPackageSerializer
    permission_classes = [IsAdminUser]
    queryset = CreditPackage.objects.all()


class AdminCreditPackageDeleteView(generics.DestroyAPIView):
    """DELETE /api/admin/credits/packages/<id>/delete/"""
    serializer_class = CreditPackageSerializer
    permission_classes = [IsAdminUser]
    queryset = CreditPackage.objects.all()


class AdminAppleIAPListView(generics.ListAPIView):
    """GET /api/admin/apple-iap/"""
    serializer_class = AppleIAPTransactionSerializer
    permission_classes = [IsAdminUser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['user__email', 'product_id', 'transaction_id']
    ordering_fields = ['created_at']
    ordering = ['-created_at']

    def get_queryset(self):
        qs = AppleIAPTransaction.objects.all().select_related('user', 'package')
        user_email = self.request.query_params.get('user_email')
        if user_email:
            qs = qs.filter(user__email__icontains=user_email)
        return qs


class AdminIntakeListView(generics.ListAPIView):
    """GET /api/admin/intakes/"""
    serializer_class = IntakeResponseSerializer
    permission_classes = [IsAdminUser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['user__email', 'main_issue', 'problem_category']
    ordering_fields = ['created_at']
    ordering = ['-created_at']

    def get_queryset(self):
        qs = IntakeResponse.objects.all().select_related('user')
        user_email = self.request.query_params.get('user_email')
        if user_email:
            qs = qs.filter(user__email__icontains=user_email)
        return qs


class AdminMoodListView(generics.ListAPIView):
    """GET /api/admin/mood/"""
    serializer_class = MoodEntrySerializer
    permission_classes = [IsAdminUser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['user__email']
    ordering_fields = ['created_at']
    ordering = ['-created_at']

    def get_queryset(self):
        qs = MoodEntry.objects.all().select_related('user')
        user_email = self.request.query_params.get('user_email')
        if user_email:
            qs = qs.filter(user__email__icontains=user_email)
        return qs


class AdminFeedbackListView(generics.ListAPIView):
    """GET /api/admin/feedback/"""
    serializer_class = SessionFeedbackSerializer
    permission_classes = [IsAdminUser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['session__user__email']
    ordering_fields = ['created_at']
    ordering = ['-created_at']

    def get_queryset(self):
        qs = SessionFeedback.objects.all().select_related('session', 'session__user')
        user_email = self.request.query_params.get('user_email')
        if user_email:
            qs = qs.filter(session__user__email__icontains=user_email)
        return qs


class AdminProgramEnrollmentListView(generics.ListAPIView):
    """GET /api/admin/programs/enrollments/"""
    serializer_class = UserProgramEnrollmentSerializer
    permission_classes = [IsAdminUser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['user__email', 'program__name']
    ordering_fields = ['created_at', 'current_day']
    ordering = ['-created_at']

    def get_queryset(self):
        qs = UserProgramEnrollment.objects.all().select_related('user', 'program').prefetch_related('program__days')

        status_filter = self.request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)

        user_email = self.request.query_params.get('user_email')
        if user_email:
            qs = qs.filter(user__email__icontains=user_email)

        return qs


class AdminTherapeuticProfileListView(generics.ListAPIView):
    """GET /api/admin/profiles/"""
    serializer_class = AdminTherapeuticProfileSerializer
    permission_classes = [IsAdminUser]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['user__email']
    ordering_fields = ['session_count', 'updated_at']
    ordering = ['-updated_at']

    def get_queryset(self):
        qs = TherapeuticProfile.objects.all().select_related('user')
        user_email = self.request.query_params.get('user_email')
        if user_email:
            qs = qs.filter(user__email__icontains=user_email)
        return qs


# ──────────────────────────────────────────────────────────────────────────────
# Analytics dashboard
# ──────────────────────────────────────────────────────────────────────────────

class AdminAnalyticsView(APIView):
    """GET /api/admin/analytics/"""
    permission_classes = [IsAdminUser]

    def get(self, request):
        now = timezone.now()
        today = now.date()
        week_ago = now - timedelta(days=7)
        month_ago = now - timedelta(days=30)

        users = User.objects.all()
        total_users = users.count()
        active_users = users.filter(is_active=True).count()
        premium_users = users.filter(is_premium=True).count()

        users_today = users.filter(date_joined__date=today).count()
        users_this_week = users.filter(date_joined__gte=week_ago).count()
        users_this_month = users.filter(date_joined__gte=month_ago).count()

        sessions = TherapySession.objects.all()
        total_sessions = sessions.count()
        sessions_today = sessions.filter(created_at__date=today).count()
        sessions_this_week = sessions.filter(created_at__gte=week_ago).count()
        sessions_this_month = sessions.filter(created_at__gte=month_ago).count()
        completed_sessions = sessions.filter(status=TherapySession.STATUS_COMPLETED).count()
        failed_sessions = sessions.filter(status=TherapySession.STATUS_FAILED).count()
        pending_sessions = sessions.filter(status=TherapySession.STATUS_PENDING).count()
        generating_sessions = sessions.filter(
            status__in=[TherapySession.STATUS_GENERATING_SCRIPT, TherapySession.STATUS_GENERATING_AUDIO]
        ).count()

        minutes_consumed = sessions.filter(
            status=TherapySession.STATUS_COMPLETED
        ).aggregate(total=Sum('credits_used'))['total'] or 0

        transactions = CreditTransaction.objects.all()
        total_purchased = transactions.filter(
            transaction_type='purchase', minutes_amount__gt=0
        ).aggregate(total=Sum('minutes_amount'))['total'] or 0
        total_bonus = transactions.filter(
            transaction_type='bonus', minutes_amount__gt=0
        ).aggregate(total=Sum('minutes_amount'))['total'] or 0
        total_refunded = transactions.filter(
            transaction_type='refund', minutes_amount__gt=0
        ).aggregate(total=Sum('minutes_amount'))['total'] or 0
        total_used = transactions.filter(
            minutes_amount__lt=0
        ).aggregate(total=Sum('minutes_amount'))['total'] or 0  # negative number

        top_problem_categories = list(
            sessions.exclude(problem_category='').values('problem_category').annotate(
                count=Count('id')
            ).order_by('-count')[:10]
        )

        enrollments = UserProgramEnrollment.objects.all()
        enrollment_statuses = list(
            enrollments.values('status').annotate(count=Count('id')).order_by('status')
        )

        mood_entries = MoodEntry.objects.all()
        mood_count = mood_entries.count()
        avg_mood_before = mood_entries.aggregate(avg=Avg('mood_before'))['avg']
        avg_mood_after = mood_entries.filter(mood_after__isnull=False).aggregate(avg=Avg('mood_after'))['avg']

        credit_packages = CreditPackageSerializer(
            CreditPackage.objects.all().order_by('sort_order', 'price_cents'), many=True
        ).data

        return Response({
            'generated_at': now,
            'users': {
                'total': total_users,
                'active': active_users,
                'premium': premium_users,
                'new_today': users_today,
                'new_this_week': users_this_week,
                'new_this_month': users_this_month,
            },
            'sessions': {
                'total': total_sessions,
                'today': sessions_today,
                'this_week': sessions_this_week,
                'this_month': sessions_this_month,
                'completed': completed_sessions,
                'failed': failed_sessions,
                'pending': pending_sessions,
                'generating': generating_sessions,
                'minutes_consumed': minutes_consumed,
                'top_problem_categories': top_problem_categories,
            },
            'credits': {
                'total_purchased_minutes': total_purchased,
                'total_bonus_minutes': total_bonus,
                'total_refunded_minutes': total_refunded,
                'total_used_minutes': abs(total_used),
                'packages': credit_packages,
            },
            'programs': {
                'total_enrollments': enrollments.count(),
                'enrollment_statuses': enrollment_statuses,
            },
            'mood': {
                'total_entries': mood_count,
                'average_mood_before': round(avg_mood_before, 2) if avg_mood_before else None,
                'average_mood_after': round(avg_mood_after, 2) if avg_mood_after else None,
            },
        })
