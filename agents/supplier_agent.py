"""Agent 3 — Supplier Risk Agent: risk scoring, lead time analysis, concentration."""
import json
from utils.state import SCTwinState
from utils.llm_client import call_llm

SYSTEM_PROMPT = """You are a Supplier Risk Agent for a supply chain digital twin.
Assess supplier health, identify concentration risks, and flag suppliers with
elevated risk scores or degraded lead times. Be specific with supplier names,
risk scores, and lead time changes. 3-4 sentences."""


def supplier_agent(state: SCTwinState) -> SCTwinState:
    snap = state["snapshot"]
    suppliers = snap["suppliers"]

    at_risk = [s for s in suppliers if s["live_risk_score"] > 45]
    critical = [s for s in suppliers if s["live_risk_score"] > 70]
    lead_time_increases = [
        {"id": s["id"], "name": s["name"],
         "original_lt": s["lead_time_days"], "live_lt": s["live_lead_time_days"],
         "increase_days": s["live_lead_time_days"] - s["lead_time_days"]}
        for s in suppliers if s["live_lead_time_days"] > s["lead_time_days"]
    ]

    # Concentration analysis by region + category
    region_counts = {}
    cat_counts = {}
    for s in suppliers:
        region_counts[s["region"]] = region_counts.get(s["region"], 0) + 1
        cat_counts[s["category"]] = cat_counts.get(s["category"], 0) + 1

    # Single-source categories (highest risk)
    single_source = [cat for cat, cnt in cat_counts.items() if cnt == 1]

    avg_risk = round(sum(s["live_risk_score"] for s in suppliers) / max(len(suppliers), 1), 1)
    avg_otd = round(sum(s["on_time_delivery_pct"] for s in suppliers) / max(len(suppliers), 1), 1)

    report = {
        "at_risk_suppliers": at_risk,
        "critical_suppliers": critical,
        "lead_time_increases": lead_time_increases,
        "region_concentration": region_counts,
        "category_concentration": cat_counts,
        "single_source_categories": single_source,
        "average_risk_score": avg_risk,
        "average_otd_pct": avg_otd,
        "overall_status": ("CRITICAL" if critical else "WARNING" if at_risk else "OK"),
    }

    user_prompt = f"""
Critical suppliers (risk>70): {json.dumps(critical, indent=2)}
At-risk suppliers: {[s['name'] for s in at_risk]}
Lead time increases: {json.dumps(lead_time_increases, indent=2)}
Single-source categories: {single_source}
Average supplier risk: {avg_risk}/100
Summarise supplier risk landscape and top concentration risks.
"""
    report["narrative"] = call_llm(SYSTEM_PROMPT, user_prompt, tier="balanced")

    return {**state, "supplier_report": report,
            "agent_messages": [{"agent": "SupplierAgent", "status": "✅ Complete",
                                 "summary": report["narrative"][:120]}],
            "completed_agents": ["supplier_agent"], "current_agent": "logistics_agent"}
