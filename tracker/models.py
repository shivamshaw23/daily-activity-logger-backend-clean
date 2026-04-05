import uuid
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta

User = get_user_model()

class DailyRecord(models.Model):
    daily_record_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='daily_records')
    date = models.DateField()  # Date provided by the user
    
    class Meta:
        unique_together = ['user', 'date']  # Ensure one record per user per day
        ordering = ['-date']  # Order by date descending (newest first)

    def __str__(self):
        return f"{self.user.username} - {self.date} - {self.daily_record_id}"
    
    @property
    def is_today(self):
        """Check if this record is for today"""
        return self.date == timezone.now().date()
    
    @property
    def age_in_days(self):
        """Get how many days ago this record was created"""
        return (timezone.now().date() - self.date).days
    
    def get_response_count(self):
        """Get the number of responses for this daily record"""
        return self.responses.count()
    
    @classmethod
    def get_recent_records(cls, user, days=7):
        """Get recent records for a user"""
        since_date = timezone.now().date() - timedelta(days=days)
        return cls.objects.filter(
            user=user,
            date__gte=since_date
        ).order_by('-date')


class ScoreSection(models.Model):
    name = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)
    required_for_consistency = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class SectionScore(models.Model):
    daily_record = models.ForeignKey(
        DailyRecord,
        on_delete=models.CASCADE,
        related_name='section_scores',
    )
    section = models.ForeignKey(
        ScoreSection,
        on_delete=models.PROTECT,
        related_name='scores',
    )
    section_name_snapshot = models.CharField(max_length=100)
    counts_toward_consistency = models.BooleanField(default=True)
    score = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = [('daily_record', 'section')]
        ordering = ['-updated_at', 'section_name_snapshot']
        indexes = [
            models.Index(fields=['section', 'updated_at']),
            models.Index(fields=['created_at']),
        ]

    def __str__(self):
        return (
            f"{self.daily_record.user.username} - {self.daily_record.date} - "
            f"{self.section_name_snapshot}: {self.score}"
        )


class DailyScoreSummary(models.Model):
    daily_record = models.OneToOneField(
        DailyRecord,
        on_delete=models.CASCADE,
        related_name='score_summary',
    )
    wellness_score = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    consistency_score = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    filled_sections_count = models.PositiveIntegerField(default=0)
    required_sections_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f"Summary for {self.daily_record.user.username} on {self.daily_record.date}"


class NotificationTime(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notification_times')
    time = models.TimeField()
    date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['time']

    def __str__(self):
        date_str = self.date.isoformat() if self.date else 'daily'
        return f"{self.user.username} - {self.time.strftime('%H:%M')} ({date_str})"


class TrackingSection(models.Model):
    name = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class TrackingParameter(models.Model):
    section = models.ForeignKey(
        TrackingSection, on_delete=models.CASCADE, related_name='parameters'
    )
    name = models.CharField(max_length=200)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['section', 'name']
        ordering = ['section__name', 'name']
        verbose_name = 'Tracking preference'
        verbose_name_plural = 'Tracking preferences'

    def __str__(self):
        return f"{self.section.name} -> {self.name}"


class UserSectionToggle(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='section_toggles')
    section = models.ForeignKey(
        TrackingSection, on_delete=models.CASCADE, related_name='user_toggles'
    )
    is_enabled = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['user', 'section']
        ordering = ['section__name']

    def __str__(self):
        status = "ON" if self.is_enabled else "OFF"
        return f"{self.user.username} - {self.section.name}: {status}"


class UserGoal(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='user_goals')
    parameter = models.ForeignKey(
        TrackingParameter, on_delete=models.CASCADE, related_name='user_goals'
    )
    goal_value = models.CharField(max_length=255, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['user', 'parameter']
        ordering = ['parameter__section__name', 'parameter__name']

    def __str__(self):
        return f"{self.user.username} - {self.parameter.section.name}/{self.parameter.name}: ({self.goal_value})"
