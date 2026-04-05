from datetime import date, timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from tracker.models import DailyRecord

from .emotion_queue import enqueue_journal_emotion_analysis, process_one_emotion_job
from .emotion_service import EmotionAnalysisResult
from .models import Journal, JournalEmotionJob


class JournalEmotionAsyncIntegrationTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            username="journal_user",
            password="journal_pass_123",
        )
        self.client.force_authenticate(user=self.user)
        self.daily_record = DailyRecord.objects.create(
            user=self.user,
            date=date(2026, 3, 24),
        )

    def test_create_journal_enqueues_async_job(self):
        response = self.client.post(
            "/api/journal/create/",
            {
                "daily_record": str(self.daily_record.daily_record_id),
                "title": "Evening Notes",
                "journal_entry": "Today I am tired but hopeful.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["emotion_status"], Journal.EmotionStatus.PENDING)
        self.assertEqual(response.data["top_emotions"], [])
        self.assertEqual(response.data["emotion_model"], "")

        journal = Journal.objects.get(id=response.data["id"])
        job = JournalEmotionJob.objects.get(journal=journal)
        self.assertEqual(job.status, JournalEmotionJob.JobStatus.QUEUED)
        self.assertEqual(job.attempts, 0)

    def test_create_journal_with_invalid_daily_record_id_returns_error(self):
        response = self.client.post(
            "/api/journal/create/",
            {
                "daily_record": "not-a-uuid",
                "title": "Invalid Daily Record",
                "journal_entry": "Some text",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("daily record not found", str(response.data).lower())

    def test_update_journal_entry_requeues_job(self):
        journal = Journal.objects.create(
            daily_record=self.daily_record,
            title="Morning",
            journal_entry="Initial text",
            emotion_status=Journal.EmotionStatus.SUCCEEDED,
            top_emotions=[{"emotion": "calm", "score": 0.8}],
            emotion_model="old-model",
            emotion_analysis_error="",
        )
        JournalEmotionJob.objects.create(
            journal=journal,
            status=JournalEmotionJob.JobStatus.SUCCEEDED,
            attempts=2,
            max_attempts=3,
        )

        response = self.client.put(
            f"/api/journal/{journal.id}/",
            {"journal_entry": "Updated text with more balance."},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        journal.refresh_from_db()
        job = JournalEmotionJob.objects.get(journal=journal)

        self.assertEqual(journal.emotion_status, Journal.EmotionStatus.PENDING)
        self.assertEqual(journal.top_emotions, [])
        self.assertEqual(job.status, JournalEmotionJob.JobStatus.QUEUED)
        self.assertEqual(job.attempts, 0)

    def test_update_without_text_change_does_not_requeue(self):
        journal = Journal.objects.create(
            daily_record=self.daily_record,
            title="Old Title",
            journal_entry="No change in this test",
            emotion_status=Journal.EmotionStatus.SUCCEEDED,
            top_emotions=[{"emotion": "joy", "score": 0.7}],
            emotion_model="existing-model",
        )

        response = self.client.put(
            f"/api/journal/{journal.id}/",
            {"title": "New Title"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        journal.refresh_from_db()
        self.assertEqual(journal.title, "New Title")
        self.assertEqual(journal.top_emotions, [{"emotion": "joy", "score": 0.7}])
        self.assertFalse(JournalEmotionJob.objects.filter(journal=journal).exists())

    @patch("journal.emotion_queue.analyze_journal_text")
    def test_worker_processes_job_success(self, mock_analyze):
        mock_analyze.return_value = EmotionAnalysisResult(
            top_emotions=[
                {"emotion": "guilt", "score": 0.4123},
                {"emotion": "stress", "score": 0.3055},
                {"emotion": "hope", "score": 0.2822},
                {"emotion": "reflection", "score": 0.2000},
                {"emotion": "calm", "score": 0.1000},
            ],
            model="hybrid(model-a+model-b)",
            error="",
        )

        journal = Journal.objects.create(
            daily_record=self.daily_record,
            title="Worker Success",
            journal_entry="Text for async processing.",
        )
        enqueue_journal_emotion_analysis(journal)

        processed = process_one_emotion_job()
        self.assertTrue(processed)

        journal.refresh_from_db()
        job = JournalEmotionJob.objects.get(journal=journal)

        self.assertEqual(journal.emotion_status, Journal.EmotionStatus.SUCCEEDED)
        self.assertEqual(len(journal.top_emotions), 5)
        self.assertEqual(journal.top_emotions[0]["emotion"], "guilt")
        self.assertEqual(journal.emotion_model, "hybrid(model-a+model-b)")
        self.assertEqual(journal.emotion_analysis_error, "")
        self.assertIsNotNone(journal.emotion_analyzed_at)

        self.assertEqual(job.status, JournalEmotionJob.JobStatus.SUCCEEDED)
        self.assertEqual(job.attempts, 1)
        self.assertIsNotNone(job.finished_at)

    @override_settings(
        JOURNAL_EMOTION_MAX_ATTEMPTS=2,
        JOURNAL_EMOTION_RETRY_BASE_SECONDS=1,
    )
    @patch("journal.emotion_queue.analyze_journal_text")
    def test_worker_retries_and_then_marks_failed(self, mock_analyze):
        mock_analyze.return_value = EmotionAnalysisResult(
            top_emotions=[],
            model="",
            error="temporary model failure",
        )

        journal = Journal.objects.create(
            daily_record=self.daily_record,
            title="Worker Retry",
            journal_entry="Text for retry behavior.",
        )
        enqueue_journal_emotion_analysis(journal)

        first = process_one_emotion_job()
        self.assertTrue(first)

        journal.refresh_from_db()
        job = JournalEmotionJob.objects.get(journal=journal)
        self.assertEqual(job.status, JournalEmotionJob.JobStatus.RETRY)
        self.assertEqual(job.attempts, 1)
        self.assertEqual(journal.emotion_status, Journal.EmotionStatus.PENDING)

        job.run_after = timezone.now() - timedelta(seconds=1)
        job.save(update_fields=["run_after"])

        second = process_one_emotion_job()
        self.assertTrue(second)

        journal.refresh_from_db()
        job.refresh_from_db()
        self.assertEqual(job.status, JournalEmotionJob.JobStatus.FAILED)
        self.assertEqual(job.attempts, 2)
        self.assertEqual(journal.emotion_status, Journal.EmotionStatus.FAILED)
        self.assertIn("temporary model failure", journal.emotion_analysis_error)

    @override_settings(JOURNAL_EMOTION_ENABLED=False)
    def test_create_journal_when_emotion_engine_disabled(self):
        response = self.client.post(
            "/api/journal/create/",
            {
                "daily_record": str(self.daily_record.daily_record_id),
                "title": "Disabled Mode",
                "journal_entry": "This should not enqueue",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["emotion_status"], Journal.EmotionStatus.DISABLED)
        journal = Journal.objects.get(id=response.data["id"])
        self.assertFalse(JournalEmotionJob.objects.filter(journal=journal).exists())
