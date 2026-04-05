from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import AssessmentCompletion, AssessmentResponse


@receiver(post_delete, sender=AssessmentResponse)
def reopen_submission_after_response_delete(sender, instance, **kwargs):
    """
    If an admin deletes a response from the latest completed cycle,
    drop that latest completion so the user can submit again.
    """
    assessment = instance.question.assessment
    if assessment.frequency == "random":
        return

    latest_completion = (
        AssessmentCompletion.objects.filter(
            user=instance.user,
            assessment=assessment,
        )
        .order_by("-completed_at")
        .first()
    )
    if not latest_completion:
        return

    previous_completion = (
        AssessmentCompletion.objects.filter(
            user=instance.user,
            assessment=assessment,
            completed_at__lt=latest_completion.completed_at,
        )
        .order_by("-completed_at")
        .first()
    )

    in_latest_completed_cycle = instance.created_at <= latest_completion.completed_at
    if previous_completion:
        in_latest_completed_cycle = (
            in_latest_completed_cycle
            and instance.created_at > previous_completion.completed_at
        )

    if in_latest_completed_cycle:
        latest_completion.delete()
