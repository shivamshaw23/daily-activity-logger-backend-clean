from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models


class GenderChoices(models.TextChoices):
    MALE = 'M', 'Male'
    FEMALE = 'F', 'Female'
    OTHER = 'O', 'Other'
    PREFER_NOT_TO_SAY = 'P', 'Prefer not to say'


class User(AbstractUser):
    email = models.EmailField(unique=False, blank=True, null=True)
    age = models.PositiveIntegerField(blank=True, null=True)
    menstrual_preference = models.BooleanField(blank=True, null=True)

    # Gender is optional
    gender = models.CharField(
        max_length=1,
        choices=GenderChoices.choices,
        blank=True, null=True
    )
    custom_gender = models.CharField(max_length=100, blank=True, null=True)

    def save(self, *args, **kwargs):
        if self.gender == "":
            self.gender = None

        if self.custom_gender is not None:
            self.custom_gender = self.custom_gender.strip() or None

        if self.gender != GenderChoices.OTHER:
            self.custom_gender = None

        super().save(*args, **kwargs)

    def __str__(self):
        return self.username


class EmergencyContact(models.Model):
    """
    Stores emergency contacts for a user.
    Business Rule: Max 4 contacts per user, entirely optional.
    """
    user = models.ForeignKey(
        'User',
        on_delete=models.CASCADE,
        related_name='emergency_contacts'
    )
    name = models.CharField(max_length=100, blank=True, null=True)
    phone_number = models.CharField(
        max_length=15,
        validators=[
            RegexValidator(
                regex=r'^\+?1?\d{9,15}$',
                message="Phone number must be 9-15 digits, optionally prefixed with '+'."
            )
        ]
    )
    relationship = models.CharField(
        max_length=50,
        blank=True,
        null=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f"{self.name} ({self.phone_number}) - {self.user.username}"

    def save(self, *args, **kwargs):
        # Safety net: enforce max 4 contacts per user on creation
        if not self.pk or not EmergencyContact.objects.filter(pk=self.pk).exists():
            current_count = EmergencyContact.objects.filter(user=self.user).count()
            if current_count >= 4:
                raise ValidationError(
                    "Maximum of 4 emergency contacts allowed per user."
                )
        super().save(*args, **kwargs)


class EmergencyMessage(models.Model):
    """
    Stores emergency messages for a user.
    Business Rule: Max 5 messages per user, entirely optional.
    """

    user = models.ForeignKey(
        "User",
        on_delete=models.CASCADE,
        related_name="emergency_messages",
    )
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["created_at"]

    def __str__(self):
        preview = (self.message or "").strip().replace("\n", " ")
        if len(preview) > 40:
            preview = preview[:37] + "..."
        return f"EmergencyMessage({self.user.username}): {preview}"

    def save(self, *args, **kwargs):
        # Safety net: enforce max 5 messages per user on creation
        if not self.pk or not EmergencyMessage.objects.filter(pk=self.pk).exists():
            current_count = EmergencyMessage.objects.filter(user=self.user).count()
            if current_count >= 5:
                raise ValidationError(
                    "Maximum of 5 emergency messages allowed per user."
                )
        super().save(*args, **kwargs)
