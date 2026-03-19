"""
Shared TypedDict state for the Agentic Digital Supply Chain Twin.
All 7 agents read from and write to this single state object.
"""
from typing import TypedDict, List, Dict, Any, Optional, Annotated
import operator


class SCTwinState(TypedDict):
    # ── Inputs ────────────────────────────────────────────────────────────────
    network_id: str
    scenario: str                          # disruption scenario label
    snapshot: Dict[str, Any]               # current supply chain snapshot
    history: List[Dict[str, Any]]          # last N daily snapshots

    # ── Agent outputs ─────────────────────────────────────────────────────────
    demand_report:      Optional[Dict[str, Any]]
    inventory_report:   Optional[Dict[str, Any]]
    supplier_report:    Optional[Dict[str, Any]]
    logistics_report:   Optional[Dict[str, Any]]
    disruption_report:  Optional[Dict[str, Any]]
    optimization_report: Optional[Dict[str, Any]]
    synthesis_report:   Optional[Dict[str, Any]]

    # ── Pipeline metadata ─────────────────────────────────────────────────────
    agent_messages:    Annotated[List[Dict[str, str]], operator.add]
    completed_agents:  Annotated[List[str], operator.add]
    current_agent:     str
    errors:            Annotated[List[str], operator.add]

    # ── Final outputs ─────────────────────────────────────────────────────────
    resilience_score:  Optional[float]     # 0–100
    risk_level:        Optional[str]       # OK | WARNING | CRITICAL
    recommendations:   Optional[List[str]]
    narrative:         Optional[str]
    action_queue:      Annotated[List[Dict[str, str]], operator.add]
    kpis:              Optional[Dict[str, Any]]
