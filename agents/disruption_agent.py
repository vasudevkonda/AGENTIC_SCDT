"""Agent 5 — Disruption Detection Agent: cascade analysis, revenue-at-risk, impact scoring."""
import json
from utils.state import SCTwinState
from utils.llm_client import call_llm

SYSTEM_PROMPT = """You are a Disruption Intelligence Agent for a supply chain digital twin.
Synthesise findings from demand, inventory, supplier, and logistics agents to
identify compound disruption patterns, cascade risks, and total financial exposure.
Quantify impact precisely. 4-5 sentences."""


def disruption_agent(state: SCTwinState) -> SCTwinState:
    snap = state["snapshot"]
    demand_rpt   = state.get("demand_report", {}) or {}
    inv_rpt      = state.get("inventory_report", {}) or {}
    supplier_rpt = state.get("supplier_report", {}) or {}
    logistics_rpt= state.get("logistics_report", {}) or {}

    # Aggregate risk signals
    risk_signals = []

    if demand_rpt.get("overall_status") in ("CRITICAL","WARNING"):
        risk_signals.append({
            "domain": "demand",
            "severity": demand_rpt["overall_status"],
            "description": f"{len(demand_rpt.get('stockout_risks',[]))} SKUs at stockout risk",
        })

    if inv_rpt.get("overall_status") in ("CRITICAL","WARNING"):
        risk_signals.append({
            "domain": "inventory",
            "severity": inv_rpt["overall_status"],
            "description": f"${inv_rpt.get('deficit_value_usd',0):,.0f} inventory deficit",
        })

    if supplier_rpt.get("overall_status") in ("CRITICAL","WARNING"):
        crit = supplier_rpt.get("critical_suppliers", [])
        risk_signals.append({
            "domain": "supplier",
            "severity": supplier_rpt["overall_status"],
            "description": f"{len(crit)} critical suppliers; avg risk {supplier_rpt.get('average_risk_score',0)}/100",
        })

    if logistics_rpt.get("overall_status") in ("CRITICAL","WARNING"):
        risk_signals.append({
            "domain": "logistics",
            "severity": logistics_rpt["overall_status"],
            "description": f"${logistics_rpt.get('delayed_order_value_usd',0):,.0f} in delayed orders",
        })

    # Compound disruption detection
    compound = len(risk_signals) >= 3
    cascade_nodes = []
    if compound:
        cascade_nodes = ["Procurement → Manufacturing", "Manufacturing → Distribution",
                         "Distribution → Customer fulfillment"]

    # Financial exposure
    rar = snap.get("revenue_at_risk_usd", 0)
    delayed_val = logistics_rpt.get("delayed_order_value_usd", 0)
    deficit_val = inv_rpt.get("deficit_value_usd", 0)
    total_exposure = round(rar + delayed_val + deficit_val, -3)

    # Impact score 0-100
    n_critical = sum(1 for s in risk_signals if s["severity"] == "CRITICAL")
    n_warning  = sum(1 for s in risk_signals if s["severity"] == "WARNING")
    impact_score = min(100, n_critical * 30 + n_warning * 15 + (20 if compound else 0))

    overall = ("CRITICAL" if impact_score >= 60 else "WARNING" if impact_score >= 25 else "OK")

    report = {
        "risk_signals": risk_signals,
        "compound_disruption": compound,
        "cascade_nodes": cascade_nodes,
        "impact_score": impact_score,
        "total_financial_exposure_usd": total_exposure,
        "revenue_at_risk_usd": rar,
        "domains_affected": [s["domain"] for s in risk_signals],
        "overall_status": overall,
    }

    user_prompt = f"""
Risk signals: {json.dumps(risk_signals, indent=2)}
Compound disruption: {compound}
Impact score: {impact_score}/100
Total financial exposure: ${total_exposure:,.0f}
Cascade nodes: {cascade_nodes}
Assess the compound disruption pattern and financial impact.
"""
    report["narrative"] = call_llm(SYSTEM_PROMPT, user_prompt, tier="balanced")

    return {**state, "disruption_report": report,
            "agent_messages": [{"agent": "DisruptionAgent", "status": "✅ Complete",
                                 "summary": report["narrative"][:120]}],
            "completed_agents": ["disruption_agent"], "current_agent": "optimization_agent"}
