"""
Simulated supply chain network for a mid-size consumer electronics distributor.
Replace with real ERP/WMS/TMS data connectors in production.
"""
import random
import math
from datetime import datetime, timedelta
from typing import Dict, Any, List

random.seed(42)

# ── Network definition ────────────────────────────────────────────────────────
NETWORK = {
    "id": "SCN-GLOBAL-001",
    "name": "GlobalTech Distribution Network",
    "nodes": [
        {"id": "WH-EU-01",  "name": "Frankfurt DC",      "type": "warehouse",  "region": "EU",   "lat": 50.1,  "lon": 8.7},
        {"id": "WH-US-01",  "name": "Chicago DC",        "type": "warehouse",  "region": "NA",   "lat": 41.8,  "lon": -87.6},
        {"id": "WH-APAC-01","name": "Singapore Hub",     "type": "warehouse",  "region": "APAC", "lat": 1.3,   "lon": 103.8},
        {"id": "MFG-CN-01", "name": "Shenzhen Factory",  "type": "factory",    "region": "APAC", "lat": 22.5,  "lon": 114.1},
        {"id": "MFG-VN-01", "name": "Hanoi Factory",     "type": "factory",    "region": "APAC", "lat": 21.0,  "lon": 105.8},
        {"id": "PORT-SH",   "name": "Shanghai Port",     "type": "port",       "region": "APAC", "lat": 31.2,  "lon": 121.5},
        {"id": "PORT-RTD",  "name": "Rotterdam Port",    "type": "port",       "region": "EU",   "lat": 51.9,  "lon": 4.5},
    ],
}

SUPPLIERS = [
    {"id": "SUP-01", "name": "AsiaTech Components",   "region": "CN", "category": "PCB",      "lead_time_days": 18, "reliability_score": 88, "risk_score": 25},
    {"id": "SUP-02", "name": "EuroParts GmbH",        "region": "DE", "category": "Packaging","lead_time_days": 7,  "reliability_score": 94, "risk_score": 15},
    {"id": "SUP-03", "name": "TaiwanChip Ltd",        "region": "TW", "category": "Chips",    "lead_time_days": 22, "reliability_score": 82, "risk_score": 72},
    {"id": "SUP-04", "name": "VietnamAssembly Co",    "region": "VN", "category": "Assembly", "lead_time_days": 14, "reliability_score": 87, "risk_score": 30},
    {"id": "SUP-05", "name": "MexicoPlastics SA",     "region": "MX", "category": "Plastics", "lead_time_days": 10, "reliability_score": 91, "risk_score": 20},
    {"id": "SUP-06", "name": "IndiaLogic Systems",    "region": "IN", "category": "Software", "lead_time_days": 5,  "reliability_score": 89, "risk_score": 18},
    {"id": "SUP-07", "name": "KoreaBackup Chips",     "region": "KR", "category": "Chips",    "lead_time_days": 20, "reliability_score": 85, "risk_score": 22},
]

SKUS = [
    {"id": "SKU-A", "name": "Laptop Pro 15",     "category": "Computing",  "unit_price": 1200, "safety_stock": 200,  "reorder_point": 350,  "reorder_qty": 500,  "lead_time_days": 21},
    {"id": "SKU-B", "name": "Tablet Air 10",     "category": "Computing",  "unit_price": 650,  "safety_stock": 300,  "reorder_point": 450,  "reorder_qty": 800,  "lead_time_days": 18},
    {"id": "SKU-C", "name": "Wireless Earbuds",  "category": "Audio",      "unit_price": 180,  "safety_stock": 800,  "reorder_point": 1200, "reorder_qty": 2000, "lead_time_days": 14},
    {"id": "SKU-D", "name": "Smart Monitor 27",  "category": "Displays",   "unit_price": 420,  "safety_stock": 150,  "reorder_point": 250,  "reorder_qty": 400,  "lead_time_days": 25},
    {"id": "SKU-E", "name": "USB-C Hub 7-port",  "category": "Accessories","unit_price": 55,   "safety_stock": 2000, "reorder_point": 3000, "reorder_qty": 5000, "lead_time_days": 10},
    {"id": "SKU-F", "name": "Gaming Headset Pro","category": "Audio",      "unit_price": 240,  "safety_stock": 400,  "reorder_point": 600,  "reorder_qty": 1000, "lead_time_days": 16},
]

