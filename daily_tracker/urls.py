from django.contrib import admin
from django.conf import settings
from django.urls import path, include
from django.conf.urls.static import static


urlpatterns = [
    path("{}/".format(settings.ADMIN_URL), admin.site.urls),
    path('account/', include('accounts.urls')), 
    path('api_tracker/', include('tracker.urls')),
    path('questions/', include('questions.urls')),
    path('api/responses/', include('responses.urls')),
    path('api/analytics/', include('analytics.urls')),
    path('api/journal/', include('journal.urls')),
    path('api/todo/', include('todo.urls')),
    path('api/assessments/', include('assessments.urls'))
]

urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

