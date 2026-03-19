"""Agent 7 — Synthesis Agent: resilience score, executive narrative, final KPIs."""
import json
from utils.state import SCTwinState
from utils.llm_client import call_llm
from data.sc_simulator import NETWORK

SYSTEM_PROMPT = """You are the Chief Supply Chain Intelligence Synthesiser.
Consolidate all agent findings into a single executive brief that answers:
1. What is the overall supply chain resilience status?
2. What is the primary risk and financial exposure?
3. What are the top 3 immediate actions?
4. What is the 14-day outlook with vs without intervention?
Write in direct operational language with specific numbers. 7-9 sentences.
End with VERDICT: MONITOR / INTERVENE / ESCALATE"""


def synthesis_agent(state: SCTwinState) -> SCTwinState:
    demand_rpt    = state.get("demand_report", {}) or {}
    inv_rpt       = state.get("inventory_report", {}) or {}
    supplier_rpt  = state.get("supplier_report", {}) or {}
    logistics_rpt = state.get("logistics_report", {}) or {}
    disruption_rpt= state.get("disruption_report", {}) or {}
    opt_rpt       = state.get("optimization_report", {}) or {}
    snap          = state["snapshot"]

    # ── Resilience score (0–100, 5 components) ────────────────────────────────
    # Demand health (20)
    d_score = 20 if demand_rpt.get("overall_status") == "OK" else (10 if demand_rpt.get("overall_status") == "WARNING" else 4)
    # Inventory (25)
    i_score = 25 if inv_rpt.get("overall_status") == "OK" else (13 if inv_rpt.get("overall_status") == "WARNING" else 5)
    # Supplier (25)
    avg_risk = supplier_rpt.get("average_risk_score", 30)
    s_score = round(25 * (1 - avg_risk / 100), 1)
    # Logistics (20)
    max_delay = logistics_rpt.get("max_delay_days", 0)
    l_score = max(0, 20 - max_delay * 2)
    # Impact (10)
    impact = disruption_rpt.get("impact_score", 0)
    x_score = max(0, 10 - impact * 0.1)

    resilience = round(d_score + i_score + s_score + l_score + x_score, 1)

    risk_level = ("CRITICAL" if resilience < 40
                  else "WARNING" if resilience < 65
                  else "OK")

    kpis = snap.get("kpis", {})
    kpis["resilience_score"] = resilience
    kpis["impact_score"] = disruption_rpt.get("impact_score", 0)
    kpis["financial_exposure_usd"] = disruption_rpt.get("total_financial_exposure_usd", 0)

    actions = opt_rpt.get("ranked_actions", [])
    top3 = [a["action"] for a in actions[:3]]

    recommendations = top3 + [
        f"Monitor: {', '.join(disruption_rpt.get('domains_affected', []))} domains",
        f"Exposure mitigated by actions: ${opt_rpt.get('total_exposure_mitigated_usd', 0):,.0f}",
    ]

    report = {
        "resilience_score": resilience,
        "risk_level": risk_level,
        "component_scores": {"demand": d_score, "inventory": i_score,
                              "supplier": s_score, "logistics": l_score, "disruption": x_score},
        "kpis": kpis,
        "top_recommendations": top3,
        "compound_disruption": disruption_rpt.get("compound_disruption", False),
    }

    user_prompt = f"""
Network: {NETWORK['name']}
Resilience score: {resilience}/100  |  Risk level: {risk_level}
Compound disruption: {disruption_rpt.get('compound_disruption', False)}
Financial exposure: ${disruption_rpt.get('total_financial_exposure_usd', 0):,.0f}
Fill rate: {kpis.get('fill_rate_pct','?')}%  |  OTD: {kpis.get('on_time_delivery_pct','?')}%
Top actions: {json.dumps(top3, indent=2)}
Agent narratives:
- Demand: {demand_rpt.get('narrative','')[:200]}
- Inventory: {inv_rpt.get('narrative','')[:200]}
- Supplier: {supplier_rpt.get('narrative','')[:200]}
- Logistics: {logistics_rpt.get('narrative','')[:200]}
- Disruption: {disruption_rpt.get('narrative','')[:200]}
- Optimization: {opt_rpt.get('narrative','')[:200]}
Write executive synthesis with verdict.
"""
    narrative = call_llm(SYSTEM_PROMPT, user_prompt, tier="reasoning", temperature=0.1)
    report["narrative"] = narrative

    return {**state, "synthesis_report": report, "resilience_score": resilience,
            "risk_level": risk_level, "kpis": kpis,
            "recommendations": recommendations, "narrative": narrative,
            "agent_messages": [{"agent": "SynthesisAgent", "status": "✅ Complete",
                                 "summary": narrative[:120]}],
            "completed_agents": ["synthesis_agent"], "current_agent": "done"}
