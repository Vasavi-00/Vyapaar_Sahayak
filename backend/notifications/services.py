from .models import Notification, NotificationPreference


def get_or_create_preferences(user):
    prefs, _ = NotificationPreference.objects.get_or_create(user=user)
    return prefs


def create_notification(user, title, message, category="system", link=""):
    """Create an in-app notification if user preferences allow this category."""
    prefs = get_or_create_preferences(user)
    if not prefs.in_app_enabled:
        return None

    if category == "application" and not prefs.application_updates:
        return None
    if category == "documents" and not prefs.pending_doc_reminders:
        return None
    if category == "service" and not prefs.service_updates:
        return None

    return Notification.objects.create(
        user=user,
        title=title[:200],
        message=message,
        category=category,
        link=link[:255],
    )
