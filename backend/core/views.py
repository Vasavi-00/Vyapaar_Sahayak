from django.shortcuts import render
from django.http import JsonResponse
# Create your views here.

def health_check(request):
    return JsonResponse({
        "status": "success",
        "message": "Vyapaar Sahayak backend is running!",
        "application": "Vyapaar Sahayak"
    })