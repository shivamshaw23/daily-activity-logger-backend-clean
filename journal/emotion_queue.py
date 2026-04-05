import datetime
import logging

from django.conf import settings
from django.db import transaction
from django.db.utils import NotSupportedError
from django.utils import timezone

from .emotion_service import analyze_journal_text
from .models import Journal, JournalEmotionJob

logger = logging.getLogger(__name__)


def _retry_delay_seconds(attempt_number: int) -> int:
    base = max(1, settings.JOURNAL_EMOTION_RETRY_BASE_SECONDS)
    # Exponential backoff capped at 1 hour.
    return min(3600, base * (2 ** max(0, attempt_number - 1)))


def enqueue_journal_emotion_analysis(journal: Journal) -> None:
    text = (journal.journal_entry or "").strip()

    if not settings.JOURNAL_EMOTION_ENABLED:
        Journal.objects.filter(id=journal.id).update(
            emotion_status=Journal.EmotionStatus.DISABLED,
            emotion_analysis_error="",
            emotion_model="",
            emotion_analyzed_at=None,
            top_emotions=[],
        )
        JournalEmotionJob.objects.filter(journal=journal).delete()
        return

    if not text:
        Journal.objects.filter(id=journal.id).update(
            emotion_status=Journal.EmotionStatus.SUCCEEDED,
            emotion_analysis_error="",
            emotion_model="",
            emotion_analyzed_at=timezone.now(),
            top_emotions=[],
        )
        JournalEmotionJob.objects.filter(journal=journal).delete()
        return

    now = timezone.now()
    Journal.objects.filter(id=journal.id).update(
        emotion_status=Journal.EmotionStatus.PENDING,
        emotion_analysis_error="",
        emotion_model="",
        emotion_analyzed_at=None,
        top_emotions=[],
    )

    JournalEmotionJob.objects.update_or_create(
        journal=journal,
        defaults={
            "status": JournalEmotionJob.JobStatus.QUEUED,
            "attempts": 0,
            "max_attempts": settings.JOURNAL_EMOTION_MAX_ATTEMPTS,
            "run_after": now,
            "locked_at": None,
            "last_started_at": None,
            "finished_at": None,
            "last_error": "",
        },
    )


def requeue_stale_processing_jobs() -> int:
    timeout_seconds = settings.JOURNAL_EMOTION_PROCESSING_TIMEOUT_SECONDS
    if timeout_seconds <= 0:
        return 0

    stale_cutoff = timezone.now() - datetime.timedelta(seconds=timeout_seconds)
    stale_jobs = JournalEmotionJob.objects.filter(
        status=JournalEmotionJob.JobStatus.PROCESSING,
        locked_at__lte=stale_cutoff,
    )
    stale_ids = list(stale_jobs.values_list("id", flat=True))
    if not stale_ids:
        return 0

    now = timezone.now()
    JournalEmotionJob.objects.filter(id__in=stale_ids).update(
        status=JournalEmotionJob.JobStatus.RETRY,
        run_after=now,
        locked_at=None,
        last_error="Job lock timed out and was requeued.",
    )
    Journal.objects.filter(emotion_job__id__in=stale_ids).update(
        emotion_status=Journal.EmotionStatus.PENDING,
    )
    return len(stale_ids)


def _select_next_job_locked():
    now = timezone.now()
    base_qs = JournalEmotionJob.objects.select_related("journal").filter(
        status__in=[JournalEmotionJob.JobStatus.QUEUED, JournalEmotionJob.JobStatus.RETRY],
        run_after__lte=now,
    ).order_by("run_after", "id")

    try:
        return base_qs.select_for_update(skip_locked=True).first()
    except NotSupportedError:
        return base_qs.select_for_update().first()


def process_one_emotion_job() -> bool:
    requeue_stale_processing_jobs()

    with transaction.atomic():
        job = _select_next_job_locked()
        if job is None:
            return False

        now = timezone.now()
        job.status = JournalEmotionJob.JobStatus.PROCESSING
        job.attempts += 1
        job.locked_at = now
        job.last_started_at = now
        job.save(
            update_fields=[
                "status",
                "attempts",
                "locked_at",
                "last_started_at",
                "updated_at",
            ]
        )

        Journal.objects.filter(id=job.journal_id).update(
            emotion_status=Journal.EmotionStatus.PROCESSING
        )

        job_id = job.id

    job = JournalEmotionJob.objects.select_related("journal").get(id=job_id)

    try:
        result = analyze_journal_text(job.journal.journal_entry)
        if result.error:
            raise RuntimeError(result.error)

        now = timezone.now()
        with transaction.atomic():
            Journal.objects.filter(id=job.journal_id).update(
                top_emotions=result.top_emotions,
                emotion_model=result.model,
                emotion_analyzed_at=now,
                emotion_analysis_error="",
                emotion_status=Journal.EmotionStatus.SUCCEEDED,
            )
            JournalEmotionJob.objects.filter(id=job.id).update(
                status=JournalEmotionJob.JobStatus.SUCCEEDED,
                finished_at=now,
                locked_at=None,
                last_error="",
            )
        return True
    except Exception as exc:
        logger.exception("Emotion job failed for journal_id=%s", job.journal_id)
        now = timezone.now()
        attempt = job.attempts
        max_attempts = max(1, job.max_attempts)
        will_retry = attempt < max_attempts
        delay = _retry_delay_seconds(attempt)

        with transaction.atomic():
            if will_retry:
                JournalEmotionJob.objects.filter(id=job.id).update(
                    status=JournalEmotionJob.JobStatus.RETRY,
                    run_after=now + datetime.timedelta(seconds=delay),
                    locked_at=None,
                    last_error=str(exc),
                )
                Journal.objects.filter(id=job.journal_id).update(
                    emotion_status=Journal.EmotionStatus.PENDING,
                    emotion_analysis_error=str(exc),
                )
            else:
                JournalEmotionJob.objects.filter(id=job.id).update(
                    status=JournalEmotionJob.JobStatus.FAILED,
                    finished_at=now,
                    locked_at=None,
                    last_error=str(exc),
                )
                Journal.objects.filter(id=job.journal_id).update(
                    emotion_status=Journal.EmotionStatus.FAILED,
                    emotion_analysis_error=str(exc),
                )

        return True
