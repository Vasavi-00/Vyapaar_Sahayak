from django.urls import path

from .views import (
    MarkAllNotificationsReadView,
    MarkNotificationReadView,
    NotificationListView,
    NotificationPreferencesView,
)

urlpatterns = [
    path("", NotificationListView.as_view(), name="notification_list"),
    path("mark-all-read/", MarkAllNotificationsReadView.as_view(), name="notifications_mark_all_read"),
    path("<int:pk>/read/", MarkNotificationReadView.as_view(), name="notification_mark_read"),
    path("preferences/", NotificationPreferencesView.as_view(), name="notification_preferences"),
]
