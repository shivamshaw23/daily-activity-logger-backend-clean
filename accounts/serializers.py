from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import User, GenderChoices, EmergencyContact, EmergencyMessage


class GenderValidationMixin:
    custom_gender_error = 'Custom gender can only be set when gender is "O" (Other).'

    def _normalize_custom_gender(self, attrs):
        if 'custom_gender' not in attrs:
            return serializers.empty

        custom_gender = attrs.get('custom_gender')
        if custom_gender is None:
            return None

        normalized = custom_gender.strip()
        attrs['custom_gender'] = normalized or None
        return attrs['custom_gender']


class UserSerializer(GenderValidationMixin, serializers.ModelSerializer):
    email = serializers.EmailField(required=False, allow_blank=True)
    age = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    menstrual_preference = serializers.BooleanField(required=False, allow_null=True)

    # Gender is optional during signup
    gender = serializers.ChoiceField(
        required=False,
        allow_null=True,
        allow_blank=True,
        choices=GenderChoices.choices
    )
    custom_gender = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
        max_length=100,
    )

    class Meta:
        model = User
        fields = [
            'id',
            'username',
            'email',
            'password',
            'age',
            'menstrual_preference',
            'gender',
            'custom_gender',
        ]
        extra_kwargs = {'password': {'write_only': True}}

    def validate_email(self, value):
        if value and User.objects.filter(email=value).exists():
            raise serializers.ValidationError("This email is already in use.")
        return value

    def validate(self, attrs):
        custom_gender = self._normalize_custom_gender(attrs)
        if 'gender' in attrs and attrs.get('gender') == '':
            attrs['gender'] = None

        gender = attrs.get('gender')

        if gender != GenderChoices.OTHER and (
            custom_gender is not serializers.empty and custom_gender
        ):
            raise serializers.ValidationError({
                'custom_gender': self.custom_gender_error
            })

        return attrs

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data['username'],
            email=validated_data.get('email'),
            password=validated_data['password'],
            age=validated_data.get('age'),
            menstrual_preference=validated_data.get('menstrual_preference'),
            gender=validated_data.get('gender'),
            custom_gender=validated_data.get('custom_gender'),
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


class UserGenderSerializer(GenderValidationMixin, serializers.ModelSerializer):
    gender = serializers.ChoiceField(
        required=False,
        allow_null=True,
        allow_blank=True,
        choices=GenderChoices.choices
    )
    custom_gender = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True,
        max_length=100,
    )

    class Meta:
        model = User
        fields = ['gender', 'custom_gender']

    def validate(self, attrs):
        custom_gender = self._normalize_custom_gender(attrs)
        if 'gender' in attrs and attrs.get('gender') == '':
            attrs['gender'] = None

        gender = attrs.get('gender', self.instance.gender if self.instance else None)

        if gender != GenderChoices.OTHER and (
            custom_gender is not serializers.empty and custom_gender
        ):
            raise serializers.ValidationError({
                'custom_gender': self.custom_gender_error
            })

        return attrs

    def update(self, instance, validated_data):
        if 'gender' in validated_data:
            instance.gender = validated_data.get('gender') or None

        if 'custom_gender' in validated_data:
            instance.custom_gender = validated_data.get('custom_gender')

        instance.save()
        return instance


class UserProfileSerializer(serializers.ModelSerializer):
    age = serializers.IntegerField(required=False, allow_null=True, min_value=0)
    menstrual_preference = serializers.BooleanField(required=False, allow_null=True)

    class Meta:
        model = User
        fields = ['age', 'menstrual_preference']

    def update(self, instance, validated_data):
        if 'age' in validated_data:
            instance.age = validated_data.get('age')

        if 'menstrual_preference' in validated_data:
            instance.menstrual_preference = validated_data.get('menstrual_preference')

        instance.save()
        return instance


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
