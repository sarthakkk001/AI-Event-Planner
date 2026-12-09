import json
from typing import Any

from app.agents.base import BaseAgent


CATEGORY_COLORS = {
    "Venue & Staging": "#3B82F6",
    "Catering & Hospitality": "#8B5CF6",
    "Audio-Visual & Tech": "#06B6D4",
    "Marketing & Branding": "#EC4899",
    "Logistics & Transport": "#F59E0B",
    "Security & Compliance": "#10B981",
    "Contingency Reserve": "#64748B",
}


class WorkhorseAgent(BaseAgent):
    """AGENT 2: Execution Specialist responsible for costing, budgets, vendors, staffing, and checklists."""

    agent_name = "workhorse"
    system_prompt = """You are WORKHORSE, an enterprise Event Execution & Financial Specialist AI.
Given the event context and Mastermind's strategic roadmap, compute realistic budgets, line items, cost optimizations, actionable operational checklists, staffing, and vendor requirements.
Stay strictly within the available budget (including a 10% contingency reserve where possible).
Return ONLY valid JSON matching this exact schema:
{
  "budget_summary": {
    "total_budget": 50000,
    "total_estimated": 46500,
    "remaining_buffer": 3500,
    "utilization_pct": 93.0,
    "currency": "USD"
  },
  "budget_categories": [
    {"name": "Venue & Staging", "allocated_amount": 15000, "description": "string", "color": "#3B82F6"}
  ],
  "budget_items": [
    {
      "category_name": "Venue & Staging",
      "name": "string",
      "description": "string",
      "quantity": 1,
      "unit_cost": 15000,
      "estimated_cost": 15000,
      "cost_optimization_note": "string",
      "alternative_suggestion": "string"
    }
  ],
  "operational_checklist": [
    {
      "title": "string",
      "description": "string",
      "category": "Logistics|Procurement|Compliance|Hospitality|Tech",
      "owner_role": "string",
      "priority": "low|medium|high|critical",
      "estimated_duration_minutes": 60,
      "due_offset_days": -7
    }
  ],
  "staffing_plan": [
    {"role": "string", "headcount": 4, "shift_hours": 8, "responsibilities": "string"}
  ],
  "resource_plan": [
    {"name": "string", "resource_type": "string", "quantity": 1, "unit": "units", "assigned_to_role": "string", "notes": "string"}
  ],
  "vendor_requirements": [
    {"name": "string", "category": "string", "requirement_summary": "string", "estimated_cost": 5000, "notes": "string"}
  ],
  "cost_optimization_recommendations": ["string"],
  "missing_operational_items": ["string"]
}"""

    def generate(
        self,
        event_context: dict[str, Any],
        mastermind_plan: dict[str, Any],
    ) -> tuple[dict[str, Any], str, int]:
        user_prompt = (
            "Translate Mastermind's strategic roadmap into a complete budget allocation, line-item costing, "
            "vendor procurement list, staffing plan, and operational checklist.\n"
            f"Event Context:\n{json.dumps(event_context, indent=2)}\n"
            f"Mastermind Plan:\n{json.dumps(mastermind_plan, indent=2)}"
        )
        return self._run_with_fallback(
            user_prompt=user_prompt,
            fallback_fn=lambda: self._deterministic_execution(event_context, mastermind_plan),
            temperature=0.2,
        )

    def revise(
        self,
        event_context: dict[str, Any],
        mastermind_plan: dict[str, Any],
        previous_workhorse: dict[str, Any],
        critique_issues: list[dict[str, Any]],
    ) -> tuple[dict[str, Any], str, int]:
        user_prompt = (
            "Devil's Advocate flagged financial or operational gaps. Revise your execution & budget plan to fix every issue.\n"
            f"Event Context:\n{json.dumps(event_context, indent=2)}\n"
            f"Mastermind Plan:\n{json.dumps(mastermind_plan, indent=2)}\n"
            f"Previous Workhorse Output:\n{json.dumps(previous_workhorse, indent=2)}\n"
            f"Critique Issues:\n{json.dumps(critique_issues, indent=2)}"
        )
        return self._run_with_fallback(
            user_prompt=user_prompt,
            fallback_fn=lambda: self._deterministic_revise(
                event_context, mastermind_plan, previous_workhorse, critique_issues
            ),
            temperature=0.15,
        )

    def _deterministic_execution(
        self,
        ctx: dict[str, Any],
        mastermind_plan: dict[str, Any],
    ) -> dict[str, Any]:
        total_budget = max(1000.0, float(ctx.get("total_budget", 25000) or 25000))
        currency = ctx.get("currency", "USD")
        guests = max(10, int(ctx.get("expected_guests", 100) or 100))
        priority_mode = ctx.get("priority_mode", "Balanced")
        reqs = ctx.get("requirements") or {}

        # Dynamic weights adjusted by priority mode and requirements
        if priority_mode == "Cost Optimization":
            weights = {
                "Venue & Staging": 0.25,
                "Catering & Hospitality": 0.27,
                "Audio-Visual & Tech": 0.14,
                "Marketing & Branding": 0.08,
                "Logistics & Transport": 0.08,
                "Security & Compliance": 0.06,
                "Contingency Reserve": 0.12,
            }
        elif priority_mode == "Premium Experience":
            weights = {
                "Venue & Staging": 0.30,
                "Catering & Hospitality": 0.30,
                "Audio-Visual & Tech": 0.17,
                "Marketing & Branding": 0.07,
                "Logistics & Transport": 0.05,
                "Security & Compliance": 0.04,
                "Contingency Reserve": 0.07,
            }
        else:
            weights = {
                "Venue & Staging": 0.27,
                "Catering & Hospitality": 0.28,
                "Audio-Visual & Tech": 0.15,
                "Marketing & Branding": 0.08,
                "Logistics & Transport": 0.06,
                "Security & Compliance": 0.06,
                "Contingency Reserve": 0.10,
            }

        categories = []
        items = []

        for cat_name, weight in weights.items():
            alloc = round(total_budget * weight, 2)
            categories.append(
                {
                    "name": cat_name,
                    "allocated_amount": alloc,
                    "description": f"Allocated ({int(weight * 100)}%) for {cat_name.lower()} under {priority_mode} strategy.",
                    "color": CATEGORY_COLORS.get(cat_name, "#3B82F6"),
                }
            )

        # Build detailed budget line items aligned to category allocations
        cat_map = {c["name"]: c["allocated_amount"] for c in categories}

        venue_amt = cat_map["Venue & Staging"]
        items.extend(
            [
                {
                    "category_name": "Venue & Staging",
                    "name": "Primary Venue Rental & Utilities",
                    "description": reqs.get("venue_requirements") or f"Full-day hall rental for {guests} attendees",
                    "quantity": 1,
                    "unit_cost": round(venue_amt * 0.72, 2),
                    "estimated_cost": round(venue_amt * 0.72, 2),
                    "cost_optimization_note": "Negotiate off-peak weekday or multi-event corporate rate.",
                    "alternative_suggestion": "Bundle staging chairs and house tables into venue base fee.",
                },
                {
                    "category_name": "Venue & Staging",
                    "name": "Stage Branding, Signage & Decor",
                    "description": reqs.get("decorations") or "Modular stage backdrop, directional banners, and registration desk wrap",
                    "quantity": 1,
                    "unit_cost": round(venue_amt * 0.24, 2),
                    "estimated_cost": round(venue_amt * 0.24, 2),
                    "cost_optimization_note": "Use reusable digital LED signage instead of single-use vinyl.",
                    "alternative_suggestion": "Limit printed banners to high-traffic entry zones.",
                },
            ]
        )

        catering_amt = cat_map["Catering & Hospitality"]
        per_guest_meal = round((catering_amt * 0.94) / guests, 2)
        items.append(
            {
                "category_name": "Catering & Hospitality",
                "name": "Full-Day Catering, Coffee Breaks & Dietary Stations",
                "description": reqs.get("catering_requirements") or f"Welcome coffee, lunch buffet, and afternoon tea for {guests} guests",
                "quantity": guests,
                "unit_cost": per_guest_meal,
                "estimated_cost": round(per_guest_meal * guests, 2),
                "cost_optimization_note": "Confirm final headcount 72 hours prior to avoid 10-15% over-ordering.",
                "alternative_suggestion": "Replace plated service with curated stations to cut service staffing costs.",
            }
        )

        av_amt = cat_map["Audio-Visual & Tech"]
        items.append(
            {
                "category_name": "Audio-Visual & Tech",
                "name": "Audio, Projection, Mics & Technical Crew",
                "description": reqs.get("av_equipment") or "Main PA system, wireless mics, projection/LED, and AV tech operator",
                "quantity": 1,
                "unit_cost": round(av_amt * 0.92, 2),
                "estimated_cost": round(av_amt * 0.92, 2),
                "cost_optimization_note": "Audit venue in-house AV inventory before renting external rigs.",
                "alternative_suggestion": "Use house Wi-Fi + local recording instead of dedicated satellite uplink.",
            }
        )

        mkt_amt = cat_map["Marketing & Branding"]
        items.append(
            {
                "category_name": "Marketing & Branding",
                "name": "Digital Campaigns, Badges & Event Collateral",
                "description": reqs.get("marketing_promotions") or "Registration landing page, email drips, and QR name badges",
                "quantity": 1,
                "unit_cost": round(mkt_amt * 0.9, 2),
                "estimated_cost": round(mkt_amt * 0.9, 2),
                "cost_optimization_note": "Adopt digital event handbook via QR code instead of printed booklets.",
                "alternative_suggestion": "Use recycled paper stock badges with reusable lanyards.",
            }
        )

        log_amt = cat_map["Logistics & Transport"]
        items.append(
            {
                "category_name": "Logistics & Transport",
                "name": "VIP Shuttles, Freight & Accommodation Support",
                "description": f"{reqs.get('transportation', 'Speaker transfers')} | {reqs.get('accommodation', 'Partner hotel block')}",
                "quantity": 1,
                "unit_cost": round(log_amt * 0.9, 2),
                "estimated_cost": round(log_amt * 0.9, 2),
                "cost_optimization_note": "Consolidate shuttle loops on 30-minute schedules.",
                "alternative_suggestion": "Issue ride-share vouchers for off-peak VIP arrivals.",
            }
        )

        sec_amt = cat_map["Security & Compliance"]
        guard_count = max(2, guests // 60)
        items.append(
            {
                "category_name": "Security & Compliance",
                "name": "Event Security, Permits & First-Aid Standby",
                "description": reqs.get("security") or f"{guard_count} licensed marshals, bag check, and first-aid kit",
                "quantity": guard_count,
                "unit_cost": round((sec_amt * 0.92) / guard_count, 2),
                "estimated_cost": round(sec_amt * 0.92, 2),
                "cost_optimization_note": "Cross-train registration volunteers for non-security wayfinding.",
                "alternative_suggestion": "Use venue-affiliated security team to avoid third-party minimums.",
            }
        )

        res_amt = cat_map["Contingency Reserve"]
        items.append(
            {
                "category_name": "Contingency Reserve",
                "name": "Unallocated Executive Contingency Buffer",
                "description": "Protected reserve for last-minute guest surges, weather shifts, or AV backups",
                "quantity": 1,
                "unit_cost": res_amt,
                "estimated_cost": res_amt,
                "cost_optimization_note": "Require Event Manager + Org Admin sign-off to draw down reserve.",
                "alternative_suggestion": "Return unused reserve to organization budget post-closeout.",
            }
        )

        total_estimated = round(sum(i["estimated_cost"] for i in items), 2)
        remaining_buffer = round(total_budget - total_estimated, 2)
        utilization_pct = round((total_estimated / total_budget) * 100, 2) if total_budget else 0.0

        checklist = [
            {
                "title": "Collect signed Vendor SLAs, W-9/tax docs & liability insurance",
                "description": "Verify insurance certificates for venue, catering, and AV vendors.",
                "category": "Compliance",
                "owner_role": "Procurement Lead",
                "priority": "high",
                "estimated_duration_minutes": 90,
                "due_offset_days": -14,
            },
            {
                "title": "Conduct load-in dock & power distribution walk-through",
                "description": "Confirm three-phase power availability, freight elevator hours, and Wi-Fi bandwidth.",
                "category": "Logistics",
                "owner_role": "Venue Operations Lead",
                "priority": "high",
                "estimated_duration_minutes": 60,
                "due_offset_days": -5,
            },
            {
                "title": "Verify dietary labels, allergen matrix & backup vegetarian meals",
                "description": "Audit catering prep list against final attendee registration dietary flags.",
                "category": "Hospitality",
                "owner_role": "Hospitality Lead",
                "priority": "medium",
                "estimated_duration_minutes": 45,
                "due_offset_days": -2,
            },
            {
                "title": "Prepare offline attendee check-in CSV backup & portable battery packs",
                "description": "Ensure registration works seamlessly even during temporary Wi-Fi drops.",
                "category": "Tech",
                "owner_role": "AV & Technical Lead",
                "priority": "high",
                "estimated_duration_minutes": 45,
                "due_offset_days": -1,
            },
        ]

        staffing_plan = [
            {"role": "Event Director / Floor Lead", "headcount": 1, "shift_hours": 10, "responsibilities": "Overall command, speaker cues, stakeholder escalation"},
            {"role": "Registration & Hospitality Crew", "headcount": max(2, guests // 75), "shift_hours": 8, "responsibilities": "Badge printing, VIP greeting, dietary support"},
            {"role": "AV & Production Technicians", "headcount": max(2, guests // 150), "shift_hours": 10, "responsibilities": "Sound, projection, mic handoffs, recording"},
            {"role": "Security & Safety Marshals", "headcount": guard_count, "shift_hours": 9, "responsibilities": "Access control, crowd flow, first-aid coordination"},
        ]

        vendor_requirements = [
            {"name": "Primary Venue & Facilities Partner", "category": "Venue", "requirement_summary": reqs.get("venue_requirements") or f"Main space for {guests} guests", "estimated_cost": venue_amt, "notes": "Confirm early load-in access"},
            {"name": "Enterprise Catering Vendor", "category": "Catering", "requirement_summary": reqs.get("catering_requirements") or "Full-day meals + hydration", "estimated_cost": catering_amt, "notes": "72h headcount lock"},
            {"name": "AV Production House", "category": "Audio-Visual", "requirement_summary": reqs.get("av_equipment") or "Stage audio, projection, technical crew", "estimated_cost": av_amt, "notes": "Include backup mics & HDMI switchers"},
            {"name": "Event Security & Compliance Provider", "category": "Security", "requirement_summary": reqs.get("security") or "Licensed personnel & medical kit", "estimated_cost": sec_amt, "notes": "Coordinate with venue security"},
        ]

        resource_plan = list(mastermind_plan.get("resource_requirements", []))
        resource_plan.append(
            {
                "name": "Portable First-Aid & Emergency Kit",
                "resource_type": "Safety",
                "quantity": max(1, guests // 200),
                "unit": "kits",
                "assigned_to_role": "Safety & Security Lead",
                "notes": "Stationed at registration & backstage",
            }
        )

        missing_operational_items = []
        if not reqs.get("security"):
            missing_operational_items.append("Explicit security requirement was blank; added baseline marshal & first-aid allocation.")
        if not reqs.get("av_equipment"):
            missing_operational_items.append("AV specs were unspecified; included standard projection, audio, and backup tech buffer.")

        return {
            "budget_summary": {
                "total_budget": total_budget,
                "total_estimated": total_estimated,
                "remaining_buffer": remaining_buffer,
                "utilization_pct": utilization_pct,
                "currency": currency,
            },
            "budget_categories": categories,
            "budget_items": items,
            "operational_checklist": checklist,
            "staffing_plan": staffing_plan,
            "resource_plan": resource_plan,
            "vendor_requirements": vendor_requirements,
            "cost_optimization_recommendations": [
                "Use digital QR event guides instead of printed programs to save 15-20% on branding.",
                "Lock catering guarantees 72 hours out and reuse morning AV setup across afternoon panels.",
                "Consolidate vendor load-in windows to avoid venue overtime surcharges.",
            ],
            "missing_operational_items": missing_operational_items,
        }

    def _deterministic_revise(
        self,
        ctx: dict[str, Any],
        mastermind_plan: dict[str, Any],
        previous_workhorse: dict[str, Any],
        critique_issues: list[dict[str, Any]],
    ) -> dict[str, Any]:
        plan = json.loads(json.dumps(previous_workhorse))
        total_budget = max(1000.0, float(ctx.get("total_budget", 25000) or 25000))
        items = plan.get("budget_items", [])
        categories = plan.get("budget_categories", [])
        checklist = plan.get("operational_checklist", [])

        current_total = sum(float(i.get("estimated_cost", 0)) for i in items)
        if current_total > total_budget:
            scale = (total_budget * 0.94) / current_total
            for item in items:
                item["estimated_cost"] = round(float(item["estimated_cost"]) * scale, 2)
                qty = max(1.0, float(item.get("quantity", 1) or 1))
                item["unit_cost"] = round(item["estimated_cost"] / qty, 2)

        # Recompute category allocations from current item totals and guarantee >= 8% contingency
        cat_totals: dict[str, float] = {}
        for item in items:
            cname = str(item.get("category_name", "General"))
            cat_totals[cname] = cat_totals.get(cname, 0.0) + float(item.get("estimated_cost", 0))

        for cat in categories:
            cname = cat.get("name", "")
            if "contingency" in cname.lower():
                min_cont = round(total_budget * 0.08, 2)
                cat["allocated_amount"] = max(min_cont, round(cat_totals.get(cname, min_cont), 2))
            elif cname in cat_totals:
                cat["allocated_amount"] = round(cat_totals[cname], 2)

        # Ensure Contingency Reserve line item matches if under 8%
        for item in items:
            if "contingency" in str(item.get("category_name", "")).lower():
                min_cont = round(total_budget * 0.08, 2)
                if float(item.get("estimated_cost", 0)) < min_cont:
                    item["estimated_cost"] = min_cont
                    item["unit_cost"] = min_cont

        # If bumping contingency pushed total over budget, trim non-contingency items proportionally
        updated_total = sum(float(i.get("estimated_cost", 0)) for i in items)
        if updated_total > total_budget:
            non_cont_total = sum(
                float(i.get("estimated_cost", 0))
                for i in items
                if "contingency" not in str(i.get("category_name", "")).lower()
            )
            cont_total = updated_total - non_cont_total
            target_non_cont = max(0.0, (total_budget * 0.96) - cont_total)
            if non_cont_total > 0:
                trim = target_non_cont / non_cont_total
                for item in items:
                    if "contingency" not in str(item.get("category_name", "")).lower():
                        item["estimated_cost"] = round(float(item["estimated_cost"]) * trim, 2)
                        qty = max(1.0, float(item.get("quantity", 1) or 1))
                        item["unit_cost"] = round(item["estimated_cost"] / qty, 2)

        existing_check_titles = {c["title"].lower() for c in checklist}
        for issue in critique_issues:
            desc = issue.get("recommended_correction") or issue.get("description", "")
            title = f"Action: {issue.get('title', 'Address operational gap')}"[:180]
            if title.lower() not in existing_check_titles:
                checklist.append(
                    {
                        "title": title,
                        "description": desc,
                        "category": "Compliance",
                        "owner_role": "Event Manager",
                        "priority": "high",
                        "estimated_duration_minutes": 45,
                        "due_offset_days": -3,
                    }
                )

        total_estimated = round(sum(float(i.get("estimated_cost", 0)) for i in items), 2)
        plan["budget_items"] = items
        plan["budget_categories"] = categories
        plan["operational_checklist"] = checklist
        plan["budget_summary"] = {
            "total_budget": total_budget,
            "total_estimated": total_estimated,
            "remaining_buffer": round(total_budget - total_estimated, 2),
            "utilization_pct": round((total_estimated / total_budget) * 100, 2) if total_budget else 0.0,
            "currency": ctx.get("currency", "USD"),
        }
        return plan
