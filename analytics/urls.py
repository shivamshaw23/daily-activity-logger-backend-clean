from .views import QuestionAnalyticsView
from django.urls import path

urlpatterns = [
    path('question-analytics/', QuestionAnalyticsView.as_view(), name='question-analytics'),
]