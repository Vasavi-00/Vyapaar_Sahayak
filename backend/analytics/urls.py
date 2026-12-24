from django.urls import path

from .views import (
    AdminAuditLogsView,
    AdminOverviewView,
    AdminRuleDetailView,
    AdminRulesView,
    AdminServiceDetailView,
    AdminServicesView,
    AdminUserDetailView,
    AdminUsersView,
    FeedbackView,
)

urlpatterns = [
    path("overview/", AdminOverviewView.as_view(), name="admin_overview"),
    path("users/", AdminUsersView.as_view(), name="admin_users"),
    path("users/<int:pk>/", AdminUserDetailView.as_view(), name="admin_user_detail"),
    path("services/", AdminServicesView.as_view(), name="admin_services"),
    path("services/<int:pk>/", AdminServiceDetailView.as_view(), name="admin_service_detail"),
    path("rules/", AdminRulesView.as_view(), name="admin_rules"),
    path("rules/<int:pk>/", AdminRuleDetailView.as_view(), name="admin_rule_detail"),
    path("audit-logs/", AdminAuditLogsView.as_view(), name="admin_audit_logs"),
    path("feedback/", FeedbackView.as_view(), name="admin_feedback"),
]
