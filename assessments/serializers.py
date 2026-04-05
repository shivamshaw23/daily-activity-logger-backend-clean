# assessments/serializers.py
from rest_framework import serializers
from .models import (
    Assessment,
    AssessmentQuestion,
    AnswerOption,
    AssessmentResponse,
    AssessmentCompletion,
)


# ---------- Read serializers (nested, for listing assessments) ----------

class AnswerOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnswerOption
        fields = ['id', 'option_text', 'score']


class AssessmentQuestionSerializer(serializers.ModelSerializer):
    options = AnswerOptionSerializer(many=True, read_only=True)

    class Meta:
        model = AssessmentQuestion
        fields = ['id', 'question_text', 'question_type', 'order', 'options']


class AssessmentSerializer(serializers.ModelSerializer):
    questions = AssessmentQuestionSerializer(many=True, read_only=True)

    class Meta:
        model = Assessment
        fields = ['id', 'name', 'description', 'frequency', 'questions']


# ---------- Response serializers ----------

class AssessmentResponseSerializer(serializers.ModelSerializer):
    """
    For listing user responses (read).
    Includes assessment_id and order so the frontend can identify
    the question by its composite key instead of the DB primary key.
    """
    assessment_id = serializers.IntegerField(source='question.assessment_id', read_only=True)
    order = serializers.IntegerField(source='question.order', read_only=True)

    class Meta:
        model = AssessmentResponse
        fields = ['id', 'assessment_id', 'order', 'question', 'answer_text', 'score', 'created_at']
        read_only_fields = ['id', 'created_at']


class SubmitResponseSerializer(serializers.Serializer):
    """
    For submitting a response (write).

    Identifies the question by (assessment_id, order) instead of question_id.

    DATA IMMUTABILITY: The answer_text and score are stored directly in
    AssessmentResponse. If the question type is 'single_choice', we look
    up the selected option and snapshot its text and score. If 'text',
    the user provides free-form text and score defaults to 0.
    """
    assessment_id = serializers.IntegerField()
    order = serializers.IntegerField()
    answer_text = serializers.CharField()

    @staticmethod
    def _frequency_window_days(frequency):
        return {
            'daily': 1,
            'weekly': 7,
            'biweekly': 14,
        }.get(frequency)

    @staticmethod
    def _resolve_score(question, answer_text):
        if question.question_type != 'single_choice':
            return 0
        option = question.options.filter(option_text=answer_text).first()
        return option.score if option else 0

    @staticmethod
    def _current_cycle_responses(user, assessment, last_completion, window_days=None, now=None):
        """
        Return responses in the active cycle for a user+assessment.

        Cycle boundaries:
        - Hard boundary at the latest completion timestamp.
        - For non-random frequencies, a gap >= frequency window starts a new cycle.
        - If latest activity is older than the window, no active cycle exists yet.
        """
        from django.utils import timezone
        import datetime

        qs = AssessmentResponse.objects.filter(
            user=user,
            question__assessment=assessment,
        )
        if last_completion:
            qs = qs.filter(created_at__gt=last_completion.completed_at)

        if assessment.frequency == 'random' or not window_days:
            return qs

        now = now or timezone.now()
        lock_window = datetime.timedelta(days=window_days)
        ordered = list(
            qs.order_by('created_at').values('created_at')
        )
        if not ordered:
            return qs.none()

        latest_created_at = ordered[-1]['created_at']
        if now - latest_created_at >= lock_window:
            return qs.none()

        cycle_start = ordered[0]['created_at']
        prev_created_at = ordered[0]['created_at']
        for row in ordered[1:]:
            created_at = row['created_at']
            if created_at - prev_created_at >= lock_window:
                cycle_start = created_at
            prev_created_at = created_at

        return qs.filter(created_at__gte=cycle_start)

    @staticmethod
    def _resolve_question(assessment_id, order):
        try:
            return AssessmentQuestion.objects.get(
                assessment_id=assessment_id,
                order=order,
            )
        except AssessmentQuestion.DoesNotExist:
            raise serializers.ValidationError(
                "Question not found for the given assessment_id and order."
            )

    @staticmethod
    def _validate_single_choice_option(question, answer_text):
        if question.question_type != 'single_choice':
            return
        option_exists = question.options.filter(option_text=answer_text).exists()
        if not option_exists:
            raise serializers.ValidationError(
                "Invalid answer option for this single_choice question."
            )

    @staticmethod
    def _frequency_label(frequency):
        return {
            'daily': 'daily',
            'weekly': 'weekly',
            'biweekly': 'bi-weekly',
        }.get(frequency, frequency)

    @staticmethod
    def _format_remaining_window(remaining_delta):
        total_seconds = max(0, int(remaining_delta.total_seconds()))
        days, rem = divmod(total_seconds, 86400)
        hours, rem = divmod(rem, 3600)
        minutes = rem // 60
        return days, hours, minutes

    def _enforce_submission_rules(self, user, question, now):
        import datetime

        # Enforce assessment frequency (daily / weekly / biweekly). "random" is unlimited.
        assessment = question.assessment
        window_days = self._frequency_window_days(assessment.frequency)
        last_completion = AssessmentCompletion.objects.filter(
            user=user,
            assessment=assessment,
        ).order_by('-completed_at').first()
        completion_scope = self._current_cycle_responses(
            user=user,
            assessment=assessment,
            last_completion=last_completion,
            window_days=window_days,
            now=now,
        )

        # Strict REST: POST can create only once per question per cycle.
        # Users must use PUT/PATCH on /responses/<id>/ to edit answers.
        if assessment.frequency != 'random':
            already_submitted_in_cycle = completion_scope.filter(
                question=question
            ).exists()
            if already_submitted_in_cycle:
                raise serializers.ValidationError(
                    "You already submitted this question in the current cycle. "
                    "Use the update response endpoint to modify the answer."
                )

        if assessment.frequency != 'random':
            if last_completion and window_days:
                lock_window = datetime.timedelta(days=window_days)
                elapsed = now - last_completion.completed_at

                if elapsed < lock_window:
                    # Allow submissions for questions that have not been answered
                    # in any previous cycle (e.g. admin added a new question after
                    # user already completed this assessment). Also allow updates
                    # for answers already submitted in the active post-completion scope.
                    answered_ever = AssessmentResponse.objects.filter(
                        user=user,
                        question=question,
                    ).exists()
                    answered_in_active_scope = completion_scope.filter(
                        question=question,
                    ).exists()
                    if not answered_ever or answered_in_active_scope:
                        return assessment, completion_scope

                    remaining = lock_window - elapsed
                    days_left, hours_left, minutes_left = self._format_remaining_window(
                        remaining
                    )
                    label = self._frequency_label(assessment.frequency)
                    raise serializers.ValidationError(
                        "You have already completed this "
                        f"{label} assessment. Please try again in "
                        f"{days_left} day(s), {hours_left} hour(s), and {minutes_left} minute(s)."
                    )

        return assessment, completion_scope

    def validate(self, data):
        from django.utils import timezone

        question = self._resolve_question(
            assessment_id=data['assessment_id'],
            order=data['order'],
        )
        self._validate_single_choice_option(
            question=question,
            answer_text=data['answer_text'],
        )
        self._enforce_submission_rules(
            user=self.context['request'].user,
            question=question,
            now=timezone.now(),
        )

        data['question'] = question
        return data

    def create(self, validated_data):
        from django.contrib.auth import get_user_model
        from django.db import transaction
        from django.utils import timezone

        user = self.context['request'].user
        question_id = validated_data['question'].id
        answer_text = validated_data['answer_text']

        with transaction.atomic():
            user = get_user_model().objects.select_for_update().get(pk=user.pk)
            question = AssessmentQuestion.objects.select_related('assessment').get(pk=question_id)

            self._validate_single_choice_option(
                question=question,
                answer_text=answer_text,
            )

            assessment, completion_scope = self._enforce_submission_rules(
                user=user,
                question=question,
                now=timezone.now(),
            )

            score = self._resolve_score(question, answer_text)
            # Store a snapshot: answer_text + score are saved directly,
            # so future admin edits to AnswerOption won't affect this record.
            response = AssessmentResponse.objects.create(
                user=user,
                question=question,
                answer_text=answer_text,
                score=score,
            )

            # Mark completion once every question in this assessment has at least one
            # response after the previous completion timestamp.
            if assessment.frequency != 'random':
                answered_question_ids = set(
                    completion_scope.values_list('question_id', flat=True).distinct()
                )
                answered_question_ids.add(question.id)
                total_question_count = assessment.questions.count()

                if total_question_count > 0 and len(answered_question_ids) >= total_question_count:
                    AssessmentCompletion.objects.create(user=user, assessment=assessment)

            return response


