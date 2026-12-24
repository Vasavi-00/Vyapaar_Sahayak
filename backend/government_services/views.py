from django.db.models import Count, Q
from rest_framework import generics
from rest_framework.permissions import AllowAny

from .models import GovernmentService
from .serializers import (
    GovernmentServiceDetailSerializer,
    GovernmentServiceListSerializer,
)


class GovernmentServiceListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = GovernmentServiceListSerializer

    def get_queryset(self):
        queryset = (
            GovernmentService.objects.exclude(availability_status="disabled")
            .annotate(document_count=Count("document_requirements"))
            .order_by("-is_featured", "name")
        )

        search = (self.request.query_params.get("search") or "").strip()
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(short_description__icontains=search)
                | Q(slug__icontains=search)
            )

        category = (self.request.query_params.get("category") or "").strip()
        if category:
            queryset = queryset.filter(category=category)

        status_filter = (self.request.query_params.get("status") or "").strip()
        if status_filter in {"available", "coming_soon"}:
            queryset = queryset.filter(availability_status=status_filter)

        return queryset


class GovernmentServiceDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = GovernmentServiceDetailSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return (
            GovernmentService.objects.exclude(availability_status="disabled")
            .prefetch_related("sources", "document_requirements")
        )
