"""
Agentic Digital Supply Chain Twin — Streamlit Dashboard
7-agent autonomous system: LangGraph + GROQ + Streamlit
"""
import os, sys, time, json
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from datetime import datetime

st.set_page_config(page_title="SC Digital Twin", page_icon="🔗",
                   layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Mono:wght@400;700&family=Inter:wght@400;500;700;800&display=swap');
:root{--bg:#070C14;--surf:#0D1421;--card:#121C2E;--card2:#18243A;
--teal:#0D9488;--tealL:#5EEAD4;--amber:#F59E0B;--amberL:#FCD34D;
--purple:#7C3AED;--purpleL:#A78BFA;--coral:#E8593C;--green:#10B981;
--blue:#2563EB;--blueL:#93C5FD;--muted:#6B7280;--border:#1E2D45;--text:#E2E8F0}
html,body,[class*="css"]{background:var(--bg)!important;color:var(--text)!important;font-family:'Inter',sans-serif!important}
.stApp{background:var(--bg)!important}
section[data-testid="stSidebar"]{background:var(--surf)!important;border-right:1px solid var(--border)!important}
.stButton>button{background:linear-gradient(135deg,var(--teal),#0F6E56)!important;color:#fff!important;border:none!important;border-radius:6px!important;font-family:'Space Mono',monospace!important;font-weight:700!important}
[data-testid="metric-container"]{background:var(--card)!important;border:1px solid var(--border)!important;border-radius:8px!important;padding:.8rem!important}
.card{background:var(--card);border:1px solid var(--border);border-radius:8px;padding:.9rem 1.1rem;margin:.3rem 0;position:relative;overflow:hidden}
.card::before{content:'';position:absolute;left:0;top:0;bottom:0;width:3px;background:var(--teal)}
.card.warn::before{background:var(--amber)}
.card.crit::before{background:var(--coral)}
.card.ok::before{background:var(--green)}
.card.info::before{background:var(--blue)}
.narr{background:rgba(255,255,255,.025);border-left:2px solid var(--purpleL);padding:.75rem 1rem;border-radius:0 6px 6px 0;font-size:.87rem;line-height:1.7;color:#9CA3AF;margin:.6rem 0}
.stTabs [data-baseweb="tab-list"]{background:var(--surf)!important;border-bottom:1px solid var(--border)!important}
.stTabs [data-baseweb="tab"]{font-family:'Space Mono',monospace!important;font-size:.74rem!important;color:var(--muted)!important}
.stTabs [aria-selected="true"]{color:var(--tealL)!important;border-bottom:2px solid var(--tealL)!important}
.stProgress>div>div{background:var(--teal)!important}
.stSelectbox>div>div{background:var(--card)!important;border:1px solid var(--border)!important;border-radius:6px!important}
.stTextInput>div>div>input{background:var(--card)!important;border:1px solid var(--border)!important;color:var(--text)!important;border-radius:6px!important}
.title{font-family:'Inter',sans-serif;font-weight:800;font-size:1.55rem;background:linear-gradient(135deg,#5EEAD4 0%,#7C3AED 55%,#F59E0B 100%);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}
</style>""", unsafe_allow_html=True)

PD = dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(13,20,33,.7)",
          font=dict(family="Space Mono,monospace", color="#9CA3AF", size=11),
          margin=dict(l=8,r=8,t=28,b=8))

AGENTS = [("demand_agent","📦 Demand"),("inventory_agent","🏭 Inventory"),
          ("supplier_agent","🤝 Supplier"),("logistics_agent","🚢 Logistics"),
          ("disruption_agent","⚠️ Disruption"),("optimization_agent","⚙️ Optimize"),
          ("synthesis_agent","🧠 Synthesize")]

SCENARIOS = {"multi_disruption":"⛔ Compound Disruption","geopolitical":"🌐 Geopolitical Risk",
             "supplier_risk":"🔴 Supplier Disruption","logistics_delay":"🚢 Logistics Delay",
             "demand_spike":"📈 Demand Spike","normal":"🟢 Normal Operations"}

def ac(level):
    return {"CRITICAL":"#E8593C","WARNING":"#F59E0B","OK":"#10B981"}.get(level,"#6B7280")

def rc(score):
    if score is None: return "#6B7280"
    return "#10B981" if score>=68 else ("#F59E0B" if score>=42 else "#E8593C")

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('<div class="title">SC Twin</div>', unsafe_allow_html=True)
    st.markdown('<div style="font-family:Space Mono;font-size:.66rem;color:#374151;letter-spacing:.08em">SUPPLY CHAIN DIGITAL TWIN</div>', unsafe_allow_html=True)
    st.markdown("---")
    gkey = st.text_input("GROQ API Key", type="password", placeholder="gsk_...")
    if gkey:
        os.environ["GROQ_API_KEY"] = gkey
        st.markdown('<div style="font-family:Space Mono;font-size:.68rem;color:#10B981;padding:3px 8px;background:rgba(16,185,129,.08);border-radius:4px">✓ Key set</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div style="font-family:Space Mono;font-size:.68rem;color:#F59E0B;padding:3px 8px;background:rgba(245,158,11,.08);border-radius:4px">Demo mode</div>', unsafe_allow_html=True)
    st.markdown("---")
    scenario = st.selectbox("Scenario", list(SCENARIOS.keys()), format_func=lambda x: SCENARIOS[x])
    st.markdown("---")
    completed = st.session_state.get("completed_agents", [])
    st.markdown('<div style="font-family:Space Mono;font-size:.66rem;color:#6B7280;letter-spacing:.1em;margin-bottom:5px">AGENT PIPELINE</div>', unsafe_allow_html=True)
    for aid, albl in AGENTS:
        done = aid in completed
        active = st.session_state.get("current_agent") == aid
        col = "#10B981" if done else ("#5EEAD4" if active else "#374151")
        icon = "✓" if done else ("▶" if active else "○")
        st.markdown(f'<div style="font-family:Space Mono;font-size:.72rem;padding:3px 0;color:{col}">{icon} {albl}</div>', unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
ch, cr = st.columns([4, 1])
with ch:
    st.markdown('<h1 class="title">Agentic Digital Supply Chain Twin</h1>', unsafe_allow_html=True)
    st.markdown('<div style="font-family:Space Mono;font-size:.7rem;color:#374151;margin-top:2px">7-agent autonomous system · LangGraph · GROQ · GlobalTech Distribution Network</div>', unsafe_allow_html=True)
with cr:
    run_btn = st.button("▶ RUN AGENTS", use_container_width=True)
st.markdown("---")

# ── Run pipeline ──────────────────────────────────────────────────────────────
if run_btn:
    st.session_state.update({"completed_agents": [], "current_agent": "demand_agent", "result": None})
    from graphs.workflow import run_streaming
    pb = st.progress(0); stxt = st.empty(); log_box = st.empty()
    log_lines = []; total = len(AGENTS); result_state = None
    try:
        for i, (node, partial) in enumerate(run_streaming(scenario)):
            label = dict(AGENTS).get(node, node)
            pb.progress(min(int((i+1)/total*100), 100))
            stxt.markdown(f'<div style="font-family:Space Mono;font-size:.76rem;color:#5EEAD4">▶ {label}</div>', unsafe_allow_html=True)
            st.session_state["completed_agents"] = partial.get("completed_agents", [])
            st.session_state["current_agent"] = node
            msgs = partial.get("agent_messages", [])
            if msgs:
                last = msgs[-1]
                log_lines.append(f'`{last["agent"]}` {last["status"]}')
                log_box.markdown("\n\n".join(log_lines[-7:]))
            result_state = partial
            time.sleep(0.04)
        pb.progress(100)
        stxt.markdown('<div style="font-family:Space Mono;font-size:.76rem;color:#10B981">✓ All 7 agents complete</div>', unsafe_allow_html=True)
        st.session_state.update({"result": result_state, "completed_agents": [a for a,_ in AGENTS]})
        time.sleep(0.3); st.rerun()
    except Exception as e:
        st.error(f"Pipeline error: {e}"); st.exception(e)

# ── Dashboard ─────────────────────────────────────────────────────────────────
result = st.session_state.get("result")

if not result:
    st.markdown("""
    <div style="text-align:center;padding:4rem 2rem">
      <div style="font-size:3rem;margin-bottom:1rem">🔗</div>
      <div style="font-family:Space Mono;font-size:.9rem;color:#374151">
        Press <span style="color:#5EEAD4">▶ RUN AGENTS</span> to launch the 7-agent supply chain pipeline
      </div>
      <div style="font-family:Space Mono;font-size:.7rem;color:#1F2937;margin-top:.4rem">
        Demand · Inventory · Supplier · Logistics · Disruption · Optimization · Synthesis
      </div>
    </div>""", unsafe_allow_html=True)
else:
    dem = result.get("demand_report") or {}
    inv = result.get("inventory_report") or {}
    sup = result.get("supplier_report") or {}
    log = result.get("logistics_report") or {}
    dis = result.get("disruption_report") or {}
    opt = result.get("optimization_report") or {}
    syn = result.get("synthesis_report") or {}
    snap = result.get("snapshot") or {}
    kpis = result.get("kpis") or snap.get("kpis") or {}
    resilience = result.get("resilience_score") or 0
    risk_level = result.get("risk_level") or "OK"
    recs = result.get("recommendations") or []
    narrative = result.get("narrative") or ""

    # ── KPI bar ───────────────────────────────────────────────────────────────
    k = st.columns(7)
    k[0].metric("🛡 Resilience",   f"{resilience:.0f}/100")
    k[1].metric("🚨 Risk Level",   risk_level)
    k[2].metric("📦 Fill Rate",    f"{kpis.get('fill_rate_pct','?')}%")
    k[3].metric("🚢 OTD",          f"{kpis.get('on_time_delivery_pct','?')}%")
    k[4].metric("💰 Exposure",     f"${dis.get('total_financial_exposure_usd',0)/1e6:.1f}M")
    k[5].metric("⚠️ Anomalies",   dis.get("impact_score", 0))
    k[6].metric("🔄 Inv Turns",    f"{kpis.get('inventory_turns','?')}x")
    st.markdown("---")

    tabs = st.tabs(["🌐 Network","📦 Demand","🏭 Inventory","🤝 Suppliers","🚢 Logistics","⚠️ Disruption","⚙️ Actions","🧠 Synthesis"])

    # ── TAB 0: NETWORK MAP ────────────────────────────────────────────────────
    with tabs[0]:
        from data.sc_simulator import NETWORK, ROUTES
        nodes_df = pd.DataFrame(NETWORK["nodes"])
        routes_df = pd.DataFrame(ROUTES)
        routes_live = snap.get("routes", ROUTES)

        fig_map = go.Figure()
        # Draw routes
        node_coords = {n["id"]: (n["lat"], n["lon"]) for n in NETWORK["nodes"]}
        for rt in routes_live:
            src = node_coords.get(rt.get("from") or rt.get("id",""), None)
            dst = node_coords.get(rt.get("to",""), None)
            if src and dst:
                delay = rt.get("delay_days", 0)
                col = "#E8593C" if delay > 7 else ("#F59E0B" if delay > 2 else "#5EEAD4")
                fig_map.add_trace(go.Scattergeo(
                    lon=[src[1], dst[1]], lat=[src[0], dst[0]], mode="lines",
                    line=dict(width=2 if delay > 0 else 1, color=col),
                    showlegend=False, hoverinfo="skip"))

        colors_map = {"warehouse":"#5EEAD4","factory":"#F59E0B","port":"#A78BFA"}
        for _, row in nodes_df.iterrows():
            fig_map.add_trace(go.Scattergeo(
                lon=[row["lon"]], lat=[row["lat"]], mode="markers+text",
                marker=dict(size=14, color=colors_map.get(row["type"],"#9CA3AF"), symbol="circle"),
                text=row["name"], textposition="top center",
                textfont=dict(size=9, color="#E2E8F0"),
                name=row["type"], showlegend=False,
                hovertemplate=f"<b>{row['name']}</b><br>{row['type']}<extra></extra>"))

        fig_map.update_layout(
            **{k: v for k, v in PD.items() if k not in ("paper_bgcolor", "plot_bgcolor")},
            paper_bgcolor="rgba(0,0,0,0)",
            geo=dict(bgcolor="rgba(13,20,33,.8)", showland=True,
                     landcolor="#1E2D45", showcountries=True,
                     countrycolor="#374151", showocean=True,
                     oceancolor="#0D1421", projection_type="natural earth"),
            height=380, title="Global supply chain network — live route status")
        st.plotly_chart(fig_map, use_container_width=True)

        # Legend
        lc1, lc2, lc3 = st.columns(3)
        lc1.markdown('<div style="font-family:Space Mono;font-size:.72rem;color:#5EEAD4">● Warehouse nodes</div>', unsafe_allow_html=True)
        lc2.markdown('<div style="font-family:Space Mono;font-size:.72rem;color:#F59E0B">● Factory nodes</div>', unsafe_allow_html=True)
        lc3.markdown('<div style="font-family:Space Mono;font-size:.72rem;color:#A78BFA">● Port nodes</div>', unsafe_allow_html=True)

    # ── TAB 1: DEMAND ─────────────────────────────────────────────────────────
    with tabs[1]:
        demand_data = snap.get("demand", {})
        inv_data = snap.get("inventory", {})
        from data.sc_simulator import SKUS

        sku_names = [s["name"] for s in SKUS]
        doc_vals = [inv_data.get(s["id"], {}).get("days_of_cover", 0) for s in SKUS]
        doc_colors = [ac("CRITICAL") if d < s["lead_time_days"] else (ac("WARNING") if d < s["reorder_point"]/25 else ac("OK"))
                      for d, s in zip(doc_vals, SKUS)]

        fig_doc = go.Figure(go.Bar(x=sku_names, y=doc_vals, marker_color=doc_colors,
                                    text=[f"{d:.0f}d" for d in doc_vals], textposition="outside"))
        fig_doc.add_hline(y=14, line_color="#F59E0B", line_dash="dot", annotation_text="14d threshold")
        fig_doc.update_layout(**PD, title="Days of cover by SKU", height=280,
                               xaxis=dict(gridcolor="#1E2D45"), yaxis=dict(gridcolor="#1E2D45",title="Days"))
        st.plotly_chart(fig_doc, use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            st.markdown('<div style="font-family:Space Mono;font-size:.66rem;color:#6B7280;letter-spacing:.1em;margin-bottom:4px">STOCKOUT RISKS</div>', unsafe_allow_html=True)
            for risk in dem.get("stockout_risks", []):
                cls = "crit" if risk["severity"]=="CRITICAL" else "warn"
                st.markdown(f"""<div class="card {cls}">
                  <div style="font-weight:700">{risk['sku_name']}</div>
                  <div style="color:#9CA3AF;font-size:.8rem">Cover: {risk['days_of_cover']:.0f}d · LT: {risk['lead_time_days']}d · Gap: {risk['gap_days']:.0f}d · Trend: {risk['demand_trend']}</div>
                </div>""", unsafe_allow_html=True)
        with c2:
            st.markdown('<div style="font-family:Space Mono;font-size:.66rem;color:#6B7280;letter-spacing:.1em;margin-bottom:4px">DEMAND ANOMALIES</div>', unsafe_allow_html=True)
            for a in dem.get("demand_anomalies", []):
                col = "#E8593C" if a["change_pct"] < -15 else "#F59E0B"
                st.markdown(f"""<div class="card warn">
                  <div style="font-weight:700">{a['sku_id']} — {a['direction'].upper()}</div>
                  <div style="color:{col};font-family:Space Mono;font-size:.8rem">{a['change_pct']:+.1f}% vs baseline · current {a['current']:.1f} vs {a['baseline']:.1f}</div>
                </div>""", unsafe_allow_html=True)
        st.markdown('<div class="narr">' + dem.get("narrative","") + '</div>', unsafe_allow_html=True)

    # ── TAB 2: INVENTORY ──────────────────────────────────────────────────────
    with tabs[2]:
        inv_snap = snap.get("inventory", {})
        sku_ids = [s["id"] for s in SKUS]
        oh_vals = [inv_snap.get(sid, {}).get("on_hand", 0) for sid in sku_ids]
        oo_vals = [inv_snap.get(sid, {}).get("on_order", 0) for sid in sku_ids]
        ss_vals = [s["safety_stock"] for s in SKUS]
        rop_vals = [s["reorder_point"] for s in SKUS]
        oh_colors = [ac(inv_snap.get(s, {}).get("status","OK")) for s in sku_ids]

        fig_inv = go.Figure()
        fig_inv.add_trace(go.Bar(name="On hand", x=sku_ids, y=oh_vals, marker_color=oh_colors))
        fig_inv.add_trace(go.Bar(name="On order", x=sku_ids, y=oo_vals, marker_color="rgba(37,99,235,.5)"))
        fig_inv.add_trace(go.Scatter(name="Safety stock", x=sku_ids, y=ss_vals,
                                      mode="markers+lines", line=dict(color="#F59E0B", dash="dot"), marker=dict(size=7)))
        fig_inv.add_trace(go.Scatter(name="Reorder point", x=sku_ids, y=rop_vals,
                                      mode="markers+lines", line=dict(color="#E8593C", dash="dot"), marker=dict(size=5)))
        fig_inv.update_layout(**PD, barmode="stack", title="Inventory positions vs thresholds", height=300,
                               xaxis=dict(gridcolor="#1E2D45"), yaxis=dict(gridcolor="#1E2D45"))
        st.plotly_chart(fig_inv, use_container_width=True)

        m1, m2, m3 = st.columns(3)
        m1.metric("Total value", f"${kpis.get('inventory_value_usd',0)/1e6:.1f}M")
        m2.metric("Excess value", f"${inv.get('excess_value_usd',0)/1e3:.0f}k")
        m3.metric("Deficit value", f"${inv.get('deficit_value_usd',0)/1e3:.0f}k")

        st.markdown('<div style="font-family:Space Mono;font-size:.66rem;color:#6B7280;letter-spacing:.1em;margin:.7rem 0 .3rem">REORDER SIGNALS</div>', unsafe_allow_html=True)
        for sig in inv.get("reorder_signals", []):
            cls = "crit" if sig["urgency"] == "IMMEDIATE" else "warn"
            st.markdown(f"""<div class="card {cls}">
              <span style="font-weight:700">{sig['name']}</span> · <span style="color:#F59E0B">{sig['urgency']}</span>
              <div style="color:#9CA3AF;font-size:.8rem">Qty: {sig['qty']:,} · Est. value: ${sig['estimated_value']:,.0f}</div>
            </div>""", unsafe_allow_html=True)
        st.markdown('<div class="narr">' + inv.get("narrative","") + '</div>', unsafe_allow_html=True)

    # ── TAB 3: SUPPLIERS ──────────────────────────────────────────────────────
    with tabs[3]:
        sup_live = snap.get("suppliers", [])
        sup_df = pd.DataFrame(sup_live)

        if not sup_df.empty:
            fig_risk = go.Figure()
            sup_colors = [ac("CRITICAL" if s["live_risk_score"]>70 else "WARNING" if s["live_risk_score"]>45 else "OK") for s in sup_live]
            fig_risk.add_trace(go.Bar(
                x=[s["name"] for s in sup_live], y=[s["live_risk_score"] for s in sup_live],
                marker_color=sup_colors, text=[f"{s['live_risk_score']}" for s in sup_live], textposition="outside"))
            fig_risk.add_hline(y=70, line_color="#E8593C", line_dash="dot", annotation_text="Critical")
            fig_risk.add_hline(y=45, line_color="#F59E0B", line_dash="dot", annotation_text="Warning")
            fig_risk.update_layout(**PD, title="Supplier risk scores", height=280,
                                    xaxis=dict(gridcolor="#1E2D45",tickangle=-25),
                                    yaxis=dict(gridcolor="#1E2D45",range=[0,110]))
            st.plotly_chart(fig_risk, use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            st.markdown('<div style="font-family:Space Mono;font-size:.66rem;color:#6B7280;letter-spacing:.1em;margin-bottom:4px">CRITICAL SUPPLIERS</div>', unsafe_allow_html=True)
            for s in sup.get("critical_suppliers", []):
                st.markdown(f"""<div class="card crit">
                  <div style="font-weight:700">{s['name']}</div>
                  <div style="color:#9CA3AF;font-size:.8rem">Risk: {s['live_risk_score']}/100 · LT: {s['live_lead_time_days']}d · OTD: {s['on_time_delivery_pct']}%</div>
                </div>""", unsafe_allow_html=True)
        with c2:
            st.markdown('<div style="font-family:Space Mono;font-size:.66rem;color:#6B7280;letter-spacing:.1em;margin-bottom:4px">LEAD TIME INCREASES</div>', unsafe_allow_html=True)
            for lt in sup.get("lead_time_increases", []):
                st.markdown(f"""<div class="card warn">
                  <div style="font-weight:700">{lt['name']}</div>
                  <div style="color:#F59E0B;font-family:Space Mono;font-size:.8rem">{lt['original_lt']}d → {lt['live_lt']}d (+{lt['increase_days']}d)</div>
                </div>""", unsafe_allow_html=True)
        st.markdown('<div class="narr">' + sup.get("narrative","") + '</div>', unsafe_allow_html=True)

    # ── TAB 4: LOGISTICS ──────────────────────────────────────────────────────
    with tabs[4]:
        routes_live_data = snap.get("routes", [])

        route_names = [r["id"] for r in routes_live_data]
        delays = [r.get("delay_days", 0) for r in routes_live_data]
        r_colors = [ac("CRITICAL" if d>7 else "WARNING" if d>2 else "OK") for d in delays]

        fig_rt = go.Figure(go.Bar(x=route_names, y=delays, marker_color=r_colors,
                                   text=[f"{d}d" if d>0 else "OK" for d in delays], textposition="outside"))
        fig_rt.add_hline(y=7, line_color="#E8593C", line_dash="dot")
        fig_rt.add_hline(y=3, line_color="#F59E0B", line_dash="dot")
        fig_rt.update_layout(**PD, title="Route delays (days)", height=250,
                              xaxis=dict(gridcolor="#1E2D45"), yaxis=dict(gridcolor="#1E2D45",title="Delay days"))
        st.plotly_chart(fig_rt, use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            st.metric("Delayed order value", f"${log.get('delayed_order_value_usd',0)/1e3:.0f}k")
            st.metric("Max delay", f"{log.get('max_delay_days',0)} days")
        with c2:
            st.metric("Affected orders", len(log.get("affected_orders",[])))
            st.metric("Air freight options", len(log.get("air_freight_options",[])))

        st.markdown('<div style="font-family:Space Mono;font-size:.66rem;color:#6B7280;letter-spacing:.1em;margin:.7rem 0 .3rem">AIR FREIGHT ALTERNATIVES</div>', unsafe_allow_html=True)
        for af in log.get("air_freight_options", []):
            st.markdown(f"""<div class="card info">
              <div style="font-weight:700">Route {af['route_id']} → Air freight</div>
              <div style="color:#9CA3AF;font-size:.8rem">Eliminates {af['original_delay_days']}d delay · Transit: 4d · Cost premium: {af['cost_premium_x']}x ocean</div>
            </div>""", unsafe_allow_html=True)
        st.markdown('<div class="narr">' + log.get("narrative","") + '</div>', unsafe_allow_html=True)

    # ── TAB 5: DISRUPTION ─────────────────────────────────────────────────────
    with tabs[5]:
        signals = dis.get("risk_signals", [])
        impact = dis.get("impact_score", 0)
        compound = dis.get("compound_disruption", False)
        exposure = dis.get("total_financial_exposure_usd", 0)

        # Risk signal radar
        if signals:
            domains = [s["domain"].capitalize() for s in signals]
            sev_vals = [100 if s["severity"]=="CRITICAL" else 60 for s in signals]
            fig_radar = go.Figure()
            fig_radar.add_trace(go.Scatterpolar(
                r=sev_vals + [sev_vals[0]], theta=domains + [domains[0]],
                fill="toself", fillcolor="rgba(232,89,60,.15)",
                line=dict(color="#E8593C", width=2), name="Risk intensity"))
            fig_radar.update_layout(**PD, polar=dict(bgcolor="rgba(13,20,33,.7)",
                radialaxis=dict(range=[0,110], gridcolor="#1E2D45"),
                angularaxis=dict(gridcolor="#1E2D45")),
                title="Risk signal radar", height=280)
            st.plotly_chart(fig_radar, use_container_width=True)

        mc1, mc2, mc3 = st.columns(3)
        mc1.metric("Impact score", f"{impact}/100")
        mc2.metric("Financial exposure", f"${exposure/1e6:.2f}M")
        mc3.metric("Compound disruption", "YES ⚠️" if compound else "No")

        if compound:
            st.markdown('<div class="card crit"><div style="font-weight:700;color:#E8593C">Compound disruption detected</div><div style="color:#9CA3AF;font-size:.82rem;margin-top:3px">Multiple domains impacted simultaneously — cascade risk across: ' + " → ".join(dis.get("cascade_nodes",[])) + '</div></div>', unsafe_allow_html=True)

        st.markdown('<div class="narr">' + dis.get("narrative","") + '</div>', unsafe_allow_html=True)

    # ── TAB 6: ACTIONS ────────────────────────────────────────────────────────
    with tabs[6]:
        actions = opt.get("ranked_actions", [])
        auto_exe = opt.get("auto_executable", [])
        human_rev = opt.get("human_review_required", [])

        am1, am2, am3 = st.columns(3)
        am1.metric("Total actions", len(actions))
        am2.metric("Auto-executable", len(auto_exe))
        am3.metric("Human review", len(human_rev))

        type_colors = {"reorder":"ok","supplier":"warn","logistics":"info","demand":"warn","inventory":"ok","monitoring":"ok"}
        for a in actions:
            cls = type_colors.get(a.get("type",""), "info")
            urg = a.get("urgency","").upper()
            urg_col = "#E8593C" if "IMMED" in urg else ("#F59E0B" if "H" in urg or "URGENT" in urg else "#10B981")
            auto_badge = '<span style="background:rgba(16,185,129,.15);color:#10B981;font-size:.68rem;padding:1px 6px;border-radius:4px;margin-left:6px">AUTO</span>' if a.get("auto_eligible") else '<span style="background:rgba(245,158,11,.15);color:#F59E0B;font-size:.68rem;padding:1px 6px;border-radius:4px;margin-left:6px">HUMAN</span>'
            st.markdown(f"""<div class="card {cls}">
              <div style="display:flex;justify-content:space-between;align-items:center">
                <span style="font-weight:700;color:#E2E8F0">#{a['priority']} · {a.get('type','').upper()}{auto_badge}</span>
                <span style="font-family:Space Mono;font-size:.7rem;color:{urg_col}">{urg}</span>
              </div>
              <div style="color:#E5E7EB;font-size:.85rem;margin:.3rem 0">{a['action']}</div>
              <div style="color:#9CA3AF;font-size:.78rem">{a.get('impact','')}</div>
            </div>""", unsafe_allow_html=True)
        st.markdown('<div class="narr">' + opt.get("narrative","") + '</div>', unsafe_allow_html=True)

    # ── TAB 7: SYNTHESIS ──────────────────────────────────────────────────────
    with tabs[7]:
        comp_scores = syn.get("component_scores", {})

        c1, c2 = st.columns([1, 2])
        with c1:
            rcolor = rc(resilience)
            st.markdown(f"""
            <div style="text-align:center;padding:1.2rem 0">
              <div style="font-family:Space Mono;font-size:.66rem;color:#6B7280;letter-spacing:.1em;margin-bottom:.5rem">RESILIENCE SCORE</div>
              <div style="width:110px;height:110px;border-radius:50%;border:3px solid {rcolor};display:flex;align-items:center;justify-content:center;margin:0 auto;font-size:2rem;font-weight:700;color:{rcolor}">{resilience:.0f}</div>
              <div style="font-family:Space Mono;font-size:1rem;font-weight:700;color:{ac(risk_level)};margin-top:.7rem">{risk_level}</div>
            </div>""", unsafe_allow_html=True)

            # Component breakdown
            if comp_scores:
                labels = list(comp_scores.keys())
                vals = list(comp_scores.values())
                fig_comp = go.Figure(go.Bar(x=labels, y=vals,
                    marker_color=[rc(v / {"demand":20,"inventory":25,"supplier":25,"logistics":20,"disruption":10}.get(l,25)*100) for l, v in zip(labels, vals)],
                    text=[f"{v:.0f}" for v in vals], textposition="outside"))
                fig_comp.update_layout(**PD, title="Score components", height=200,
                                        xaxis=dict(gridcolor="#1E2D45"), yaxis=dict(gridcolor="#1E2D45",range=[0,30]))
                st.plotly_chart(fig_comp, use_container_width=True)

        with c2:
            st.markdown('<div style="font-family:Space Mono;font-size:.66rem;color:#6B7280;letter-spacing:.1em;margin-bottom:.4rem">RECOMMENDATIONS</div>', unsafe_allow_html=True)
            for r in recs[:5]:
                st.markdown(f'<div class="card ok" style="margin:.2rem 0;font-size:.85rem">{r}</div>', unsafe_allow_html=True)

            if narrative:
                st.markdown('<div class="narr" style="font-size:.88rem;line-height:1.8">' + narrative + '</div>', unsafe_allow_html=True)

        # Agent log
        st.markdown('<div style="font-family:Space Mono;font-size:.66rem;color:#6B7280;letter-spacing:.1em;margin:.8rem 0 .4rem">AGENT EXECUTION LOG</div>', unsafe_allow_html=True)
        for m in result.get("agent_messages", []):
            st.markdown(f"""<div class="card ok" style="margin:.2rem 0">
              <span style="font-weight:700">{m.get('agent','')}</span>
              <span style="color:#10B981;margin-left:8px">{m.get('status','')}</span>
              <div style="color:#6B7280;font-size:.74rem;margin-top:2px">{m.get('summary','')[:140]}</div>
            </div>""", unsafe_allow_html=True)

        # Action queue
        aq = result.get("action_queue", [])
        if aq:
            st.markdown('<div style="font-family:Space Mono;font-size:.66rem;color:#6B7280;letter-spacing:.1em;margin:.8rem 0 .4rem">HUMAN REVIEW QUEUE</div>', unsafe_allow_html=True)
            for item in aq:
                st.markdown(f"""<div class="card warn">
                  <span style="color:#FCD34D;font-weight:700">{item.get('type','')}</span> · <span style="color:#F59E0B;font-size:.78rem">{item.get('urgency','')}</span>
                  <div style="color:#E5E7EB;font-size:.83rem;margin-top:3px">{item.get('action','')}</div>
                </div>""", unsafe_allow_html=True)

        st.markdown("---")
        export = {"generated_at": datetime.now().isoformat(), "resilience_score": resilience,
                  "risk_level": risk_level, "kpis": kpis, "recommendations": recs,
                  "demand": dem, "inventory": inv, "supplier": sup, "logistics": log,
                  "disruption": dis, "optimization": opt, "synthesis": syn, "narrative": narrative}
        st.download_button("⬇ Download Full Report (JSON)",
                            data=json.dumps(export, indent=2, default=str),
                            file_name=f"sc_twin_{datetime.now().strftime('%Y%m%d_%H%M')}.json",
                            mime="application/json")
