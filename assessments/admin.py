# assessments/admin.py
from django.contrib import admin
from .models import (
    Assessment,
    AssessmentQuestion,
    AnswerOption,
    AssessmentResponse,
    AssessmentCompletion,
)


class AnswerOptionInline(admin.TabularInline):
    """Inline editing of options directly on the question page."""
    model = AnswerOption
    extra = 1


@admin.register(AssessmentQuestion)
class AssessmentQuestionAdmin(admin.ModelAdmin):
    list_display = ['assessment', 'order', 'question_text', 'question_type']
    list_filter = ['assessment', 'question_type']
    inlines = [AnswerOptionInline]


@admin.register(Assessment)
class AssessmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'frequency', 'created_at']


@admin.register(AnswerOption)
class AnswerOptionAdmin(admin.ModelAdmin):
    list_display = ['question', 'option_text', 'score']
    list_filter = ['question__assessment']


@admin.register(AssessmentResponse)
class AssessmentResponseAdmin(admin.ModelAdmin):
    list_display = ['user', 'question', 'answer_text', 'score', 'created_at']
    list_filter = ['question__assessment', 'created_at']
    readonly_fields = ['user', 'question', 'answer_text', 'score', 'created_at']


@admin.register(AssessmentCompletion)
class AssessmentCompletionAdmin(admin.ModelAdmin):
    list_display = ['user', 'assessment', 'completed_at']
    list_filter = ['assessment', 'completed_at']
    readonly_fields = ['user', 'assessment', 'completed_at']
