import mimetypes
import os

from django.db import transaction
from django.http import FileResponse, HttpResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import BusinessProfile
from government_services.models import GovernmentService
from .models import ChecklistItem, DocumentChecklist
from .pdf import generate_checklist_pdf
from .serializers import ChecklistItemSerializer, DocumentChecklistSerializer

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
ALLOWED_UPLOAD_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}


class ChecklistListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        checklists = (
            DocumentChecklist.objects.filter(user=request.user)
            .select_related("service")
            .prefetch_related("items")
        )
        return Response(DocumentChecklistSerializer(checklists, many=True).data)


class GenerateChecklistView(APIView):
    permission_classes = [IsAuthenticated]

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
            checklist, created = DocumentChecklist.objects.get_or_create(
                user=request.user,
                service=service,
            )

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

        checklist = (
            DocumentChecklist.objects.select_related("service")
            .prefetch_related("items")
            .get(pk=checklist.pk)
        )
        return Response(
            DocumentChecklistSerializer(checklist).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class ChecklistDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def _get(self, user, pk):
        return (
            DocumentChecklist.objects.select_related("service")
            .prefetch_related("items")
            .filter(pk=pk, user=user)
            .first()
        )

    def get(self, request, pk):
        checklist = self._get(request.user, pk)
        if checklist is None:
            return Response(
                {"error": "Checklist not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(DocumentChecklistSerializer(checklist).data)

    def delete(self, request, pk):
        checklist = self._get(request.user, pk)
        if checklist is None:
            return Response(
                {"error": "Checklist not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        for item in checklist.items.all():
            if item.uploaded_file:
                item.uploaded_file.delete(save=False)
        checklist.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ChecklistPDFView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        checklist = (
            DocumentChecklist.objects.select_related("service")
            .prefetch_related("items")
            .filter(pk=pk, user=request.user)
            .first()
        )
        if checklist is None:
            return Response(
                {"error": "Checklist not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        profile = BusinessProfile.objects.filter(user=request.user).first()
        pdf_bytes = generate_checklist_pdf(checklist, profile)

        filename = f"{checklist.service.slug}-checklist.pdf"
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        response["X-Content-Type-Options"] = "nosniff"
        return response


class ChecklistItemUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, item_id):
        item = (
            ChecklistItem.objects.select_related("checklist")
            .filter(pk=item_id, checklist__user=request.user)
            .first()
        )
        if item is None:
            return Response(
                {"error": "Checklist item not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = ChecklistItemSerializer(item, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            item.checklist.updated_at = timezone.now()
            item.checklist.save(update_fields=["updated_at"])
            return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class ChecklistItemUploadView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def _get_item(self, user, item_id):
        return (
            ChecklistItem.objects.select_related("checklist")
            .filter(pk=item_id, checklist__user=user)
            .first()
        )

    def post(self, request, item_id):
        item = self._get_item(request.user, item_id)
        if item is None:
            return Response(
                {"error": "Checklist item not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if item.is_sensitive:
            return Response(
                {
                    "error": (
                        "Sensitive identity or banking documents must not be uploaded here. "
                        "Submit them only on the official government portal."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        uploaded = request.FILES.get("file")
        if not uploaded:
            return Response(
                {"error": "No file was provided."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if uploaded.size == 0:
            return Response(
                {"error": "Uploaded file is empty."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if uploaded.size > MAX_UPLOAD_BYTES:
            return Response(
                {"error": "File must be 5 MB or smaller."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ext = os.path.splitext(uploaded.name or "")[1].lower()
        if ext not in ALLOWED_UPLOAD_EXTENSIONS:
            return Response(
                {"error": "Only PDF, JPG, JPEG, and PNG files are allowed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if item.uploaded_file:
            item.uploaded_file.delete(save=False)

        safe_original = os.path.basename(uploaded.name or f"document{ext}")[:255]
        item.uploaded_file = uploaded
        item.original_filename = safe_original
        item.uploaded_at = timezone.now()
        item.is_completed = True
        item.save()

        return Response(ChecklistItemSerializer(item).data, status=status.HTTP_200_OK)

    def delete(self, request, item_id):
        item = self._get_item(request.user, item_id)
        if item is None:
            return Response(
                {"error": "Checklist item not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if item.uploaded_file:
            item.uploaded_file.delete(save=False)
        item.uploaded_file = None
        item.original_filename = ""
        item.uploaded_at = None
        item.save(update_fields=["uploaded_file", "original_filename", "uploaded_at", "updated_at"])

        return Response(ChecklistItemSerializer(item).data, status=status.HTTP_200_OK)


class ChecklistItemDownloadView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, item_id):
        item = (
            ChecklistItem.objects.select_related("checklist")
            .filter(pk=item_id, checklist__user=request.user)
            .first()
        )
        if item is None or not item.uploaded_file:
            return Response(
                {"error": "File not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        content_type = (
            mimetypes.guess_type(item.original_filename or item.uploaded_file.name)[0]
            or "application/octet-stream"
        )
        response = FileResponse(
            item.uploaded_file.open("rb"),
            content_type=content_type,
        )
        safe_name = (item.original_filename or "document").replace('"', "")
        response["Content-Disposition"] = f'attachment; filename="{safe_name}"'
        response["X-Content-Type-Options"] = "nosniff"
        return response
