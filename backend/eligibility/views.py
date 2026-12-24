from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import BusinessProfile
from .engine import evaluate_service_for_profile
from .models import EligibilityEvaluation, EligibilityRule
from .serializers import (
    EligibilityEvaluationSerializer,
    EligibilityRuleSerializer,
)


class EligibilityRuleListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = EligibilityRuleSerializer

    def get_queryset(self):
        return EligibilityRule.objects.filter(is_active=True).select_related("service")


class EligibilityResultsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        evaluations = (
            EligibilityEvaluation.objects.filter(user=request.user)
            .select_related("service", "rule")
            .order_by("service__name")
        )
        serializer = EligibilityEvaluationSerializer(evaluations, many=True)
        return Response(
            {
                "disclaimer": (
                    "Eligibility results are preliminary rule-based guidance, not confirmed "
                    "legal determinations. Always verify requirements on official government portals."
                ),
                "results": serializer.data,
            }
        )


class EvaluateEligibilityView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            profile = request.user.business_profile
        except BusinessProfile.DoesNotExist:
            return Response(
                {"error": "Please complete your business profile before checking eligibility."},
                status=status.HTTP_404_NOT_FOUND,
            )

        service_slug = (request.data.get("service_slug") or "").strip()

        rules_qs = EligibilityRule.objects.filter(
            is_active=True,
            service__availability_status="available",
        ).select_related("service")

        if service_slug:
            rules_qs = rules_qs.filter(service__slug=service_slug)

        rules = list(rules_qs)
        if service_slug and not rules:
            return Response(
                {"error": "No active eligibility rule found for this service."},
                status=status.HTTP_404_NOT_FOUND,
            )

        saved_results = []
        for rule in rules:
            outcome = evaluate_service_for_profile(profile, rule.service, rule)
            evaluation, _ = EligibilityEvaluation.objects.update_or_create(
                user=request.user,
                service=rule.service,
                defaults={
                    "rule": rule,
                    "result_status": outcome["result_status"],
                    "classification": outcome["classification"],
                    "reason": outcome["reason"],
                    "relevant_business_info": outcome["relevant_business_info"],
                    "missing_fields": outcome["missing_fields"],
                },
            )
            saved_results.append(evaluation)

        serializer = EligibilityEvaluationSerializer(saved_results, many=True)
        return Response(
            {
                "disclaimer": (
                    "Eligibility results are preliminary rule-based guidance, not confirmed "
                    "legal determinations. Always verify requirements on official government portals."
                ),
                "count": len(saved_results),
                "results": serializer.data,
            },
            status=status.HTTP_200_OK,
        )
