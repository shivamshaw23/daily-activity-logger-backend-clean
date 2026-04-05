from django.contrib import admin
from .models import Journal, JournalEmotionJob


@admin.register(Journal)
class JournalAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "daily_record",
        "title",
        "emotion_status",
        "emotion_model",
        "emotion_analyzed_at",
        "created_at",
    )
    search_fields = ("title", "journal_entry", "daily_record__user__username")


@admin.register(JournalEmotionJob)
class JournalEmotionJobAdmin(admin.ModelAdmin):
    list_display = ("id", "journal", "status", "attempts", "max_attempts", "run_after", "updated_at")
    search_fields = ("journal__title", "journal__daily_record__user__username")
