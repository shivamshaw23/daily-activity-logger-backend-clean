# responses/models.py
from django.db import models
from django.utils import timezone
from tracker.models import DailyRecord
from questions.models import Question

class UserResponse(models.Model):
    daily_record = models.ForeignKey(DailyRecord, on_delete=models.CASCADE, related_name='responses')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    answer = models.JSONField()  # Stores slider values, selected buttons, or text
    tags = models.JSONField(default=list, blank=True)  # Stores additional tags/metadata
    timestamp = models.DateTimeField(default=timezone.now)  # Track when response was recorded
    
    class Meta:
        ordering = ['-timestamp']  # Latest responses first
    
    def __str__(self):
        return f"{self.daily_record.daily_record_id} - {self.question.text} - {self.timestamp}"

