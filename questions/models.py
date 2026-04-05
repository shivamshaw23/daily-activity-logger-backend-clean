# questions/models.py
from django.db import models

class Section(models.Model):
    name = models.CharField(max_length=100, unique=True)
    tags = models.JSONField(default=list, blank=True)  # Optional section-level tags

    def __str__(self):
        return self.name


class Question(models.Model):
    RESPONSE_TYPE_CHOICES = [
        ('slider', 'Slider'),
        ('buttons', 'Buttons'),
        ('tags', 'Tags'),
        ('text', 'Text'),
    ]

    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name='questions')
    text = models.CharField(max_length=255)  # The question text
    response_type = models.CharField(max_length=20, choices=RESPONSE_TYPE_CHOICES)
    options = models.JSONField(default=list, blank=True, null=True)  # For buttons/tags (e.g., ["Breakfast", "Lunch", "Dinner"])
    tags = models.JSONField(default=list, blank=True)  # Optional tags for the question

    def __str__(self):
        return f"{self.section.name} - {self.text}"
