from rest_framework import serializers
from .models import Todo

class TodoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Todo
        fields = ['todo_id', 'daily_record', 'title', 'description', 'is_completed', 'created_at', 'updated_at']
        read_only_fields = ['todo_id', 'created_at', 'updated_at']

class TodoCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Todo
        fields = ['daily_record', 'title', 'description']

class TodoUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Todo
        fields = ['title', 'description', 'is_completed']
