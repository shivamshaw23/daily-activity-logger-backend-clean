from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction
from django.utils import timezone
from django.utils.dateparse import parse_date

from .models import DailyRecord, DailyScoreSummary, ScoreSection, SectionScore


SCORE_QUANTIZER = Decimal('0.01')
CONSISTENCY_MULTIPLIER = Decimal('10')


def normalize_score(value):
    if value is None:
        return None
    return Decimal(str(value)).quantize(SCORE_QUANTIZER, rounding=ROUND_HALF_UP)


def quantize_average(value: Decimal | None):
    if value is None:
        return None
    return value.quantize(SCORE_QUANTIZER, rounding=ROUND_HALF_UP)


def get_score_date(score_date=None):
    if score_date is None:
        return timezone.localdate()
    if isinstance(score_date, str):
        parsed_date = parse_date(score_date)
        if parsed_date:
            return parsed_date
    return score_date


def get_or_create_daily_record(user, score_date=None):
    score_date = get_score_date(score_date)
    daily_record, created = DailyRecord.objects.get_or_create(
        user=user,
        date=score_date,
    )
    return daily_record, created


@transaction.atomic
def recalculate_daily_score_summary(daily_record: DailyRecord):
    score_queryset = SectionScore.objects.filter(daily_record=daily_record)
    valid_scores = list(
        score_queryset.exclude(score__isnull=True).values_list('score', flat=True)
    )

    summary = DailyScoreSummary.objects.filter(daily_record=daily_record).first()

    if not valid_scores:
        if summary:
            summary.delete()
        return None

    if summary is None:
        summary = DailyScoreSummary.objects.create(daily_record=daily_record)
        created = True
    else:
        created = False

    if created or summary.required_sections_count == 0:
        summary.required_sections_count = ScoreSection.objects.filter(
            is_active=True,
            required_for_consistency=True,
        ).count()

    summary.filled_sections_count = score_queryset.filter(
        counts_toward_consistency=True,
    ).exclude(score__isnull=True).count()

    if valid_scores:
        average = sum(valid_scores, Decimal('0')) / Decimal(len(valid_scores))
        summary.wellness_score = quantize_average(average)
    else:
        summary.wellness_score = None

    if summary.required_sections_count:
        consistency = (
            Decimal(summary.filled_sections_count) * CONSISTENCY_MULTIPLIER
        ) / Decimal(summary.required_sections_count)
        summary.consistency_score = quantize_average(consistency)
    else:
        summary.consistency_score = None

    summary.save()
    return summary


@transaction.atomic
def save_section_score(user, section: ScoreSection, score, score_date=None):
    daily_record, _ = get_or_create_daily_record(user=user, score_date=score_date)
    score_entry, created = SectionScore.objects.update_or_create(
        daily_record=daily_record,
        section=section,
        defaults={
            'section_name_snapshot': section.name,
            'counts_toward_consistency': section.required_for_consistency,
            'score': normalize_score(score),
        },
    )
    summary = recalculate_daily_score_summary(daily_record)
    return score_entry, created, summary


@transaction.atomic
def delete_section_score(daily_record: DailyRecord, section: ScoreSection):
    deleted_count, _ = SectionScore.objects.filter(
        daily_record=daily_record,
        section=section,
    ).delete()
    summary = recalculate_daily_score_summary(daily_record)
    return deleted_count, summary
