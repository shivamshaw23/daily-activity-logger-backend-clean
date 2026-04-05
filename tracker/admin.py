from django.contrib import admin
from . import models


@admin.register(models.DailyRecord)
class DailyRecordAdmin(admin.ModelAdmin):
    list_display = ('daily_record_id', 'user', 'date')
    list_filter = ('date',)
    search_fields = ('user__username',)


@admin.action(description='Mark selected score sections as active')
def mark_sections_active(modeladmin, request, queryset):
    queryset.update(is_active=True)


@admin.action(description='Mark selected score sections as inactive')
def mark_sections_inactive(modeladmin, request, queryset):
    queryset.update(is_active=False)


@admin.register(models.ScoreSection)
class ScoreSectionAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'is_active', 'required_for_consistency')
    list_filter = ('is_active', 'required_for_consistency')
    search_fields = ('name',)
    ordering = ('name',)
    actions = (mark_sections_active, mark_sections_inactive)


@admin.register(models.SectionScore)
class SectionScoreAdmin(admin.ModelAdmin):
    list_display = ('id', 'daily_record', 'section_name_snapshot', 'score', 'updated_at')
    list_filter = ('section', 'counts_toward_consistency')
    search_fields = ('section_name_snapshot', 'daily_record__user__username')
    autocomplete_fields = ('daily_record', 'section')
    readonly_fields = ('section_name_snapshot', 'counts_toward_consistency', 'created_at', 'updated_at')


@admin.register(models.DailyScoreSummary)
class DailyScoreSummaryAdmin(admin.ModelAdmin):
    list_display = (
        'daily_record',
        'wellness_score',
        'consistency_score',
        'filled_sections_count',
        'required_sections_count',
        'updated_at',
    )
    readonly_fields = (
        'daily_record',
        'wellness_score',
        'consistency_score',
        'filled_sections_count',
        'required_sections_count',
        'created_at',
        'updated_at',
    )


@admin.register(models.NotificationTime)
class NotificationTimeAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'time', 'date', 'created_at')
    list_filter = ('date',)
    search_fields = ('user__username',)


class TrackingPreferenceInline(admin.TabularInline):
    model = models.TrackingParameter
    extra = 1
    fields = ('name', 'is_active')


@admin.register(models.TrackingSection)
class TrackingSectionAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name',)
    ordering = ('name',)
    inlines = [TrackingPreferenceInline]


@admin.register(models.TrackingParameter)
class TrackingPreferenceAdmin(admin.ModelAdmin):
    list_display = ('id', 'section', 'name', 'is_active', 'created_at')
    list_filter = ('is_active', 'section')
    search_fields = ('name', 'section__name')
    ordering = ('section__name', 'name')


@admin.register(models.UserGoal)
class UserGoalAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'parameter', 'goal_value', 'updated_at')
    list_filter = ('parameter__section',)
    search_fields = ('user__username', 'parameter__name', 'parameter__section__name')


@admin.register(models.UserSectionToggle)
class UserSectionToggleAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'section', 'is_enabled', 'updated_at')
    list_filter = ('is_enabled', 'section')
    search_fields = ('user__username', 'section__name')
