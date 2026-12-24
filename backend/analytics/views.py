from django.contrib.auth.models import User
from django.db.models import Count
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import BusinessProfile
from applications.models import Application
from assistant.models import Conversation, Message
from documents.models import DocumentChecklist
from eligibility.models import EligibilityEvaluation, EligibilityRule
from government_services.models import GovernmentService
from .models import AuditLog, UserFeedback
from .permissions import IsVyapaarAdmin


def _log(actor, action, target_type, target_id, summary):
    AuditLog.objects.create(
        actor=actor,
        action=action,
        target_type=target_type,
        target_id=str(target_id),
        summary=summary,
    )


class AdminOverviewView(APIView):
    permission_classes = [IsVyapaarAdmin]

    def get(self, request):
        services_by_status = dict(
            GovernmentService.objects.values_list("availability_status").annotate(c=Count("id"))
        )
        apps_by_status = dict(
            Application.objects.values_list("status").annotate(c=Count("id"))
        )
        recent_logs = [
            {
                "id": log.id,
                "actor": log.actor.email if log.actor else "System",
                "action": log.action,
                "target_type": log.target_type,
                "target_id": log.target_id,
                "summary": log.summary,
                "created_at": log.created_at,
            }
            for log in AuditLog.objects.select_related("actor")[:15]
        ]

        return Response(
            {
                "metrics": {
                    "total_users": User.objects.count(),
                    "active_users": User.objects.filter(is_active=True).count(),
                    "business_profiles": BusinessProfile.objects.count(),
                    "conversations": Conversation.objects.count(),
                    "messages": Message.objects.count(),
                    "services": GovernmentService.objects.count(),
                    "eligibility_rules": EligibilityRule.objects.filter(is_active=True).count(),
                    "eligibility_evaluations": EligibilityEvaluation.objects.count(),
                    "document_checklists": DocumentChecklist.objects.count(),
                    "applications": Application.objects.count(),
                    "feedback_count": UserFeedback.objects.count(),
                },
                "services_by_status": services_by_status,
                "applications_by_status": apps_by_status,
                "recent_audit_logs": recent_logs,
            }
        )


class AdminUsersView(APIView):
    permission_classes = [IsVyapaarAdmin]

    def get(self, request):
        users = User.objects.select_related("business_profile").order_by("-date_joined")[:100]
        data = []
        for u in users:
            bp = getattr(u, "business_profile", None)
            data.append(
                {
                    "id": u.id,
                    "email": u.email or u.username,
                    "first_name": u.first_name,
                    "last_name": u.last_name,
                    "is_active": u.is_active,
                    "is_staff": u.is_staff,
                    "role": bp.role if bp else ("admin" if u.is_staff else "business_owner"),
                    "business_name": bp.business_name if bp else "",
                    "state": bp.state if bp else "",
                    "preferred_language": bp.preferred_language if bp else "en",
                    "date_joined": u.date_joined,
                }
            )
        return Response(data)


class AdminUserDetailView(APIView):
    permission_classes = [IsVyapaarAdmin]

    def patch(self, request, pk):
        user = User.objects.select_related("business_profile").filter(pk=pk).first()
        if user is None:
            return Response({"error": "User not found."}, status=status.HTTP_404_NOT_FOUND)

        changes = []
        if "is_active" in request.data and isinstance(request.data["is_active"], bool):
            user.is_active = request.data["is_active"]
            user.save(update_fields=["is_active"])
            changes.append(f"is_active={user.is_active}")

        if "role" in request.data:
            new_role = request.data["role"]
            if new_role not in {"business_owner", "admin"}:
                return Response({"error": "Invalid role."}, status=status.HTTP_400_BAD_REQUEST)
            bp = getattr(user, "business_profile", None)
            if bp:
                bp.role = new_role
                bp.save(update_fields=["role"])
                changes.append(f"role={new_role}")

        if changes:
            _log(
                request.user,
                "user_updated",
                "User",
                user.id,
                f"Updated {user.email or user.username}: {', '.join(changes)}",
            )

        return Response(
            {
                "id": user.id,
                "email": user.email or user.username,
                "is_active": user.is_active,
                "role": getattr(getattr(user, "business_profile", None), "role", "business_owner"),
            }
        )


class AdminServicesView(APIView):
    permission_classes = [IsVyapaarAdmin]

    def get(self, request):
        services = GovernmentService.objects.all().order_by("name")
        return Response(
            [
                {
                    "id": s.id,
                    "slug": s.slug,
                    "name": s.name,
                    "category": s.category,
                    "availability_status": s.availability_status,
                    "official_portal_url": s.official_portal_url,
                    "fees_info": s.fees_info,
                    "last_verified_date": s.last_verified_date,
                    "verification_notes": s.verification_notes,
                    "updated_at": s.updated_at,
                }
                for s in services
            ]
        )


