from rest_framework.permissions import BasePermission

from accounts.models import BusinessProfile


class IsVyapaarAdmin(BasePermission):
    """Allow access only to Django staff/superusers or BusinessProfile.role == 'admin'."""

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_staff or user.is_superuser:
            return True
        profile = BusinessProfile.objects.filter(user=user).first()
        return bool(profile and profile.role == "admin")
