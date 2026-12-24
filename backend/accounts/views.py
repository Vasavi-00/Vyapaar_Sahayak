from django.shortcuts import render

# Create your views here.
from rest_framework import generics
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import (
    RegisterSerializer,
    BusinessProfileSerializer,
)


class RegisterView(generics.CreateAPIView):

    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]


class BusinessProfileView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        try:
            profile = request.user.business_profile
        except Exception:
            return Response(
                {"message": "Business profile not found."},
                status=404
            )

        serializer = BusinessProfileSerializer(profile)

        return Response(serializer.data)

    def patch(self, request):

        try:
            profile = request.user.business_profile
        except Exception:
            return Response(
                {"message": "Business profile not found."},
                status=404
            )

        serializer = BusinessProfileSerializer(
            profile,
            data=request.data,
            partial=True
        )

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(serializer.errors, status=400)