from django.shortcuts import render
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from .models import Todo
from .serializers import TodoSerializer, TodoCreateSerializer, TodoUpdateSerializer
from tracker.models import DailyRecord
import logging
import uuid

logger = logging.getLogger(__name__)

class TodoView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Create a new todo item for a daily record"""
        serializer = TodoCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Verify the daily record belongs to the user
            daily_record = DailyRecord.objects.get(
                daily_record_id=serializer.validated_data['daily_record'].daily_record_id,
                user=request.user
            )
            
            todo = Todo.objects.create(
                daily_record=daily_record,
                title=serializer.validated_data['title'],
                description=serializer.validated_data.get('description', '')
            )
            
            return Response(TodoSerializer(todo).data, status=status.HTTP_201_CREATED)
            
        except DailyRecord.DoesNotExist:
            return Response({
                'error': 'Daily record not found or does not belong to you'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error creating todo for user {request.user.id}: {str(e)}")
            return Response({
                'error': 'Failed to create todo item'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def get(self, request):
        """Get all todos for a specific daily record"""
        daily_record_id = request.query_params.get('daily_record_id')
        
        if not daily_record_id:
            return Response({
                'error': 'daily_record_id is required'
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Verify the daily record belongs to the user
            daily_record = DailyRecord.objects.get(
                daily_record_id=daily_record_id,
                user=request.user
            )
            
            todos = Todo.objects.filter(daily_record=daily_record)
            serializer = TodoSerializer(todos, many=True)
            
            return Response({
                'total_todos': todos.count(),
                'todos': serializer.data
            }, status=status.HTTP_200_OK)
            
        except DailyRecord.DoesNotExist:
            return Response({
                'error': 'Daily record not found or does not belong to you'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error fetching todos for user {request.user.id}: {str(e)}")
            return Response({
                'error': 'Failed to fetch todos'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class TodoDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, todo_id):
        """Get a specific todo item"""
        try:
            todo = Todo.objects.get(todo_id=todo_id, daily_record__user=request.user)
            serializer = TodoSerializer(todo)
            return Response(serializer.data, status=status.HTTP_200_OK)
        except Todo.DoesNotExist:
            return Response({
                'error': 'Todo not found'
            }, status=status.HTTP_404_NOT_FOUND)

    def put(self, request, todo_id):
        """Update a todo item"""
        try:
            todo = Todo.objects.get(todo_id=todo_id, daily_record__user=request.user)
            serializer = TodoUpdateSerializer(todo, data=request.data, partial=True)
            
            if not serializer.is_valid():
                return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
            
            serializer.save()
            return Response(TodoSerializer(todo).data, status=status.HTTP_200_OK)
            
        except Todo.DoesNotExist:
            return Response({
                'error': 'Todo not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error updating todo {todo_id} for user {request.user.id}: {str(e)}")
            return Response({
                'error': 'Failed to update todo'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def delete(self, request, todo_id):
        """Delete a todo item"""
        try:
            todo = Todo.objects.get(todo_id=todo_id, daily_record__user=request.user)
            todo.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        except Todo.DoesNotExist:
            return Response({
                'error': 'Todo not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error deleting todo {todo_id} for user {request.user.id}: {str(e)}")
            return Response({
                'error': 'Failed to delete todo'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
