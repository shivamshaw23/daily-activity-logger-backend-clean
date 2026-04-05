# assessments/models.py
from django.conf import settings
from django.db import models


class Assessment(models.Model):
    """
    Top-level assessment category (e.g. PHQ-9, GAD-7).
    """
    FREQUENCY_CHOICES = [
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('biweekly', 'Bi-Weekly'),
        ('random', 'Random'),  # Can be taken any number of times
    ]

    name = models.CharField(max_length=50, unique=True)  # e.g. "PHQ-9", "GAD-7"
    description = models.TextField(blank=True, default='')
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.get_frequency_display()})"


class AssessmentQuestion(models.Model):
    """
    A question belonging to an assessment.
    question_type: 'single_choice' (pick one from options) or 'text' (free text).
    """
    QUESTION_TYPE_CHOICES = [
        ('single_choice', 'Single Choice'),
        ('text', 'Text'),
    ]

    assessment = models.ForeignKey(
        Assessment, on_delete=models.CASCADE, related_name='questions'
    )
    question_text = models.CharField(max_length=500)
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPE_CHOICES)
    order = models.PositiveIntegerField(editable=False)  # Auto-assigned per assessment

    class Meta:
        ordering = ['order']
        unique_together = [['assessment', 'order']]  # Ensure unique order within each assessment

    def save(self, *args, **kwargs):
        if self._state.adding:  # Only on creation, not update
            last_order = (
                AssessmentQuestion.objects
                .filter(assessment=self.assessment)
                .order_by('-order')
                .values_list('order', flat=True)
                .first()
            )
            self.order = (last_order or 0) + 1
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.assessment.name} Q{self.order}: {self.question_text[:50]}"


class AnswerOption(models.Model):
    """
    A selectable option for a 'single_choice' question.
    Admins can freely edit these without affecting past responses.
    """
    question = models.ForeignKey(
        AssessmentQuestion, on_delete=models.CASCADE, related_name='options'
    )
    option_text = models.CharField(max_length=255)
    score = models.IntegerField(default=0)  # Score value for this option

    def __str__(self):
        return f"{self.option_text} (score: {self.score})"


class AssessmentResponse(models.Model):
    """
    Stores a user's answer to a single question.

    DATA IMMUTABILITY: We store 'answer_text' and 'score' directly here
    instead of a FK to AnswerOption. This means if an admin later edits
    or deletes options, this record stays unchanged with the original
    answer the user selected at submission time.
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        related_name='assessment_responses'
    )
    question = models.ForeignKey(
        AssessmentQuestion, on_delete=models.CASCADE,
        related_name='responses'
    )
    # Snapshot of the answer at submission time (immutability)
    answer_text = models.TextField()       # The actual text the user submitted or selected
    score = models.IntegerField(default=0) # Score captured at submission time
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username} - Q{self.question.order}: {self.answer_text[:30]}"


class AssessmentCompletion(models.Model):
    """
    Marks when a user has fully completed an assessment cycle.

    Frequency lock (daily/weekly/biweekly) is enforced from this timestamp,
    allowing users to submit partial answers until all questions are answered.
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='assessment_completions',
    )
    assessment = models.ForeignKey(
        Assessment,
        on_delete=models.CASCADE,
        related_name='completions',
    )
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-completed_at']

    def __str__(self):
        return f"{self.user.username} completed {self.assessment.name} at {self.completed_at}"
