from django.urls import path

from .views import (
    EligibilityResultsView,
    EligibilityRuleListView,
    EvaluateEligibilityView,
)

urlpatterns = [
    path("rules/", EligibilityRuleListView.as_view(), name="eligibility_rules"),
    path("results/", EligibilityResultsView.as_view(), name="eligibility_results"),
    path("evaluate/", EvaluateEligibilityView.as_view(), name="eligibility_evaluate"),
]
