from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers

from .models import BusinessProfile


class BusinessProfileSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField(read_only=True)
    completion_percentage = serializers.SerializerMethodField(read_only=True)
    missing_fields = serializers.SerializerMethodField(read_only=True)
    next_question = serializers.SerializerMethodField(read_only=True)
    recommendations = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = BusinessProfile
        fields = [
            "user",
            "role",
            "business_name",
            "business_type",
            "business_activity",
            "sector_classification",
            "state",
            "district",
            "establishment_status",
            "approximate_investment",
            "employee_count",
            "annual_turnover_range",
            "establishment_date",
            "interstate_supply",
            "online_selling",
            "food_business_subtype",
            "preferred_language",
            "completion_percentage",
            "missing_fields",
            "next_question",
            "recommendations",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "user",
            "role",
            "completion_percentage",
            "missing_fields",
            "next_question",
            "recommendations",
            "created_at",
            "updated_at",
        ]

    def _completion(self, obj):
        cache = getattr(obj, "_completion_cache", None)
        if cache is None:
            cache = obj.get_completion_summary()
            obj._completion_cache = cache
        return cache

    def get_user(self, obj):
        return {
            "id": obj.user.id,
            "first_name": obj.user.first_name,
            "last_name": obj.user.last_name,
            "email": obj.user.email,
            "is_staff": obj.user.is_staff,
            "is_admin": obj.is_admin_user,
        }

    def get_completion_percentage(self, obj):
        return self._completion(obj)["completion_percentage"]

    def get_missing_fields(self, obj):
        return self._completion(obj)["missing_fields"]

    def get_next_question(self, obj):
        return self._completion(obj)["next_question"]

    def get_recommendations(self, obj):
        return obj.get_recommended_services()

    def validate_approximate_investment(self, value):
        if value is not None and value < 0:
            raise serializers.ValidationError("Investment cannot be negative.")
        return value

    def validate_employee_count(self, value):
        if value is not None and value > 1_000_000:
            raise serializers.ValidationError("Please enter a valid employee count.")
        return value


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    business_name = serializers.CharField(max_length=200)
    business_type = serializers.ChoiceField(choices=BusinessProfile.BUSINESS_TYPES)
    state = serializers.CharField(max_length=100)
    district = serializers.CharField(max_length=100)
    preferred_language = serializers.ChoiceField(
        choices=BusinessProfile.LANGUAGES,
        default="en",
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
        normalized = value.lower().strip()
        if not normalized:
            raise serializers.ValidationError("Email is required.")

        if (
            User.objects.filter(username=normalized).exists()
            or User.objects.filter(email__iexact=normalized).exists()
        ):
            raise serializers.ValidationError(
                "An account with this email already exists."
            )

        return normalized

    def validate_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value

    @transaction.atomic
    def create(self, validated_data):
        business_type = validated_data.pop("business_type")
        default_sector = (
            business_type
            if business_type in {"manufacturing", "trading", "services"}
            else ""
        )

        business_data = {
            "business_name": validated_data.pop("business_name").strip(),
            "business_type": business_type,
            "sector_classification": default_sector,
            "state": validated_data.pop("state").strip(),
            "district": validated_data.pop("district").strip(),
            "preferred_language": validated_data.pop("preferred_language"),
        }

        password = validated_data.pop("password")
        email = validated_data.pop("email")

        user = User.objects.create_user(
            username=email,
            email=email,
            password=password,
            first_name=validated_data.get("first_name", "").strip(),
            last_name=validated_data.get("last_name", "").strip(),
        )

        BusinessProfile.objects.create(user=user, **business_data)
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
            "business": BusinessProfileSerializer(instance.business_profile).data,
        }
