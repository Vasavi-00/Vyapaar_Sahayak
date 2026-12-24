from decimal import Decimal

# Conservative upper bounds (in INR) for turnover ranges used by deterministic checks
TURNOVER_RANGE_UPPER_BOUNDS = {
    "below_20l": Decimal("2000000"),
    "20l_to_40l": Decimal("4000000"),
    "40l_to_1_5cr": Decimal("15000000"),
    "1_5cr_to_5cr": Decimal("50000000"),
    "5cr_to_50cr": Decimal("500000000"),
    "50cr_to_250cr": Decimal("2500000000"),
    "above_250cr": None,  # Unbounded upper range — requires exact verification
}

FOOD_KEYWORDS = (
    "food",
    "restaurant",
    "bakery",
    "catering",
    "cafe",
    "sweet",
    "dairy",
    "grocery",
    "hotel",
    "beverage",
)


def _evaluate_udyam(profile, rule):
    params = rule.parameters or {}
    micro_inv = Decimal(str(params.get("micro_investment_max", "25000000")))  # ₹2.5 Cr
    micro_turn = Decimal(str(params.get("micro_turnover_max", "100000000")))  # ₹10 Cr
    small_inv = Decimal(str(params.get("small_investment_max", "250000000")))  # ₹25 Cr
    small_turn = Decimal(str(params.get("small_turnover_max", "1000000000")))  # ₹100 Cr
    medium_inv = Decimal(str(params.get("medium_investment_max", "1250000000")))  # ₹125 Cr
    medium_turn = Decimal(str(params.get("medium_turnover_max", "5000000000")))  # ₹500 Cr

    info = {
        "sector_classification": profile.get_sector_classification_display() or "Not provided",
        "approximate_investment_inr": (
            str(profile.approximate_investment)
            if profile.approximate_investment is not None
            else "Not provided"
        ),
        "annual_turnover_range": profile.get_annual_turnover_range_display() or "Not provided",
    }

    missing = []
    if profile.approximate_investment is None:
        missing.append("Approximate investment in plant/machinery/equipment")
    if not profile.annual_turnover_range:
        missing.append("Annual turnover range")
    if not profile.sector_classification:
        missing.append("Sector classification (Manufacturing / Trading / Services)")

    if missing:
        return {
            "result_status": "more_information_required",
            "classification": "",
            "reason": (
                "Investment, annual turnover range, and sector classification are required "
                "to compare your business against the notified MSME criteria (S.O. 1364(E))."
            ),
            "relevant_business_info": info,
            "missing_fields": missing,
        }

    inv = profile.approximate_investment
    turn_upper = TURNOVER_RANGE_UPPER_BOUNDS.get(profile.annual_turnover_range)

    if turn_upper is None or inv > medium_inv:
        if inv > medium_inv:
            return {
                "result_status": "not_currently_applicable",
                "classification": "Above MSME Medium Investment Limit",
                "reason": (
                    "Reported investment exceeds the Medium Enterprise investment limit "
                    "in the active rule parameters. Verify your exact ITR-linked plant & "
                    "machinery figure officially if unsure."
                ),
                "relevant_business_info": info,
                "missing_fields": [],
            }
        return {
            "result_status": "official_verification_required",
            "classification": "Check Exact Turnover Figure",
            "reason": (
                "Your turnover range is above ₹250 Crore. Because the MSME Medium Enterprise "
                "limit extends up to ₹500 Crore (excluding export turnover), exact turnover "
                "verification is required on the official Udyam portal."
            ),
            "relevant_business_info": info,
            "missing_fields": [],
        }

    if inv <= micro_inv and turn_upper <= micro_turn:
        classification = "Micro Enterprise"
    elif inv <= small_inv and turn_upper <= small_turn:
        classification = "Small Enterprise"
    elif inv <= medium_inv and turn_upper <= medium_turn:
        classification = "Medium Enterprise"
    else:
        return {
            "result_status": "official_verification_required",
            "classification": "Verify Composite Criteria",
            "reason": (
                "Exact investment and turnover (excluding exports) need official verification "
                "against composite MSME limits on udyamregistration.gov.in."
            ),
            "relevant_business_info": info,
            "missing_fields": [],
        }

    return {
        "result_status": "potentially_applicable",
        "classification": classification,
        "reason": (
            f"Based on your reported investment and turnover range, your business falls within "
            f"the indicative {classification} band under the active MSME classification rule "
            "(composite criteria — verify officially on udyamregistration.gov.in)."
        ),
        "relevant_business_info": info,
        "missing_fields": [],
    }


