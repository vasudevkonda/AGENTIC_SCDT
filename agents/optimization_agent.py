"""Agent 6 — Optimization Agent: ranked interventions with cost-benefit and sequencing."""
import json
from utils.state import SCTwinState
from utils.llm_client import call_llm

SYSTEM_PROMPT = """You are a Supply Chain Optimisation Agent for a digital twin.
Generate a concrete, ranked action plan addressing all identified risks.
For each action: specify what, when, expected impact, and cost implication.
Be operational and precise. 6-8 sentences with numbered actions embedded naturally."""


def optimization_agent(state: SCTwinState) -> SCTwinState:
    demand_rpt    = state.get("demand_report", {}) or {}
    inv_rpt       = state.get("inventory_report", {}) or {}
    supplier_rpt  = state.get("supplier_report", {}) or {}
    logistics_rpt = state.get("logistics_report", {}) or {}
    disruption_rpt= state.get("disruption_report", {}) or {}

    actions = []
    p = 1

    # ── Reorder actions ───────────────────────────────────────────────────────
    for sig in inv_rpt.get("reorder_signals", []):
        urgency = sig.get("urgency","URGENT")
        actions.append({
            "priority": p, "type": "reorder", "urgency": urgency,
            "action": f"Trigger reorder for {sig['name']}: {sig['qty']:,} units",
            "impact": f"Prevents stockout; restores safety cover. Est. value ${sig['estimated_value']:,.0f}",
            "effort": "low", "auto_eligible": urgency != "IMMEDIATE",
        })
        p += 1

    # ── Supplier diversification ──────────────────────────────────────────────
    for crit in supplier_rpt.get("critical_suppliers", []):
        actions.append({
            "priority": p, "type": "supplier", "urgency": "within 24h",
            "action": f"Activate backup supplier for {crit['category']} (split {crit['name']} 60/40)",
            "impact": f"Reduces single-source risk for {crit['category']}; buffers {crit['live_lead_time_days']}d lead time",
            "effort": "medium", "auto_eligible": False,
        })
        p += 1

    # ── Logistics rerouting ───────────────────────────────────────────────────
    for air in logistics_rpt.get("air_freight_options", []):
        actions.append({
            "priority": p, "type": "logistics", "urgency": "within 48h",
            "action": f"Reroute critical SKUs from route {air['route_id']} to air freight",
            "impact": f"Eliminates {air['original_delay_days']}-day delay; cost premium {air['cost_premium_x']}x ocean",
            "effort": "medium", "auto_eligible": False,
        })
        p += 1

    # ── Demand shaping ────────────────────────────────────────────────────────
    for risk in demand_rpt.get("stockout_risks", [])[:2]:
        if risk["severity"] == "CRITICAL":
            actions.append({
                "priority": p, "type": "demand", "urgency": "immediate",
                "action": f"Implement allocation controls for {risk['sku_name']} — limit orders to key accounts",
                "impact": f"Extends {risk['days_of_cover']:.0f} days of cover by 30-40% through demand rationing",
                "effort": "low", "auto_eligible": False,
            })
            p += 1

    # ── Inventory rebalancing ─────────────────────────────────────────────────
    if inv_rpt.get("excess_inventory"):
        excess_val = inv_rpt.get("excess_value_usd", 0)
        actions.append({
            "priority": p, "type": "inventory", "urgency": "this week",
            "action": f"Liquidate or redeploy ${excess_val:,.0f} of excess/slow-moving inventory",
            "impact": "Frees working capital; reduces holding costs; improves turns",
            "effort": "medium", "auto_eligible": False,
        })
        p += 1

    # Fallback
    if not actions:
        actions = [{"priority": 1, "type": "monitoring", "urgency": "routine",
                    "action": "Maintain standard monitoring cadence",
                    "impact": "No immediate action required", "effort": "none", "auto_eligible": True}]

    actions.sort(key=lambda x: x["priority"])
    auto_actions = [a for a in actions if a.get("auto_eligible")]
    human_review = [a for a in actions if not a.get("auto_eligible")]

    exposure = disruption_rpt.get("total_financial_exposure_usd", 0)

    report = {
        "ranked_actions": actions,
        "auto_executable": auto_actions,
        "human_review_required": human_review,
        "action_count": len(actions),
        "total_exposure_mitigated_usd": round(exposure * 0.75, -3),
    }

    user_prompt = f"""
Total financial exposure: ${exposure:,.0f}
Actions ({len(actions)} total):
{json.dumps(actions[:5], indent=2)}
Auto-executable: {len(auto_actions)}
Human review: {len(human_review)}
Write a concrete optimisation narrative with sequenced actions and expected outcomes.
"""
    report["narrative"] = call_llm(SYSTEM_PROMPT, user_prompt, tier="reasoning", temperature=0.15)

    action_queue = [{"type": a["type"].upper(), "action": a["action"],
                     "urgency": a["urgency"], "effort": a["effort"]}
                    for a in human_review]

    return {**state, "optimization_report": report, "action_queue": action_queue,
            "agent_messages": [{"agent": "OptimizationAgent", "status": "✅ Complete",
                                 "summary": report["narrative"][:120]}],
            "completed_agents": ["optimization_agent"], "current_agent": "synthesis_agent"}
