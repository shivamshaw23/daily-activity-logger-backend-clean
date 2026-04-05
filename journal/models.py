from django.db import models
from django.utils import timezone

from tracker.models import DailyRecord


class Journal(models.Model):
    class EmotionStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        PROCESSING = "processing", "Processing"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"
        DISABLED = "disabled", "Disabled"

    daily_record = models.ForeignKey(DailyRecord, on_delete=models.CASCADE, related_name='journals')
    title = models.CharField(max_length=200, default="Journal Entry")  # Title/header for the journal entry
    journal_entry = models.TextField()
    emotion_status = models.CharField(
        max_length=20,
        choices=EmotionStatus.choices,
        default=EmotionStatus.PENDING,
    )
    top_emotions = models.JSONField(default=list, blank=True)
    emotion_model = models.CharField(max_length=120, blank=True, default="")
    emotion_analyzed_at = models.DateTimeField(null=True, blank=True)
    emotion_analysis_error = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['daily_record', 'title']  # Ensure unique title per day
        
    def __str__(self):
        return f"{self.title} - {self.daily_record} - {self.daily_record.date}"


class JournalEmotionJob(models.Model):
    class JobStatus(models.TextChoices):
        QUEUED = "queued", "Queued"
        PROCESSING = "processing", "Processing"
        RETRY = "retry", "Retry"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"

    journal = models.OneToOneField(
        Journal,
        on_delete=models.CASCADE,
        related_name="emotion_job",
    )
    status = models.CharField(
        max_length=20,
        choices=JobStatus.choices,
        default=JobStatus.QUEUED,
    )
    attempts = models.PositiveIntegerField(default=0)
    max_attempts = models.PositiveIntegerField(default=3)
    run_after = models.DateTimeField(default=timezone.now)
    locked_at = models.DateTimeField(null=True, blank=True)
    last_started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["status", "run_after"]),
        ]

    def __str__(self):
        return f"JournalEmotionJob(journal_id={self.journal_id}, status={self.status}, attempts={self.attempts})"
