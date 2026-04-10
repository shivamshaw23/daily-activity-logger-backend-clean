from django.urls import path
from .views import (
    RegisterView, LoginView, RefreshTokenView, LogoutView, GenderView, ProfileView,
    EmergencyContactView, EmergencyContactDetailView,
    EmergencyMessageView, EmergencyMessageDetailView,
)

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('refresh/', RefreshTokenView.as_view(), name='token_refresh'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('gender/', GenderView.as_view(), name='gender-detail'),
    path('profile/', ProfileView.as_view(), name='profile-detail'),

    # Emergency Contacts
    path('emergency-contacts/', EmergencyContactView.as_view(), name='emergency-contact-list'),
    path('emergency-contacts/<int:contact_id>/', EmergencyContactDetailView.as_view(), name='emergency-contact-detail'),

    # Emergency Messages
    path('emergency-messages/', EmergencyMessageView.as_view(), name='emergency-message-list'),
    path('emergency-messages/<int:message_id>/', EmergencyMessageDetailView.as_view(), name='emergency-message-detail'),
]