class AdminServiceDetailView(APIView):
    permission_classes = [IsVyapaarAdmin]

    def patch(self, request, pk):
        service = GovernmentService.objects.filter(pk=pk).first()
        if service is None:
            return Response({"error": "Service not found."}, status=status.HTTP_404_NOT_FOUND)

        allowed = [
            "name",
            "short_description",
            "availability_status",
            "official_portal_url",
            "fees_info",
            "processing_info",
            "last_verified_date",
            "verification_notes",
        ]
        updated_fields = []
        for field in allowed:
            if field in request.data:
                val = request.data[field]
                if field == "availability_status" and val not in {
                    "available",
                    "coming_soon",
                    "disabled",
                }:
                    return Response(
                        {"error": "Invalid availability_status."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                if field == "last_verified_date" and val == "":
                    val = None
                setattr(service, field, val)
                updated_fields.append(field)

        if updated_fields:
            service.save(update_fields=[*updated_fields, "updated_at"])
            _log(
                request.user,
                "service_updated",
                "GovernmentService",
                service.id,
                f"Updated {service.slug}: {', '.join(updated_fields)}",
            )

        return Response(
            {
                "id": service.id,
                "slug": service.slug,
                "name": service.name,
                "availability_status": service.availability_status,
                "official_portal_url": service.official_portal_url,
                "fees_info": service.fees_info,
                "last_verified_date": service.last_verified_date,
                "verification_notes": service.verification_notes,
            }
        )


class AdminRulesView(APIView):
    permission_classes = [IsVyapaarAdmin]

    def get(self, request):
        rules = EligibilityRule.objects.select_related("service").all().order_by("service__name")
        return Response(
            [
                {
                    "id": r.id,
                    "service_name": r.service.name,
                    "service_slug": r.service.slug,
                    "rule_code": r.rule_code,
                    "name": r.name,
                    "version": r.version,
                    "is_active": r.is_active,
                    "parameters": r.parameters,
                    "source_label": r.source_label,
                    "source_url": r.source_url,
                    "last_verified_date": r.last_verified_date,
                }
                for r in rules
            ]
        )


class AdminRuleDetailView(APIView):
    permission_classes = [IsVyapaarAdmin]

    def patch(self, request, pk):
        rule = EligibilityRule.objects.filter(pk=pk).first()
        if rule is None:
            return Response({"error": "Rule not found."}, status=status.HTTP_404_NOT_FOUND)

        updated_fields = []
        for field in ["name", "version", "is_active", "parameters", "source_label", "source_url", "last_verified_date"]:
            if field in request.data:
                setattr(rule, field, request.data[field])
                updated_fields.append(field)

        if updated_fields:
            rule.save(update_fields=[*updated_fields, "updated_at"])
            _log(
                request.user,
                "rule_updated",
                "EligibilityRule",
                rule.id,
                f"Updated rule {rule.rule_code} (v{rule.version}): {', '.join(updated_fields)}",
            )

        return Response(
            {
                "id": rule.id,
                "rule_code": rule.rule_code,
                "name": rule.name,
                "version": rule.version,
                "is_active": rule.is_active,
                "parameters": rule.parameters,
                "last_verified_date": rule.last_verified_date,
            }
        )


class AdminAuditLogsView(APIView):
    permission_classes = [IsVyapaarAdmin]

    def get(self, request):
        logs = AuditLog.objects.select_related("actor")[:100]
        return Response(
            [
                {
                    "id": log.id,
                    "actor": log.actor.email if log.actor else "System",
                    "action": log.action,
                    "target_type": log.target_type,
                    "target_id": log.target_id,
                    "summary": log.summary,
                    "created_at": log.created_at,
                }
                for log in logs
            ]
        )


class FeedbackView(APIView):
    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated()]
        return [IsVyapaarAdmin()]

    def get(self, request):
        items = UserFeedback.objects.select_related("user")[:100]
        return Response(
            [
                {
                    "id": f.id,
                    "user": f.user.email if f.user else "Anonymous",
                    "category": f.category,
                    "rating": f.rating,
                    "message": f.message,
                    "created_at": f.created_at,
                }
                for f in items
            ]
        )

    def post(self, request):
        msg = str(request.data.get("message", "")).strip()
        if not msg:
            return Response({"error": "Feedback message is required."}, status=status.HTTP_400_BAD_REQUEST)
        category = request.data.get("category", "general")
        if category not in {"general", "accuracy", "voice", "bug"}:
            category = "general"
        rating = request.data.get("rating")
        if rating is not None:
            try:
                rating = int(rating)
                if rating < 1 or rating > 5:
                    rating = None
            except (TypeError, ValueError):
                rating = None

        entry = UserFeedback.objects.create(
            user=request.user,
            category=category,
            rating=rating,
            message=msg[:2000],
        )
        return Response(
            {"id": entry.id, "message": "Thank you for your feedback."},
            status=status.HTTP_201_CREATED,
        )
