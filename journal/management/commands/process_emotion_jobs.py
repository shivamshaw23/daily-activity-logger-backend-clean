import time

from django.conf import settings
from django.core.management.base import BaseCommand

from journal.emotion_queue import process_one_emotion_job


class Command(BaseCommand):
    help = "Process queued journal emotion-analysis jobs."

    def add_arguments(self, parser):
        parser.add_argument(
            "--once",
            action="store_true",
            help="Process at most one available job and exit.",
        )
        parser.add_argument(
            "--max-jobs",
            type=int,
            default=0,
            help="Maximum number of jobs to process before exit (0 = unlimited).",
        )
        parser.add_argument(
            "--poll-seconds",
            type=float,
            default=settings.JOURNAL_EMOTION_WORKER_POLL_SECONDS,
            help="Sleep interval when no jobs are found (default from settings).",
        )

    def handle(self, *args, **options):
        once = options["once"]
        max_jobs = max(0, options["max_jobs"])
        poll_seconds = max(0.1, float(options["poll_seconds"]))

        processed = 0

        while True:
            has_work = process_one_emotion_job()
            if has_work:
                processed += 1
                self.stdout.write(self.style.SUCCESS(f"Processed emotion job #{processed}"))
                if once:
                    break
                if max_jobs and processed >= max_jobs:
                    break
                continue

            if once:
                self.stdout.write("No queued emotion jobs.")
                break

            time.sleep(poll_seconds)
