from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from documents.models import ChecklistItem, DocumentChecklist
from government_services.models import GovernmentService
from notifications.services import create_notification
from .models import Application
from .serializers import ApplicationSerializer


def _ensure_checklist(user, service):
    checklist, _ = DocumentChecklist.objects.get_or_create(user=user, service=service)
    existing_req_ids = set(
        checklist.items.exclude(document_requirement__isnull=True).values_list(
            "document_requirement_id", flat=True
        )
    )
    for req in service.document_requirements.all():
        if req.id not in existing_req_ids:
            ChecklistItem.objects.create(
                checklist=checklist,
                document_requirement=req,
                name=req.name,
                name_hi=req.name_hi,
                name_te=req.name_te,
                reason=req.reason,
                requirement_type=req.requirement_type,
                condition_description=req.condition_description,
                accepted_formats=req.accepted_formats,
                instructions=req.instructions,
                is_sensitive=req.is_sensitive,
                display_order=req.display_order,
            )
    return checklist


class ApplicationListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        apps = Application.objects.filter(user=request.user).select_related("service")
        return Response(
            {
                "disclaimer": (
                    "Vyapaar Sahayak tracks your preparation progress only. Actual submissions "
                    "must be completed directly on the official government portal."
                ),
                "results": ApplicationSerializer(apps, many=True).data,
            }
        )

    def post(self, request):
        service_slug = (request.data.get("service_slug") or "").strip()
        if not service_slug:
            return Response(
                {"error": "service_slug is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        service = (
            GovernmentService.objects.exclude(availability_status="disabled")
            .prefetch_related("document_requirements")
            .filter(slug=service_slug)
            .first()
        )
        if service is None:
            return Response(
                {"error": "Government service not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        with transaction.atomic():
            app, created = Application.objects.get_or_create(
                user=request.user,
                service=service,
                defaults={"status": "documents_pending"},
            )
            checklist = _ensure_checklist(request.user, service)

        if created:
            create_notification(
                user=request.user,
                title=f"Preparation started: {service.name}",
                message=(
                    f"We prepared your checklist ({checklist.items.count()} items) and step tracker. "
                    "Remember: submit the final application directly on the official .gov.in portal."
                ),
                category="application",
                link="/applications",
            )

        return Response(
            ApplicationSerializer(app).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class ApplicationDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, user, pk):
        return (
            Application.objects.select_related("service")
            .filter(pk=pk, user=user)
            .first()
        )

    def get(self, request, pk):
        app = self._get(request.user, pk)
        if app is None:
            return Response(
                {"error": "Application workflow not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(ApplicationSerializer(app).data)

    def patch(self, request, pk):
        app = self._get(request.user, pk)
        if app is None:
            return Response(
                {"error": "Application workflow not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        old_status = app.status
        serializer = ApplicationSerializer(app, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        updated = serializer.save()

        if updated.status == "submitted_externally" and not updated.submitted_externally_at:
            updated.submitted_externally_at = timezone.now()
            updated.save(update_fields=["submitted_externally_at"])

        if updated.status != old_status:
            create_notification(
                user=request.user,
                title=f"Status updated: {updated.service.name}",
                message=(
                    f"Workflow status changed to '{updated.get_status_display()}'."
                    + (
                        f" External reference recorded: {updated.external_reference}."
                        if updated.external_reference
                        else ""
                    )
                ),
                category="application",
                link="/applications",
            )

        return Response(ApplicationSerializer(updated).data)

    def delete(self, request, pk):
        app = self._get(request.user, pk)
        if app is None:
            return Response(
                {"error": "Application workflow not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        app.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
