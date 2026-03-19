# Agentic Digital Supply Chain Twin
## LangGraph · GROQ · Streamlit · 7-Agent Autonomous System

A fully autonomous digital twin for supply chain resilience monitoring with 7 specialized AI agents.

## Architecture

```
Supply Chain Data (inventory · orders · suppliers · routes · demand)
    │
    ▼
LangGraph 7-agent pipeline (shared TypedDict state)
  DemandAgent → InventoryAgent → SupplierAgent → LogisticsAgent
      → DisruptionAgent → OptimizationAgent → SynthesisAgent
    │
    ▼
Streamlit Dashboard (8 tabs):
  Network map · Demand · Inventory · Suppliers · Logistics
  Disruption · Actions · Synthesis
```

## Agents

| Agent | Responsibility | GROQ Model |
|-------|---------------|------------|
| DemandAgent | Forecast, stockout risk, demand anomalies | llama-3.1-8b-instant |
| InventoryAgent | Stock health, reorder signals, excess/obsolete | llama-3.1-8b-instant |
| SupplierAgent | Risk scoring, lead times, concentration analysis | llama-3.1-8b-instant |
| LogisticsAgent | Route delays, capacity, in-transit exposure | llama-3.1-8b-instant |
| DisruptionAgent | Compound disruption detection, cascade analysis | llama-3.1-8b-instant |
| OptimizationAgent | Ranked interventions with cost-benefit | llama-3.3-70b-versatile |
| SynthesisAgent | Resilience score, executive narrative, action queue | llama-3.3-70b-versatile |

## Quickstart

```bash
pip install -r requirements.txt
streamlit run app.py
# Enter GROQ API key (free at console.groq.com)
# Select a disruption scenario and click ▶ RUN AGENTS
# Works in demo mode without an API key
```

## Scenarios

- `multi_disruption` — Compound event: supplier risk + logistics delay (default)
- `geopolitical` — Trade disruption affecting APAC suppliers
- `supplier_risk` — Primary chip supplier failure
- `logistics_delay` — Ocean freight congestion
- `demand_spike` — Unexpected demand surge
- `normal` — Healthy baseline

## Project Structure

```
sc_twin/
├── app.py                    # Streamlit dashboard (8 tabs)
├── requirements.txt
├── agents/
│   ├── demand_agent.py       # Stockout risk + demand anomalies
│   ├── inventory_agent.py    # Reorder signals + excess detection
│   ├── supplier_agent.py     # Risk scoring + concentration
│   ├── logistics_agent.py    # Route delays + rerouting options
│   ├── disruption_agent.py   # Compound disruption + cascade
│   ├── optimization_agent.py # Ranked action plan
│   └── synthesis_agent.py    # Resilience score + narrative
├── graphs/
│   └── workflow.py           # LangGraph DAG (7-node sequential)
├── data/
│   └── sc_simulator.py       # Simulated SC network + scenarios
└── utils/
    ├── state.py              # Shared TypedDict state
    └── llm_client.py         # GROQ model routing
```

## Connecting Real Data

Replace `data/sc_simulator.py` with your ERP/WMS/TMS connectors:

```python
# SAP / Oracle ERP
from erp_connector import fetch_inventory, fetch_open_orders

# TMS connector
from tms_connector import fetch_shipment_status, fetch_route_delays

# Demand planning system
from dp_connector import fetch_forecast, fetch_actuals
```
