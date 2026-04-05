from rest_framework import serializers

from .emotion_queue import enqueue_journal_emotion_analysis
from .models import Journal


class JournalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Journal
        fields = [
            "id",
            "daily_record",
            "title",
            "journal_entry",
            "emotion_status",
            "top_emotions",
            "emotion_model",
            "emotion_analyzed_at",
            "emotion_analysis_error",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "emotion_status",
            "top_emotions",
            "emotion_model",
            "emotion_analyzed_at",
            "emotion_analysis_error",
            "created_at",
            "updated_at",
        ]

    def validate(self, data):
        daily_record = data.get("daily_record", self.instance.daily_record if self.instance else None)
        title = data.get("title", self.instance.title if self.instance else None)

        if daily_record and title:
            existing_journal = Journal.objects.filter(
                daily_record=daily_record,
                title=title,
            ).exclude(id=self.instance.id if self.instance else None)

            if existing_journal.exists():
                raise serializers.ValidationError(
                    f"A journal with title '{title}' already exists for this date."
                )

        return data

    def create(self, validated_data):
        journal = super().create(validated_data)
        enqueue_journal_emotion_analysis(journal)
        journal.refresh_from_db()
        return journal

    def update(self, instance, validated_data):
        should_requeue = "journal_entry" in validated_data
        if "journal_entry" in validated_data:
            entry_value = validated_data.get("journal_entry", "")
            if entry_value is None:
                validated_data["journal_entry"] = ""
        journal = super().update(instance, validated_data)
        if should_requeue:
            enqueue_journal_emotion_analysis(journal)
            journal.refresh_from_db()
        return journal