class UpdateAssessmentResponseSerializer(serializers.Serializer):
    answer_text = serializers.CharField()

    @staticmethod
    def _frequency_label(frequency):
        return {
            'daily': 'daily',
            'weekly': 'weekly',
            'biweekly': 'bi-weekly',
        }.get(frequency, frequency)

    def validate(self, data):
        import datetime
        from django.utils import timezone

        instance = self.instance
        if not instance:
            return data

        assessment = instance.question.assessment
        frequency = assessment.frequency
        if frequency != 'random':
            window_days = SubmitResponseSerializer._frequency_window_days(frequency)
            if window_days:
                lock_window = datetime.timedelta(days=window_days)
                if timezone.now() - instance.created_at >= lock_window:
                    label = self._frequency_label(frequency)
                    raise serializers.ValidationError(
                        f"You can only update responses from the current {label} window."
                    )

        return data

    def validate_answer_text(self, value):
        question = self.instance.question if self.instance else None
        if question and question.question_type == 'single_choice':
            if not question.options.filter(option_text=value).exists():
                raise serializers.ValidationError(
                    "Invalid answer option for this single_choice question."
                )
        return value

    def update(self, instance, validated_data):
        answer_text = validated_data.get('answer_text')
        if answer_text is None:
            return instance
        instance.answer_text = answer_text
        instance.score = SubmitResponseSerializer._resolve_score(
            instance.question,
            answer_text,
        )
        instance.save(update_fields=['answer_text', 'score'])
        return instance

    def create(self, validated_data):
        raise NotImplementedError("Use this serializer only for updates.")


# ---------- Admin serializers (CRUD for questions & options) ----------

class AdminQuestionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AssessmentQuestion
        fields = ['id', 'assessment', 'question_text', 'question_type', 'order']
        read_only_fields = ['order']


class AdminOptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AnswerOption
        fields = ['id', 'question', 'option_text', 'score']
