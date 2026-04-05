# assessments/urls.py
from django.urls import path
from .views import (
    AssessmentListView,
    SubmitResponseView,
    QuestionDetailView,
    UserResponsesView,
    UserResponseDetailView,
    AdminQuestionView,
    AdminOptionView,
)

urlpatterns = [
    # User endpoints
    path('', AssessmentListView.as_view()),
    path('submit/', SubmitResponseView.as_view()),
    path('<int:assessment_id>/questions/<int:order>/', QuestionDetailView.as_view()),
    path('responses/', UserResponsesView.as_view()),
    path('responses/<int:response_id>/', UserResponseDetailView.as_view()),

    # Admin endpoints — questions
    path('admin/questions/', AdminQuestionView.as_view()),
    path('admin/questions/<int:id>/', AdminQuestionView.as_view()),

    # Admin endpoints — options
    path('admin/options/', AdminOptionView.as_view()),
    path('admin/options/<int:id>/', AdminOptionView.as_view()),
]

