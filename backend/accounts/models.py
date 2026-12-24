from django.db import models
from django.contrib.auth.models import User


class BusinessProfile(models.Model):

    BUSINESS_TYPES = [
        ("manufacturing", "Manufacturing"),
        ("trading", "Trading"),
        ("services", "Services"),
        ("retail", "Retail"),
        ("food", "Food Business"),
        ("other", "Other"),
    ]

    LANGUAGES = [
        ("en", "English"),
        ("hi", "Hindi"),
        ("te", "Telugu"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="business_profile"
    )

    business_name = models.CharField(max_length=200)

    business_type = models.CharField(
        max_length=30,
        choices=BUSINESS_TYPES
    )

    state = models.CharField(max_length=100)

    district = models.CharField(max_length=100)

    preferred_language = models.CharField(
        max_length=5,
        choices=LANGUAGES,
        default="en"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.business_name