def _evaluate_gst(profile, rule):
    params = rule.parameters or {}
    special_states = {s.lower() for s in params.get("special_category_states", [])}
    state_lower = (profile.state or "").strip().lower()
    is_special_state = state_lower in special_states

    info = {
        "state": profile.state or "Not provided",
        "sector_classification": profile.get_sector_classification_display() or "Not provided",
        "annual_turnover_range": profile.get_annual_turnover_range_display() or "Not provided",
        "interstate_supply": (
            "Yes" if profile.interstate_supply is True
            else "No" if profile.interstate_supply is False
            else "Not provided"
        ),
        "online_selling": (
            "Yes" if profile.online_selling is True
            else "No" if profile.online_selling is False
            else "Not provided"
        ),
    }

    # Compulsory triggers first
    if profile.interstate_supply is True or profile.online_selling is True:
        triggers = []
        if profile.interstate_supply is True:
            triggers.append("interstate taxable supplies")
        if profile.online_selling is True:
            triggers.append("selling online / via e-commerce")
        return {
            "result_status": "potentially_applicable",
            "classification": "Compulsory Registration Check",
            "reason": (
                f"You indicated {', '.join(triggers)}. Under GST provisions, these scenarios "
                "frequently trigger registration regardless of basic turnover limits (some "
                "exemptions apply for specific service/intra-state supplies). Verify officially "
                "on gst.gov.in or with a qualified tax professional."
            ),
            "relevant_business_info": info,
            "missing_fields": [],
        }

    missing = []
    if not profile.state:
        missing.append("State")
    if not profile.annual_turnover_range:
        missing.append("Annual turnover range")
    if profile.interstate_supply is None:
        missing.append("Whether you make interstate supplies")
    if profile.online_selling is None:
        missing.append("Whether you sell online / via e-commerce")

    if missing:
        return {
            "result_status": "more_information_required",
            "classification": "",
            "reason": (
                "GST applicability depends on your state, turnover range, interstate supplies, "
                "and e-commerce activity."
            ),
            "relevant_business_info": info,
            "missing_fields": missing,
        }

    if profile.annual_turnover_range in {
        "40l_to_1_5cr",
        "1_5cr_to_5cr",
        "5cr_to_50cr",
        "50cr_to_250cr",
        "above_250cr",
    }:
        return {
            "result_status": "potentially_applicable",
            "classification": "Turnover Threshold Check",
            "reason": (
                "Your reported annual turnover range exceeds standard ₹40 Lakh / ₹20 Lakh "
                "threshold bands. GST registration is potentially applicable unless your supplies "
                "are wholly exempt. Verify current rules on gst.gov.in."
            ),
            "relevant_business_info": info,
            "missing_fields": [],
        }

    if profile.annual_turnover_range == "20l_to_40l":
        if is_special_state or profile.sector_classification == "services":
            return {
                "result_status": "potentially_applicable",
                "classification": "₹20 Lakh Band Check",
                "reason": (
                    "For service providers or businesses in special-category threshold states, "
                    "turnover between ₹20 Lakh and ₹40 Lakh often crosses the registration threshold. "
                    "Verify exact state and supply-type thresholds on gst.gov.in."
                ),
                "relevant_business_info": info,
                "missing_fields": [],
            }
        return {
            "result_status": "official_verification_required",
            "classification": "Borderline Threshold (₹20L–₹40L)",
            "reason": (
                "Your turnover is in the ₹20 Lakh – ₹40 Lakh band. Goods-only suppliers in "
                "standard states may qualify for higher thresholds, while mixed/service supplies "
                "or specific states have lower thresholds. Confirm officially on gst.gov.in."
            ),
            "relevant_business_info": info,
            "missing_fields": [],
        }

    return {
        "result_status": "not_currently_applicable",
        "classification": "Below Standard Threshold Band",
        "reason": (
            "With turnover below ₹20 Lakh and no reported interstate or online selling, "
            "GST registration is typically not mandatory unless another compulsory category "
            "applies (or you opt in voluntarily). Verify exceptions for your state on gst.gov.in."
        ),
        "relevant_business_info": info,
        "missing_fields": [],
    }


