# responses/urls.py
from django.urls import path
from .views import (
    SaveResponseView, 
    FetchResponsesView, 
    FetchResponsesByQuestionView,
    FetchResponsesBySectionView,
    FetchAllResponsesByQuestionView,
    DeleteResponseView
)

urlpatterns = [
    # Save a new response (allows multiple responses per question per day)
    path('save/', SaveResponseView.as_view(), name='save-response'),    
    
    # Fetch all responses for a specific daily record
    path('fetch/<str:daily_record_id>/', FetchResponsesView.as_view(), name='fetch-responses'),
    
    # Fetch responses for a specific question within a daily record
    path('fetch/<str:daily_record_id>/question/<int:question_id>/', FetchResponsesByQuestionView.as_view(), name='fetch-responses-by-question'),
    

    # Fetch All responses for a range of dates
    path('fetch/question/<int:question_id>/', FetchAllResponsesByQuestionView.as_view(), name='fetch-all-responses-by-question'),
    

    # Fetch responses for a specific section within a daily record
    path('fetch/<str:daily_record_id>/section/<str:section_name>/', FetchResponsesBySectionView.as_view(), name='fetch-responses-by-section'),
    
    # Delete a specific response
    path('delete/<int:response_id>/', DeleteResponseView.as_view(), name='delete-response'),
]