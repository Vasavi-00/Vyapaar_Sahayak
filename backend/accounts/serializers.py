
from django.contrib.auth.models import User
from django.db import transaction
from rest_framework import serializers

from .models import BusinessProfile


class BusinessProfileSerializer(serializers.ModelSerializer):

    class Meta:
        model = BusinessProfile
        fields = [
            "business_name",
            "business_type",
            "state",
            "district",
            "preferred_language",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]


class RegisterSerializer(serializers.ModelSerializer):

    password = serializers.CharField(
        write_only=True,
        min_length=8
    )

    business_name = serializers.CharField()
    business_type = serializers.ChoiceField(
        choices=BusinessProfile.BUSINESS_TYPES
    )
    state = serializers.CharField()
    district = serializers.CharField()
    preferred_language = serializers.ChoiceField(
        choices=BusinessProfile.LANGUAGES
    )

    class Meta:
        model = User
        fields = [
            "first_name",
            "last_name",
            "email",
            "password",
            "business_name",
            "business_type",
            "state",
            "district",
            "preferred_language",
        ]

    def validate_email(self, value):
        value = value.lower().strip()

        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError(
                "An account with this email already exists."
            )

        return value

    @transaction.atomic
    def create(self, validated_data):

        business_data = {
            "business_name": validated_data.pop("business_name"),
            "business_type": validated_data.pop("business_type"),
            "state": validated_data.pop("state"),
            "district": validated_data.pop("district"),
            "preferred_language": validated_data.pop(
                "preferred_language"
            ),
        }

        password = validated_data.pop("password")
        email = validated_data.pop("email")

        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=validated_data.get("first_name", ""),
            last_name=validated_data.get("last_name", ""),
        )

        BusinessProfile.objects.create(
            user=user,
            **business_data
        )

        return user

    def to_representation(self, instance):
        return {
            "message": "Account created successfully.",
            "user": {
                "id": instance.id,
                "first_name": instance.first_name,
                "last_name": instance.last_name,
                "email": instance.email,
            },
            "business": BusinessProfileSerializer(
                instance.business_profile
            ).data
        }
