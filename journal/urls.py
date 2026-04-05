from django.urls import path
from .views import CreateJournalView, GetAllJournalsView, GetJournalsByDateView, GetJournalsByDateRangeView, JournalDetailView

urlpatterns = [
    path('create/', CreateJournalView.as_view(), name='create-journal'),
    path('all/', GetAllJournalsView.as_view(), name='get-all-journals'),
    path('by-date/', GetJournalsByDateView.as_view(), name='get-journals-by-date'),
    path('by-date-range/', GetJournalsByDateRangeView.as_view(), name='get-journals-by-date-range'),
    path('<int:journal_id>/', JournalDetailView.as_view(), name='journal-detail'),
]