from django.urls import path
from .views import TodoView, TodoDetailView

urlpatterns = [
    # Create new todo item (POST)
    # Get all todos for a daily record (GET)
    path('todos/', TodoView.as_view(), name='todo-list'),
    
    # Get specific todo (GET)
    # Update todo (PUT)
    # Delete todo (DELETE)
    path('todos/<uuid:todo_id>/', TodoDetailView.as_view(), name='todo-detail'),
] 