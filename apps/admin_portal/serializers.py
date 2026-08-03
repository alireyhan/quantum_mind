from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.conf import settings
from django.core.exceptions import ObjectDoesNotExist

from apps.sessions.serializers import TherapySessionListSerializer, TherapySessionSerializer
from apps.intake.serializers import IntakeResponseListSerializer, IntakeResponseSerializer
from apps.credits.serializers import CreditTransactionSerializer, AppleIAPTransactionSerializer
from apps.feedback.serializers import (
    MoodEntrySerializer,
    SessionFeedbackSerializer,
    TherapeuticProfileSerializer,
)
from apps.programs.serializers import UserProgramEnrollmentSerializer

User = get_user_model()


class AdminUserListSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    available_credits = serializers.SerializerMethodField()
    free_minutes_remaining = serializers.SerializerMethodField()
    session_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'email', 'first_name', 'last_name', 'full_name',
            'age', 'is_active', 'is_premium',
            'free_minutes_used', 'purchased_credits',
            'available_credits', 'free_minutes_remaining',
            'session_count', 'last_login', 'date_joined',
        ]
        read_only_fields = fields

    def get_available_credits(self, obj):
        free_remaining = max(0, settings.FREE_TIER_MINUTES - obj.free_minutes_used)
        return free_remaining + obj.purchased_credits

    def get_free_minutes_remaining(self, obj):
        return max(0, settings.FREE_TIER_MINUTES - obj.free_minutes_used)


class AdminUserDetailSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    available_credits = serializers.SerializerMethodField()
    free_minutes_remaining = serializers.SerializerMethodField()
    sessions = serializers.SerializerMethodField()
    intakes = serializers.SerializerMethodField()
    credit_transactions = serializers.SerializerMethodField()
    mood_entries = serializers.SerializerMethodField()
    feedback = serializers.SerializerMethodField()
    therapeutic_profile = serializers.SerializerMethodField()
    program_enrollments = serializers.SerializerMethodField()
    apple_iap_transactions = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'email', 'first_name', 'last_name', 'full_name',
            'age', 'occupation', 'pronouns',
            'is_active', 'is_staff', 'is_superuser',
            'is_premium', 'premium_expires_at',
            'date_joined', 'last_login',
            'free_minutes_used', 'purchased_credits',
            'available_credits', 'free_minutes_remaining',
            'sessions', 'intakes', 'credit_transactions', 'mood_entries',
            'feedback', 'therapeutic_profile', 'program_enrollments',
            'apple_iap_transactions',
        ]
        read_only_fields = fields

    def get_available_credits(self, obj):
        free_remaining = max(0, settings.FREE_TIER_MINUTES - obj.free_minutes_used)
        return free_remaining + obj.purchased_credits

    def get_free_minutes_remaining(self, obj):
        return max(0, settings.FREE_TIER_MINUTES - obj.free_minutes_used)

    def get_sessions(self, obj):
        from .serializers import AdminTherapySessionListSerializer
        return AdminTherapySessionListSerializer(
            obj.therapy_sessions.all().order_by('-created_at'), many=True
        ).data

    def get_intakes(self, obj):
        return IntakeResponseListSerializer(
            obj.intakes.all().order_by('-created_at'), many=True
        ).data

    def get_credit_transactions(self, obj):
        from .serializers import AdminCreditTransactionSerializer
        return AdminCreditTransactionSerializer(
            obj.credit_transactions.all().order_by('-created_at'), many=True
        ).data

    def get_mood_entries(self, obj):
        return MoodEntrySerializer(
            obj.mood_entries.all().order_by('-created_at'), many=True
        ).data

    def get_feedback(self, obj):
        from apps.feedback.models import SessionFeedback
        feedbacks = SessionFeedback.objects.filter(
            session__user=obj
        ).select_related('session').order_by('-created_at')
        return SessionFeedbackSerializer(feedbacks, many=True).data

    def get_therapeutic_profile(self, obj):
        try:
            profile = obj.therapeutic_profile
        except ObjectDoesNotExist:
            return None
        if profile:
            return TherapeuticProfileSerializer(profile).data
        return None

    def get_program_enrollments(self, obj):
        return UserProgramEnrollmentSerializer(
            obj.program_enrollments.all().select_related('program').prefetch_related('program__days'),
            many=True,
        ).data

    def get_apple_iap_transactions(self, obj):
        return AppleIAPTransactionSerializer(
            obj.apple_iap_transactions.all().order_by('-created_at'), many=True
        ).data


class AdminUserStatusSerializer(serializers.Serializer):
    is_active = serializers.BooleanField()


class AdminGrantCreditsSerializer(serializers.Serializer):
    minutes = serializers.IntegerField(min_value=1, max_value=10000)
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True)

    def validate_minutes(self, value):
        if value < 1:
            raise serializers.ValidationError('Minutes must be at least 1.')
        return value


class AdminSessionRefundSerializer(serializers.Serializer):
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True)


class AdminTherapySessionListSerializer(TherapySessionListSerializer):
    """Session list with user info for admin tables."""
    user_id = serializers.IntegerField(source='user_id', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)

    class Meta(TherapySessionListSerializer.Meta):
        fields = TherapySessionListSerializer.Meta.fields + ['user_id', 'user_email']


class AdminTherapySessionSerializer(TherapySessionSerializer):
    """Session detail with user info for admin tables."""
    user_id = serializers.IntegerField(source='user_id', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)

    class Meta(TherapySessionSerializer.Meta):
        fields = TherapySessionSerializer.Meta.fields + ['user_id', 'user_email']


class AdminCreditTransactionSerializer(CreditTransactionSerializer):
    """Credit ledger entry with user info for admin tables."""
    user_id = serializers.IntegerField(source='user_id', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)

    class Meta(CreditTransactionSerializer.Meta):
        fields = CreditTransactionSerializer.Meta.fields + ['user_id', 'user_email']


class AdminAssignFreeMinutesSerializer(serializers.Serializer):
    email = serializers.EmailField()
    minutes = serializers.IntegerField(min_value=1, max_value=10000)
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True)

    def validate_minutes(self, value):
        if value < 1:
            raise serializers.ValidationError('Minutes must be at least 1.')
        return value


class AdminTherapeuticProfileSerializer(TherapeuticProfileSerializer):
    user_id = serializers.IntegerField(source='user_id', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)

    class Meta(TherapeuticProfileSerializer.Meta):
        fields = ['user_id', 'user_email'] + list(TherapeuticProfileSerializer.Meta.fields)