ROUTES = [
    {"id": "RT-01", "from": "PORT-SH",  "to": "PORT-RTD", "mode": "ocean", "transit_days": 28, "cost_per_cbm": 85,  "capacity_pct": 72, "reliability": 88},
    {"id": "RT-02", "from": "PORT-SH",  "to": "WH-US-01", "mode": "ocean", "transit_days": 18, "cost_per_cbm": 95,  "capacity_pct": 68, "reliability": 85},
    {"id": "RT-03", "from": "MFG-CN-01","to": "WH-EU-01", "mode": "air",   "transit_days": 4,  "cost_per_cbm": 420, "capacity_pct": 45, "reliability": 96},
    {"id": "RT-04", "from": "MFG-VN-01","to": "WH-APAC-01","mode": "truck","transit_days": 3,  "cost_per_cbm": 65,  "capacity_pct": 80, "reliability": 92},
    {"id": "RT-05", "from": "WH-APAC-01","to":"WH-EU-01", "mode": "ocean", "transit_days": 22, "cost_per_cbm": 75,  "capacity_pct": 60, "reliability": 87},
    {"id": "RT-06", "from": "WH-EU-01", "to": "WH-US-01", "mode": "air",   "transit_days": 2,  "cost_per_cbm": 380, "capacity_pct": 35, "reliability": 97},
]

DISRUPTION_SCENARIOS = {
    "normal":               {"label": "Normal operations",           "severity": 0.0},
    "supplier_risk":        {"label": "APAC supplier disruption",    "severity": 0.55},
    "logistics_delay":      {"label": "Ocean freight congestion",    "severity": 0.45},
    "demand_spike":         {"label": "Unexpected demand surge",     "severity": 0.40},
    "geopolitical":         {"label": "Geopolitical trade disruption","severity": 0.75},
    "multi_disruption":     {"label": "Compound disruption event",   "severity": 0.85},
}


def _rng(base, pct=0.08):
    return round(base * (1 + random.uniform(-pct, pct)), 2)


