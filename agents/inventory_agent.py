"""Agent 2 — Inventory Agent: stock health, reorder signals, excess/obsolete."""
import json
from utils.state import SCTwinState
from utils.llm_client import call_llm
from data.sc_simulator import SKUS

SYSTEM_PROMPT = """You are an Inventory Optimisation Agent for a supply chain digital twin.
Analyse inventory positions across all SKUs to identify reorder requirements,
excess stock, and working capital risks. Be specific with values and quantities. 3-4 sentences."""


def inventory_agent(state: SCTwinState) -> SCTwinState:
    snap = state["snapshot"]
    inv = snap["inventory"]
    demand_rpt = state.get("demand_report", {})
    high_risk = demand_rpt.get("high_risk_skus", [])

    below_safety = []
    below_reorder = []
    excess = []
    reorder_signals = []
    total_value = snap["kpis"]["inventory_value_usd"]

    for sku in SKUS:
        sid = sku["id"]
        i = inv.get(sid, {})
        oh = i.get("on_hand", 0)

        if oh < sku["safety_stock"]:
            below_safety.append({"sku": sid, "name": sku["name"],
                                  "on_hand": oh, "safety_stock": sku["safety_stock"],
                                  "deficit": sku["safety_stock"] - oh,
                                  "value_at_risk": round((sku["safety_stock"] - oh) * sku["unit_price"], 0)})

        if oh < sku["reorder_point"]:
            urgency = "IMMEDIATE" if sid in high_risk else "URGENT"
            reorder_signals.append({"sku": sid, "name": sku["name"],
                                     "qty": sku["reorder_qty"], "urgency": urgency,
                                     "estimated_value": sku["reorder_qty"] * sku["unit_price"]})

        excess_threshold = sku["reorder_point"] * 3.5
        if oh > excess_threshold:
            excess.append({"sku": sid, "name": sku["name"],
                            "on_hand": oh, "excess_qty": int(oh - excess_threshold),
                            "excess_value": round((oh - excess_threshold) * sku["unit_price"], 0)})

    total_excess_value = sum(e["excess_value"] for e in excess)
    total_deficit_value = sum(b["value_at_risk"] for b in below_safety)

    report = {
        "below_safety_stock": below_safety,
        "below_reorder_point": below_reorder,
        "reorder_signals": reorder_signals,
        "excess_inventory": excess,
        "total_inventory_value_usd": total_value,
        "excess_value_usd": total_excess_value,
        "deficit_value_usd": total_deficit_value,
        "overall_status": ("CRITICAL" if below_safety else "WARNING" if reorder_signals else "OK"),
    }

    user_prompt = f"""
Below safety stock: {json.dumps(below_safety, indent=2)}
Reorder signals: {json.dumps(reorder_signals, indent=2)}
Excess inventory value: ${total_excess_value:,.0f}
Total inventory value: ${total_value:,.0f}
Summarise inventory health and urgent reorder requirements.
"""
    report["narrative"] = call_llm(SYSTEM_PROMPT, user_prompt, tier="fast")

    return {**state, "inventory_report": report,
            "agent_messages": [{"agent": "InventoryAgent", "status": "✅ Complete",
                                 "summary": report["narrative"][:120]}],
            "completed_agents": ["inventory_agent"], "current_agent": "supplier_agent"}
