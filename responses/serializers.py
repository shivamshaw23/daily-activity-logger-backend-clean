# responses/serializers.py
from rest_framework import serializers
from .models import UserResponse
from questions.serializers import QuestionSerializer

class UserResponseSerializer(serializers.ModelSerializer):
    question = QuestionSerializer(read_only=True)
    question_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = UserResponse
        fields = ['id', 'daily_record', 'question', 'question_id', 'answer', 'tags', 'timestamp']
        read_only_fields = ['timestamp']

class ResponseListSerializer(serializers.ModelSerializer):
    """Simplified serializer for listing responses"""
    question_text = serializers.CharField(source='question.text', read_only=True)
    question_id = serializers.IntegerField(source='question.id', read_only=True)
    section_name = serializers.CharField(source='question.section.name', read_only=True)
    
    class Meta:
        model = UserResponse
        fields = ['id', 'question_id', 'question_text', 'section_name', 'answer', 'tags', 'timestamp']