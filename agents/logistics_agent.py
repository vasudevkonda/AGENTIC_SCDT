"""Agent 4 — Logistics Agent: route delays, capacity, in-transit order risk."""
import json
from utils.state import SCTwinState
from utils.llm_client import call_llm

SYSTEM_PROMPT = """You are a Logistics Intelligence Agent for a supply chain digital twin.
Analyse active shipping routes, delays, and in-transit orders to quantify
exposure and recommend rerouting actions. Be specific with route IDs, delay days,
and financial exposure. 3-4 sentences."""


def logistics_agent(state: SCTwinState) -> SCTwinState:
    snap = state["snapshot"]
    routes = snap["routes"]
    orders = snap["open_orders"]

    delayed_routes = [r for r in routes if r["delay_days"] > 0]
    congested_routes = [r for r in routes if r["live_capacity_pct"] < 50]

    # Affected orders
    delayed_order_ids = [r["id"] for r in delayed_routes]
    affected_orders = []
    for o in orders:
        if o["status"] == "DELAYED":
            affected_orders.append({
                "order_id": o["order_id"], "sku_id": o["sku_id"],
                "value_usd": o["value_usd"], "delay_days": o["delay_days"],
                "new_eta_days": o["eta_days"] + o["delay_days"],
            })

    total_delayed_value = sum(o["value_usd"] for o in affected_orders)
    max_delay = max((r["delay_days"] for r in delayed_routes), default=0)

    # Air freight alternatives (for ocean-delayed routes)
    air_alternatives = []
    for r in delayed_routes:
        if r["mode"] == "ocean" and r["delay_days"] > 3:
            air_alternatives.append({
                "route_id": r["id"],
                "original_delay_days": r["delay_days"],
                "air_transit_days": 4,
                "cost_premium_x": round(420 / max(r["cost_per_cbm"], 1), 1),
                "recommendation": "Consider air freight for critical/high-value SKUs",
            })

    report = {
        "delayed_routes": delayed_routes,
        "congested_routes": congested_routes,
        "affected_orders": affected_orders,
        "delayed_order_value_usd": total_delayed_value,
        "max_delay_days": max_delay,
        "air_freight_options": air_alternatives,
        "total_open_orders": len(orders),
        "overall_status": ("CRITICAL" if max_delay > 7 else "WARNING" if max_delay > 2 else "OK"),
    }

    user_prompt = f"""
Delayed routes: {json.dumps([{"id":r["id"],"delay":r["delay_days"],"mode":r["mode"]} for r in delayed_routes], indent=2)}
Affected order value: ${total_delayed_value:,.0f} across {len(affected_orders)} orders
Max delay: {max_delay} days
Air freight options: {json.dumps(air_alternatives, indent=2)}
Summarise logistics disruption and rerouting options.
"""
    report["narrative"] = call_llm(SYSTEM_PROMPT, user_prompt, tier="balanced")

    return {**state, "logistics_report": report,
            "agent_messages": [{"agent": "LogisticsAgent", "status": "✅ Complete",
                                 "summary": report["narrative"][:120]}],
            "completed_agents": ["logistics_agent"], "current_agent": "disruption_agent"}
