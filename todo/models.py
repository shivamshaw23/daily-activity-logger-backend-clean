from django.db import models
from tracker.models import DailyRecord
import uuid

class Todo(models.Model):
    todo_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    daily_record = models.ForeignKey(DailyRecord, on_delete=models.CASCADE, related_name='todos')
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    is_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.daily_record.date}"
