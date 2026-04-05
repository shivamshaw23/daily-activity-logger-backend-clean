from django.urls import path
from .views import (
    AddQuestionView,
    FetchAllQuestionsView,
    FetchQuestionsBySectionView,
    UpdateQuestionView,
    DeleteQuestionView,
    AddSectionView,
    GetSectionsView,
    UpdateSectionTagsView
)

urlpatterns = [
    path('add/', AddQuestionView.as_view()),
    path('all/', FetchAllQuestionsView.as_view()),
    path('section/<str:section_name>/', FetchQuestionsBySectionView.as_view()),
    path('update/<int:id>/', UpdateQuestionView.as_view()),
    path('delete/<int:id>/', DeleteQuestionView.as_view()),
    path('add-section/', AddSectionView.as_view()),
    path('get-sections/', GetSectionsView.as_view()),
    path('update-section-tags/<str:section_name>/', UpdateSectionTagsView.as_view()),
]
