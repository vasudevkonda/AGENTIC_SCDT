"""LangGraph 7-agent pipeline for the Agentic Digital Supply Chain Twin."""
from langgraph.graph import StateGraph, END
from utils.state import SCTwinState
from agents.demand_agent import demand_agent
from agents.inventory_agent import inventory_agent
from agents.supplier_agent import supplier_agent
from agents.logistics_agent import logistics_agent
from agents.disruption_agent import disruption_agent
from agents.optimization_agent import optimization_agent
from agents.synthesis_agent import synthesis_agent
from data.sc_simulator import generate_snapshot, generate_history, NETWORK


def build_graph():
    g = StateGraph(SCTwinState)
    g.add_node("demand_agent",       demand_agent)
    g.add_node("inventory_agent",    inventory_agent)
    g.add_node("supplier_agent",     supplier_agent)
    g.add_node("logistics_agent",    logistics_agent)
    g.add_node("disruption_agent",   disruption_agent)
    g.add_node("optimization_agent", optimization_agent)
    g.add_node("synthesis_agent",    synthesis_agent)

    g.set_entry_point("demand_agent")
    g.add_edge("demand_agent",       "inventory_agent")
    g.add_edge("inventory_agent",    "supplier_agent")
    g.add_edge("supplier_agent",     "logistics_agent")
    g.add_edge("logistics_agent",    "disruption_agent")
    g.add_edge("disruption_agent",   "optimization_agent")
    g.add_edge("optimization_agent", "synthesis_agent")
    g.add_edge("synthesis_agent",    END)
    return g.compile()


def make_initial_state(scenario: str = "multi_disruption") -> SCTwinState:
    return SCTwinState(
        network_id=NETWORK["id"], scenario=scenario,
        snapshot=generate_snapshot(scenario),
        history=generate_history(14, scenario),
        demand_report=None, inventory_report=None, supplier_report=None,
        logistics_report=None, disruption_report=None,
        optimization_report=None, synthesis_report=None,
        agent_messages=[], completed_agents=[], current_agent="demand_agent",
        errors=[], resilience_score=None, risk_level=None,
        recommendations=None, narrative=None, action_queue=[], kpis=None,
    )


def run_streaming(scenario: str = "multi_disruption"):
    graph = build_graph()
    state = make_initial_state(scenario)
    for event in graph.stream(state):
        for node, partial in event.items():
            yield node, partial
