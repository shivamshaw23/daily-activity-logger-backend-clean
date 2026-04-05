from rest_framework import serializers
from .models import Question, Section

class SectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Section
        fields = ['id', 'name', 'tags']

class QuestionSerializer(serializers.ModelSerializer):
    section = serializers.SlugRelatedField(slug_field='name', queryset=Section.objects.all())

    class Meta:
        model = Question
        fields = ['id', 'section', 'text', 'response_type', 'options', 'tags']
