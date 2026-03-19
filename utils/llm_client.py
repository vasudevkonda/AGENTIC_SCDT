"""GROQ inference client — model routing for supply chain agents."""
import os
from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage

MODEL_MAP = {
    "fast":      "llama-3.1-8b-instant",
    "balanced":  "llama-3.1-8b-instant",
    "reasoning": "llama-3.3-70b-versatile",
}


def call_llm(system_prompt: str, user_prompt: str,
             tier: str = "balanced", temperature: float = 0.1) -> str:
    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key or api_key == "your_groq_api_key_here":
        return _demo(system_prompt)
    try:
        llm = ChatGroq(api_key=api_key, model=MODEL_MAP[tier],
                       temperature=temperature, max_tokens=1024)
        r = llm.invoke([SystemMessage(content=system_prompt),
                        HumanMessage(content=user_prompt)])
        return r.content
    except Exception as e:
        return f"[LLM error: {e}]"


def _demo(sp: str) -> str:
    sp = sp.lower()
    if "demand" in sp:
        return "DEMO: Demand forecast shows 18% spike in SKU-A and SKU-D over next 14 days driven by seasonal uplift. Two SKUs face stockout risk within 8 days at current replenishment rate."
    if "inventory" in sp:
        return "DEMO: 3 SKUs below safety stock. SKU-A has 4 days of cover remaining. Total excess inventory valued at $142k in slow-moving items. Reorder urgently triggered for SKU-A and SKU-C."
    if "supplier" in sp:
        return "DEMO: Supplier SUP-03 (Taiwan) shows elevated risk score 78/100 due to port congestion and 12-day lead time increase. Recommend activating backup supplier SUP-07 for 40% volume split."
    if "logistic" in sp:
        return "DEMO: Route APAC-EU delayed 6 days due to Suez Canal congestion. Air freight alternative available at 3.2x cost premium. 4 shipments totalling $890k in transit are affected."
    if "disrupt" in sp:
        return "DEMO: Critical disruption detected: supplier geopolitical risk + logistics delay compound to create $1.2M revenue-at-risk exposure. Cascading impact reaches 3 downstream nodes within 14 days."
    if "optim" in sp:
        return "DEMO: Optimal response: (1) Split SUP-03 orders 60/40 with SUP-07. (2) Air freight 2 critical shipments. (3) Advance reorder for SKU-A by 5 days. Net cost impact: +$43k vs $890k risk avoided."
    if "synth" in sp or "execut" in sp:
        return "DEMO: Supply chain resilience score 54/100 — WARNING state. Primary risk is supplier concentration in APAC + active logistics disruption. Three interventions available that collectively reduce exposure by 78%."
    return "DEMO: Analysis complete."
