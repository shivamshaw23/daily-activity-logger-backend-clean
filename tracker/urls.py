from django.urls import path
from .views import (
    DailyRecordDaysView,
    DailyRecordDetailView,
    DailyRecordView,
    DailyScoreSummaryRangeView,
    NotificationTimeDetailView,
    NotificationTimeView,
    ScoreSectionListView,
    ScoresByDateView,
    SectionScoreAverageView,
    SectionScoreBySectionView,
    SectionScoreDetailView,
    SectionScoreListCreateView,
    TrackingPreferenceBulkView,
    TrackingPreferenceDetailView,
    TrackingPreferenceListView,
    TrackingSectionDetailView,
    TrackingSectionListView,
    UserSectionToggleView,
)

urlpatterns = [
    # Create or get daily record for a date (POST)
    # Get all daily records for user (GET)
    path('daily-record/', DailyRecordView.as_view(), name='daily-record'),

    # Get specific daily record by ID
    path('daily-record/<uuid:daily_record_id>/', DailyRecordDetailView.as_view(), name='daily-record-detail'),

    # Get all days with their UUIDs
    path('daily-record-days/', DailyRecordDaysView.as_view(), name='daily-record-days'),

    # Score section catalog
    path('score-sections/', ScoreSectionListView.as_view(), name='score-section-list'),

    # Section score CRUD and filtering
    path('section-scores/', SectionScoreListCreateView.as_view(), name='section-score-list-create'),
    path('section-scores/date/<str:score_date>/', ScoresByDateView.as_view(), name='section-scores-by-date'),
    path('section-scores/<int:section_id>/', SectionScoreBySectionView.as_view(), name='section-scores-by-section'),
    path(
        'section-scores/<int:section_id>/date/<str:score_date>/',
        SectionScoreDetailView.as_view(),
        name='section-score-detail',
    ),
    path(
        'section-scores/<int:section_id>/date-range/avg/',
        SectionScoreAverageView.as_view(),
        name='section-score-average',
    ),
    path('section-scores/summary/', DailyScoreSummaryRangeView.as_view(), name='section-score-summary'),

    # Notification time CRUD
    path('notification-time/', NotificationTimeView.as_view(), name='notification-time-list'),
    path('notification-time/<int:pk>/', NotificationTimeDetailView.as_view(), name='notification-time-detail'),

    # Tracking sections & preferences
    path('tracking-sections/', TrackingSectionListView.as_view(), name='tracking-section-list'),
    path('tracking-sections/<int:section_id>/', TrackingSectionDetailView.as_view(), name='tracking-section-detail'),
    path('tracking-preferences/', TrackingPreferenceListView.as_view(), name='tracking-preference-list'),
    path('tracking-preferences/bulk/', TrackingPreferenceBulkView.as_view(), name='tracking-preference-bulk'),
    path('tracking-preferences/<int:preference_id>/', TrackingPreferenceDetailView.as_view(), name='tracking-preference-detail'),
    path('section-toggles/', UserSectionToggleView.as_view(), name='section-toggle-list'),
]
