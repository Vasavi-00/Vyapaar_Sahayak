from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import BusinessProfile
from .serializers import BusinessProfileSerializer, RegisterSerializer


class RegisterView(generics.CreateAPIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        return Response(
            {"message": "Logged out successfully."},
            status=status.HTTP_200_OK,
        )


class BusinessProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def _get_profile(self, user):
        try:
            return user.business_profile
        except BusinessProfile.DoesNotExist:
            return None

    def get(self, request):
        profile = self._get_profile(request.user)
        if profile is None:
            return Response(
                {"message": "Business profile not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = BusinessProfileSerializer(profile)
        return Response(serializer.data)

    def patch(self, request):
        profile = self._get_profile(request.user)
        if profile is None:
            return Response(
                {"message": "Business profile not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = BusinessProfileSerializer(
            profile,
            data=request.data,
            partial=True,
        )

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class BusinessInsightsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            profile = request.user.business_profile
        except BusinessProfile.DoesNotExist:
            return Response(
                {"message": "Business profile not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        completion = profile.get_completion_summary()
        return Response(
            {
                **completion,
                "business_summary": {
                    "business_name": profile.business_name,
                    "business_type": profile.business_type,
                    "sector_classification": profile.sector_classification,
                    "state": profile.state,
                    "district": profile.district,
                    "establishment_status": profile.establishment_status,
                    "preferred_language": profile.preferred_language,
                },
                "recommendations": profile.get_recommended_services(),
            },
            status=status.HTTP_200_OK,
        )