def _evaluate_fssai(profile, _rule):
    activity_lower = (profile.business_activity or "").lower()
    is_food = (
        profile.business_type == "food"
        or (
            bool(profile.food_business_subtype)
            and profile.food_business_subtype != "not_applicable"
        )
        or any(kw in activity_lower for kw in FOOD_KEYWORDS)
    )

    info = {
        "business_type": profile.get_business_type_display(),
        "business_activity": profile.business_activity or "Not provided",
        "food_business_subtype": profile.get_food_business_subtype_display() or "Not provided",
        "annual_turnover_range": profile.get_annual_turnover_range_display() or "Not provided",
    }

    if not is_food:
        return {
            "result_status": "not_currently_applicable",
            "classification": "Non-Food Business",
            "reason": (
                "Your profile does not indicate food manufacturing, catering, restaurant, "
                "retail, or storage activities. If your business handles any food or beverages, "
                "update your business activity and re-run this check."
            ),
            "relevant_business_info": info,
            "missing_fields": [],
        }

    missing = []
    if not profile.food_business_subtype or profile.food_business_subtype == "not_applicable":
        missing.append("Food business category")
    if not profile.annual_turnover_range:
        missing.append("Annual turnover range")

    if missing:
        return {
            "result_status": "more_information_required",
            "classification": "Food Business Operator (FBO)",
            "reason": (
                "FSSAI registration or licensing generally applies to food businesses, "
                "but your specific food category and turnover range are needed to indicate "
                "whether Basic Registration, State License, or Central License applies."
            ),
            "relevant_business_info": info,
            "missing_fields": missing,
        }

    if profile.food_business_subtype in {"petty_retail", "home_based"} and profile.annual_turnover_range == "below_20l":
        classification = "Verify Basic Registration vs State License"
    elif profile.food_business_subtype in {"manufacturing", "wholesale_distribution"}:
        classification = "Verify State or Central License on FoSCoS"
    else:
        classification = "Verify Applicable License Tier on FoSCoS"

    return {
        "result_status": "potentially_applicable",
        "classification": classification,
        "reason": (
            "As a Food Business Operator (FBO), FSSAI compliance is generally required. "
            "Exact tier (Basic Registration, State License, or Central License) depends on "
            "production capacity, turnover, and multi-state operations — confirm using the "
            "official eligibility checker on foscos.fssai.gov.in."
        ),
        "relevant_business_info": info,
        "missing_fields": [],
    }


def _evaluate_shops_and_establishments(profile, _rule):
    info = {
        "state": profile.state or "Not provided",
        "district": profile.district or "Not provided",
        "business_type": profile.get_business_type_display(),
        "employee_count": (
            str(profile.employee_count)
            if profile.employee_count is not None
            else "Not provided"
        ),
    }

    missing = []
    if not profile.state:
        missing.append("State")
    if profile.employee_count is None:
        missing.append("Employee count")

    if missing:
        return {
            "result_status": "more_information_required",
            "classification": "",
            "reason": (
                "Shops and Establishments rules and employee-count exemptions vary by state. "
                "Provide your state and employee count to review applicability."
            ),
            "relevant_business_info": info,
            "missing_fields": missing,
        }

    return {
        "result_status": "official_verification_required",
        "classification": f"State Act Review ({profile.state})",
        "reason": (
            f"Shops and Establishments registration in {profile.state} is governed by that "
            "state's own Act, with state-specific employee thresholds, exemptions, filing "
            "timelines, and fees. Confirm directly on your State Labour Department portal."
        ),
        "relevant_business_info": info,
        "missing_fields": [],
    }


EVALUATORS = {
    "udyam-registration": _evaluate_udyam,
    "gst-registration": _evaluate_gst,
    "fssai-registration": _evaluate_fssai,
    "shops-and-establishments": _evaluate_shops_and_establishments,
}


def evaluate_service_for_profile(profile, service, rule):
    """Run the deterministic evaluator for a given service using an active EligibilityRule."""
    evaluator = EVALUATORS.get(service.slug)
    if evaluator is None:
        return {
            "result_status": "official_verification_required",
            "classification": "",
            "reason": (
                "Automated eligibility rules for this service are not yet active. "
                "Please verify applicability directly on the official government portal."
            ),
            "relevant_business_info": {
                "business_type": profile.get_business_type_display(),
                "state": profile.state or "Not provided",
            },
            "missing_fields": [],
        }

    return evaluator(profile, rule)
