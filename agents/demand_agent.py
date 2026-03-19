"""Agent 1 — Demand Sensing Agent: forecast, trend detection, stockout risk."""
import json
from utils.state import SCTwinState
from utils.llm_client import call_llm
from data.sc_simulator import SKUS

SYSTEM_PROMPT = """You are a Demand Sensing Agent for a supply chain digital twin.
Analyse demand signals and inventory coverage to identify stockout risks and demand anomalies.
Be specific with SKU names, days of cover, and forecast numbers. 3-4 sentences."""


def demand_agent(state: SCTwinState) -> SCTwinState:
    snap = state["snapshot"]
    inv = snap["inventory"]
    demand = snap["demand"]
    history = state.get("history", [])

    # Stockout risk analysis
    stockout_risks = []
    for sku in SKUS:
        sid = sku["id"]
        inv_data = inv.get(sid, {})
        dem_data = demand.get(sid, {})
        doc = inv_data.get("days_of_cover", 99)
        trend = dem_data.get("trend", "stable")
        if doc < sku["lead_time_days"] + 3:
            stockout_risks.append({
                "sku_id": sid,
                "sku_name": sku["name"],
                "days_of_cover": doc,
                "lead_time_days": sku["lead_time_days"],
                "gap_days": round(sku["lead_time_days"] - doc + 3, 1),
                "demand_trend": trend,
                "severity": "CRITICAL" if doc < sku["lead_time_days"] else "WARNING",
            })

    # Demand anomalies (vs 14-day history)
    anomalies = []
    if len(history) >= 7:
        for sku in SKUS:
            sid = sku["id"]
            hist_vals = [h["demand"].get(sid, {}).get("daily_avg_7d", 0) for h in history[-7:]]
            cur = demand.get(sid, {}).get("daily_avg_7d", 0)
            if hist_vals:
                mean = sum(hist_vals) / len(hist_vals)
                if mean > 0 and abs(cur - mean) / mean > 0.2:
                    anomalies.append({
                        "sku_id": sid, "current": cur, "baseline": round(mean, 1),
                        "change_pct": round((cur - mean) / mean * 100, 1),
                        "direction": "spike" if cur > mean else "drop",
                    })

    report = {
        "stockout_risks": stockout_risks,
        "demand_anomalies": anomalies,
        "high_risk_skus": [r["sku_id"] for r in stockout_risks if r["severity"] == "CRITICAL"],
        "total_forecast_14d": {s["id"]: demand.get(s["id"], {}).get("forecast_14d", 0) for s in SKUS},
        "overall_status": "CRITICAL" if any(r["severity"]=="CRITICAL" for r in stockout_risks)
                          else "WARNING" if stockout_risks else "OK",
    }

    user_prompt = f"""
Stockout risks: {json.dumps(stockout_risks, indent=2)}
Demand anomalies: {json.dumps(anomalies, indent=2)}
Overall status: {report['overall_status']}
Summarise demand health and most urgent stockout risks.
"""
    report["narrative"] = call_llm(SYSTEM_PROMPT, user_prompt, tier="fast")

    return {**state, "demand_report": report,
            "agent_messages": [{"agent": "DemandAgent", "status": "✅ Complete",
                                 "summary": report["narrative"][:120]}],
            "completed_agents": ["demand_agent"], "current_agent": "inventory_agent"}
