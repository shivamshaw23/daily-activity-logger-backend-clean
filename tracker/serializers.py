from decimal import Decimal

from rest_framework import serializers
from .models import DailyRecord, DailyScoreSummary, NotificationTime, ScoreSection, SectionScore, TrackingParameter, TrackingSection, UserGoal, UserSectionToggle
from datetime import date, timedelta

class DailyRecordSerializer(serializers.ModelSerializer):
    daily_record_id = serializers.UUIDField(read_only=True)
    date = serializers.DateField(format='%Y-%m-%d')
    
    class Meta:
        model = DailyRecord
        fields = ['daily_record_id', 'date']

class DailyRecordCreateSerializer(serializers.Serializer):
    """Serializer for creating/getting daily records"""
    date = serializers.DateField(required=False, format='%Y-%m-%d')
    
    def validate_date(self, value):
        """Ensure date is within reasonable limits"""
        today = date.today()
        max_future_date = today + timedelta(days=7)  # Allow up to 7 days in future
        
        if value > max_future_date:
            raise serializers.ValidationError(
                f"Date cannot be more than 7 days in the future. Maximum date: {max_future_date}"
            )
        
        # Optional: Prevent very old dates (1 year back)
        min_date = today - timedelta(days=365)
        if value < min_date:
            raise serializers.ValidationError(
                f"Date cannot be more than 1 year in the past. Minimum date: {min_date}"
            )
            
        return value

class DailyRecordDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for daily record responses"""
    daily_record_id = serializers.UUIDField(read_only=True)
    date = serializers.DateField(format='%Y-%m-%d', read_only=True)
    is_today = serializers.BooleanField(read_only=True)
    age_in_days = serializers.IntegerField(read_only=True)
    response_count = serializers.SerializerMethodField()
    
    class Meta:
        model = DailyRecord
        fields = ['daily_record_id', 'date', 'is_today', 'age_in_days', 'response_count']
    
    def get_response_count(self, obj):
        """Get the number of responses for this daily record"""
        return obj.responses.count()

class DailyRecordDaysSerializer(serializers.ModelSerializer):
    """Serializer for listing days with their UUIDs"""
    daily_record_id = serializers.UUIDField(read_only=True)
    date = serializers.DateField(format='%Y-%m-%d', read_only=True)
    
    class Meta:
        model = DailyRecord
        fields = ['daily_record_id', 'date']


class ScoreSectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ScoreSection
        fields = [
            'id',
            'name',
            'is_active',
            'required_for_consistency',
        ]


class SectionScoreSerializer(serializers.ModelSerializer):
    section_id = serializers.IntegerField(source='section.id', read_only=True)
    section_name = serializers.CharField(source='section_name_snapshot', read_only=True)
    date = serializers.DateField(source='daily_record.date', format='%Y-%m-%d', read_only=True)
    daily_record_id = serializers.UUIDField(source='daily_record.daily_record_id', read_only=True)
    score = serializers.SerializerMethodField()
    saved_at = serializers.DateTimeField(source='updated_at', read_only=True)

    class Meta:
        model = SectionScore
        fields = [
            'id',
            'daily_record_id',
            'section_id',
            'section_name',
            'score',
            'date',
            'created_at',
            'updated_at',
            'saved_at',
        ]
        read_only_fields = [
            'id',
            'daily_record_id',
            'section_id',
            'section_name',
            'date',
            'created_at',
            'updated_at',
            'saved_at',
        ]

    def get_score(self, obj):
        if obj.score is None:
            return None
        return float(obj.score)


class SectionScoreWriteSerializer(serializers.Serializer):
    section_id = serializers.IntegerField(required=False)
    date = serializers.DateField(required=False, format='%Y-%m-%d')
    score = serializers.DecimalField(
        max_digits=4,
        decimal_places=2,
        allow_null=True,
        min_value=Decimal('0'),
        max_value=Decimal('10'),
        coerce_to_string=False,
    )


class DailyScoreSummarySerializer(serializers.ModelSerializer):
    date = serializers.DateField(source='daily_record.date', format='%Y-%m-%d', read_only=True)
    daily_record_id = serializers.UUIDField(source='daily_record.daily_record_id', read_only=True)
    wellness_score = serializers.SerializerMethodField()
    consistency_score = serializers.SerializerMethodField()

    class Meta:
        model = DailyScoreSummary
        fields = [
            'daily_record_id',
            'date',
            'wellness_score',
            'consistency_score',
            'filled_sections_count',
            'required_sections_count',
            'created_at',
            'updated_at',
        ]

    def get_wellness_score(self, obj):
        if obj.wellness_score is None:
            return None
        return float(obj.wellness_score)

    def get_consistency_score(self, obj):
        if obj.consistency_score is None:
            return None
        return float(obj.consistency_score)


class NotificationTimeSerializer(serializers.ModelSerializer):
    time = serializers.TimeField(format='%H:%M')
    date = serializers.DateField(required=False, allow_null=True, format='%Y-%m-%d')

    class Meta:
        model = NotificationTime
        fields = ['id', 'time', 'date', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class TrackingPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = TrackingParameter
        fields = ['id', 'name', 'is_active']
        read_only_fields = ['id', 'is_active']


class TrackingSectionSerializer(serializers.ModelSerializer):
    preferences = TrackingPreferenceSerializer(source='parameters', many=True, read_only=True)

    class Meta:
        model = TrackingSection
        fields = ['id', 'name', 'is_active', 'preferences', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class UserSectionToggleSerializer(serializers.ModelSerializer):
    section_id = serializers.IntegerField(source='section.id', read_only=True)
    section_name = serializers.CharField(source='section.name', read_only=True)

    class Meta:
        model = UserSectionToggle
        fields = ['section_id', 'section_name', 'is_enabled', 'created_at', 'updated_at']
        read_only_fields = ['section_id', 'section_name', 'created_at', 'updated_at']


class UserSectionToggleWriteSerializer(serializers.Serializer):
    section_id = serializers.IntegerField()
    is_enabled = serializers.BooleanField(required=True)


class UserGoalSerializer(serializers.ModelSerializer):
    preference_id = serializers.IntegerField(source='parameter.id', read_only=True)
    preference_name = serializers.CharField(source='parameter.name', read_only=True)
    section_name = serializers.CharField(source='parameter.section.name', read_only=True)

    class Meta:
        model = UserGoal
        fields = [
            'preference_id', 'preference_name',
            'section_name',
            'goal_value',
            'created_at', 'updated_at',
        ]
        read_only_fields = [
            'preference_id', 'preference_name',
            'section_name',
            'created_at', 'updated_at',
        ]


class UserGoalWriteSerializer(serializers.Serializer):
    preference_id = serializers.IntegerField()
    goal_value = serializers.CharField(required=False, allow_blank=True, default='')


class UserGoalBulkWriteSerializer(serializers.Serializer):
    goals = UserGoalWriteSerializer(many=True)