def generate_snapshot(scenario: str = "normal") -> Dict[str, Any]:
    sev = DISRUPTION_SCENARIOS.get(scenario, {}).get("severity", 0)
    today = datetime.now()

    # ── Inventory levels ──────────────────────────────────────────────────────
    inventory = {}
    for sku in SKUS:
        base = sku["reorder_point"] * random.uniform(0.6, 2.2)
        if scenario in ("demand_spike", "multi_disruption"):
            base *= (1 - sev * 0.5)
        inventory[sku["id"]] = {
            "on_hand": max(0, int(base)),
            "on_order": random.randint(0, sku["reorder_qty"]),
            "in_transit": random.randint(0, int(sku["reorder_qty"] * 0.5)),
            "days_of_cover": round(base / max(1, sku["reorder_point"] / 21), 1),
            "status": ("CRITICAL" if base < sku["safety_stock"]
                       else "WARNING" if base < sku["reorder_point"]
                       else "OK"),
        }

    # ── Demand signals ────────────────────────────────────────────────────────
    demand = {}
    for sku in SKUS:
        base_demand = sku["reorder_point"] / 14
        spike = 1.0 + (sev * 0.8 if scenario == "demand_spike" else 0)
        demand[sku["id"]] = {
            "daily_avg_7d": round(base_demand * _rng(spike, 0.1), 1),
            "daily_avg_30d": round(base_demand * _rng(1.0, 0.08), 1),
            "forecast_14d": round(base_demand * spike * 14, 0),
            "trend": "rising" if spike > 1.1 else ("stable" if spike > 0.95 else "falling"),
            "forecast_accuracy_pct": round(random.uniform(78, 94), 1),
        }

    # ── Supplier health ───────────────────────────────────────────────────────
    suppliers_live = []
    for sup in SUPPLIERS:
        risk = sup["risk_score"]
        lead = sup["lead_time_days"]
        if scenario in ("supplier_risk", "geopolitical", "multi_disruption"):
            if sup["region"] in ("TW", "CN"):
                risk = min(100, risk + int(sev * 55))
                lead = int(lead * (1 + sev * 0.6))
        suppliers_live.append({
            **sup,
            "live_risk_score": risk,
            "live_lead_time_days": lead,
            "status": ("CRITICAL" if risk > 70 else "WARNING" if risk > 45 else "OK"),
            "on_time_delivery_pct": round(sup["reliability_score"] * (1 - sev * 0.2), 1),
        })

    # ── Route status ──────────────────────────────────────────────────────────
    routes_live = []
    for rt in ROUTES:
        delay = 0
        cap = rt["capacity_pct"]
        if scenario in ("logistics_delay", "multi_disruption") and rt["mode"] == "ocean":
            delay = int(sev * 12)
            cap = max(20, cap - int(sev * 30))
        routes_live.append({
            **rt,
            "delay_days": delay,
            "actual_transit_days": rt["transit_days"] + delay,
            "live_capacity_pct": cap,
            "status": ("CRITICAL" if delay > 7 else "WARNING" if delay > 3 else "OK"),
        })

    # ── Open orders ───────────────────────────────────────────────────────────
    orders = []
    for i in range(random.randint(8, 15)):
        sku = random.choice(SKUS)
        sup = random.choice(SUPPLIERS)
        eta_days = random.randint(2, 35)
        delay = random.randint(0, 8) if sev > 0.4 else 0
        orders.append({
            "order_id": f"PO-{1000+i}",
            "sku_id": sku["id"],
            "supplier_id": sup["id"],
            "qty": random.randint(100, 1000),
            "value_usd": round(random.randint(10000, 300000), -3),
            "eta_days": eta_days,
            "delay_days": delay,
            "status": ("DELAYED" if delay > 0 else "ON_TIME"),
        })

    # ── KPIs ──────────────────────────────────────────────────────────────────
    total_inv_value = sum(
        inventory[s["id"]]["on_hand"] * s["unit_price"] for s in SKUS
    )
    fill_rate = round(100 - sev * 18 + random.uniform(-3, 3), 1)
    otd = round(92 - sev * 20 + random.uniform(-2, 2), 1)
    dso = round(24 + sev * 8 + random.uniform(-2, 2), 1)
    inv_turns = round(8 - sev * 2 + random.uniform(-0.5, 0.5), 1)

    return {
        "timestamp": today.isoformat(),
        "scenario": scenario,
        "inventory": inventory,
        "demand": demand,
        "suppliers": suppliers_live,
        "routes": routes_live,
        "open_orders": orders,
        "kpis": {
            "fill_rate_pct": fill_rate,
            "on_time_delivery_pct": otd,
            "inventory_value_usd": total_inv_value,
            "days_sales_outstanding": dso,
            "inventory_turns": inv_turns,
            "service_level_pct": round(fill_rate * 0.98, 1),
        },
        "revenue_at_risk_usd": round(sev * random.uniform(800000, 2000000), -3),
    }


def generate_history(n: int = 14, scenario: str = "normal") -> List[Dict]:
    out = []
    for i in range(n):
        s = "normal" if i < n - 3 else scenario
        snap = generate_snapshot(s)
        snap["timestamp"] = (datetime.now() - timedelta(days=n-i)).isoformat()
        out.append(snap)
    return out
