from django.urls import path

from .views import GovernmentServiceDetailView, GovernmentServiceListView

urlpatterns = [
    path("", GovernmentServiceListView.as_view(), name="service_list"),
    path("<slug:slug>/", GovernmentServiceDetailView.as_view(), name="service_detail"),
]
