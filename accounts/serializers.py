from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import User, GenderChoices, EmergencyContact, EmergencyMessage


class UserSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=False, allow_blank=True)

    # Gender is optional during signup
    gender = serializers.ChoiceField(
        required=False,
        allow_null=True,
        allow_blank=True,
        choices=GenderChoices.choices
    )

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'gender']
        extra_kwargs = {'password': {'write_only': True}}

    def validate_email(self, value):
        if value and User.objects.filter(email=value).exists():
            raise serializers.ValidationError("This email is already in use.")
        return value

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email'),
            password=validated_data['password'],
            gender=validated_data.get('gender'),
        )
        return user


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        user = authenticate(username=data['username'], password=data['password'])
        if user and user.is_active:
            return user
        raise serializers.ValidationError("Invalid credentials")


class EmergencyContactSerializer(serializers.ModelSerializer):
    """Serializer for reading emergency contacts (GET responses)"""
    class Meta:
        model = EmergencyContact
        fields = ['id', 'name', 'phone_number', 'relationship', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class EmergencyContactCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating emergency contacts (POST)"""
    name = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    
    class Meta:
        model = EmergencyContact
        fields = ['name', 'phone_number', 'relationship']

    def validate(self, attrs):
        """Enforce max 4 contacts per user"""
        user = self.context['request'].user
        current_count = EmergencyContact.objects.filter(user=user).count()
        if current_count >= 4:
            raise serializers.ValidationError(
                "You can have a maximum of 4 emergency contacts."
            )
        return attrs


class EmergencyContactUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating emergency contacts (PUT)"""
    name = serializers.CharField(max_length=100, required=False, allow_blank=True, allow_null=True)
    
    class Meta:
        model = EmergencyContact
        fields = ['name', 'phone_number', 'relationship']


class EmergencyMessageSerializer(serializers.ModelSerializer):
    """Serializer for reading emergency messages (GET responses)"""

    class Meta:
        model = EmergencyMessage
        fields = ["id", "message", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]


class EmergencyMessageCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating emergency messages (POST)"""

    class Meta:
        model = EmergencyMessage
        fields = ["message"]

    def validate(self, attrs):
        """Enforce max 5 messages per user"""
        user = self.context["request"].user
        current_count = EmergencyMessage.objects.filter(user=user).count()
        if current_count >= 5:
            raise serializers.ValidationError(
                "You can have a maximum of 5 emergency messages."
            )
        return attrs


class EmergencyMessageUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating emergency messages (PUT)"""

    class Meta:
        model = EmergencyMessage
        fields = ["message"]
