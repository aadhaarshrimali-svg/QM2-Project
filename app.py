"""Streamlit CVRP decision-support application."""

from __future__ import annotations

import hashlib

import plotly.graph_objects as go
import streamlit as st

from parser import VRPParseError, parse_vrp
from solver import InfeasibleInstanceError, solve_cvrp
from validator import ValidationReport, validate_solution


_STYLE = """
<style>
:root {
  --paper: #f4f3ed;
  --surface: #fffefa;
  --ink: #1c302b;
  --muted: #687770;
  --line: #d9e1da;
  --green: #255b49;
  --green-deep: #194535;
  --sage: #e6f0e9;
  --clay: #d47c57;
  --saffron: #e4b65b;
  --blue: #526f91;
  --radius: 18px;
}

[data-testid="stAppViewContainer"] {
  background-color: var(--paper);
  background-image: radial-gradient(circle, rgba(37, 91, 73, .075) .7px, transparent .8px);
  background-size: 28px 28px;
  color: var(--ink);
}
[data-testid="stHeader"] { background: transparent; }
.main .block-container { max-width: 1320px; padding: 1.2rem 2.5rem 4rem; }

.masthead {
  display: flex; align-items: center; justify-content: space-between; gap: 1rem;
  padding: .3rem 0 1.1rem; border-bottom: 1px solid var(--line); margin-bottom: 2.7rem;
}
.brand-lockup { display: flex; align-items: center; gap: .75rem; }
.brand-mark {
  display: grid; place-items: center; width: 40px; height: 40px; border-radius: 12px;
  background: var(--green); color: white; font: 600 1.15rem Georgia, serif;
  box-shadow: 0 5px 12px rgba(37, 91, 73, .16);
}
.brand-copy { display: grid; gap: .1rem; }
.brand-overline, .masthead-meta, .eyebrow, .section-index, .brief-label, .panel-label {
  color: var(--muted); font: 650 .68rem/1.3 system-ui, sans-serif; letter-spacing: .12em; text-transform: uppercase;
}
.brand-name { color: var(--ink); font: 650 .95rem/1.2 system-ui, sans-serif; letter-spacing: .045em; }
.masthead-meta { display: flex; align-items: center; gap: .65rem; letter-spacing: .09em; }
.live-dot { display: inline-block; width: 7px; height: 7px; border-radius: 50%; background: #5a846b; }
.meta-divider { height: 14px; border-left: 1px solid #c7d0c8; }

.hero {
  display: grid; grid-template-columns: minmax(0, 1.4fr) minmax(250px, .6fr);
  gap: 3rem; align-items: end; padding: .3rem 0 2.6rem; border-bottom: 1px solid var(--line);
  margin-bottom: 2.6rem;
}
.hero h1 {
  color: var(--ink); font: 400 clamp(2.8rem, 6vw, 5.2rem)/.99 Georgia, "Iowan Old Style", serif;
  letter-spacing: -.045em; margin: .7rem 0 1rem;
}
.hero h1 em { color: var(--green); font-weight: 400; }
.hero-deck { color: var(--muted); font: 400 1.04rem/1.7 system-ui, sans-serif; max-width: 600px; margin: 0; }
.hero-brief {
  position: relative; overflow: hidden; border-radius: 22px; padding: 1.35rem 1.45rem 1.2rem;
  background: var(--green); color: #ffffff; box-shadow: 0 14px 34px rgba(31, 75, 58, .13);
}
.hero-brief::after { content: ""; position: absolute; width: 150px; height: 150px; right: -80px; top: -95px; border: 1px solid rgba(255,255,255,.14); border-radius: 50%; }
.brief-top { display: flex; align-items: center; justify-content: space-between; gap: .75rem; }
.hero-brief .brief-label { color: #c6ded0; }
.brief-badge { border: 1px solid rgba(255,255,255,.28); border-radius: 999px; padding: .27rem .55rem; color: #fff5d9; font: 650 .62rem/1 system-ui, sans-serif; letter-spacing: .08em; }
.hero-brief p { color: #ffffff; font: 400 1.1rem/1.5 Georgia, serif; margin: .75rem 0 .1rem; }
.hero-brief p strong { color: #f7d58c; font-weight: 500; }
.route-graphic { display: block; width: 100%; height: auto; margin: .15rem 0 .15rem; }
.route-graphic path { fill: none; stroke: #b9d8c8; stroke-width: 2.4; stroke-dasharray: 4 5; stroke-linecap: round; }
.route-graphic circle { stroke: #255b49; stroke-width: 2; }
.route-graphic .stop { fill: #e5bd66; }
.route-graphic .depot { fill: #f08a67; }
.brief-foot { color: #d7e7de; font: 500 .75rem/1.5 system-ui, sans-serif; }
.route-graphic path { animation: route-drift 18s linear infinite; }
@keyframes route-drift { to { stroke-dashoffset: -90; } }

.section-heading { display: flex; align-items: baseline; gap: .75rem; margin: 2.5rem 0 1rem; }
.section-index { color: var(--clay); white-space: nowrap; }
.section-index { background: #f8e9dd; border-radius: 999px; padding: .3rem .55rem; }
.section-title { color: var(--ink); font: 400 1.75rem/1.2 Georgia, "Iowan Old Style", serif; margin: 0; letter-spacing: -.02em; }
.section-description { color: var(--muted); font: 400 .91rem/1.55 system-ui, sans-serif; margin: -.45rem 0 1.2rem; }
.upload-panel, .guide-panel, .empty-card {
  background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius);
  padding: 1.35rem 1.5rem; min-height: 100%;
}
.st-key-upload-panel { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); padding: 1.25rem 1.35rem; }
.st-key-upload-panel { border-top: 3px solid var(--green); box-shadow: 0 10px 26px rgba(28, 48, 43, .045); }
.st-key-upload-panel [data-testid="stVerticalBlock"] { gap: .55rem; }
.upload-title { color: var(--ink); font: 400 1.4rem/1.25 Georgia, serif; margin: .15rem 0 .35rem; }
.upload-copy { color: var(--muted); font: 400 .9rem/1.6 system-ui, sans-serif; margin: 0 0 1rem; }
.guide-panel { background: #e8f1ed; border-color: #d8e5db; border-radius: var(--radius); padding: 1.35rem 1.5rem; }
.guide-panel .brief-label { color: var(--green); }
.guide-row { display: flex; justify-content: space-between; gap: 1rem; padding: .7rem 0; border-bottom: 1px solid #d7e0d6; }
.guide-row:last-child { border-bottom: 0; }
.guide-key { color: var(--muted); font: 600 .72rem/1.4 system-ui, sans-serif; letter-spacing: .06em; text-transform: uppercase; }
.guide-value { color: var(--ink); font: 550 .84rem/1.4 system-ui, sans-serif; text-align: right; }
.privacy-note { color: var(--muted); font: 400 .78rem/1.55 system-ui, sans-serif; margin: .9rem 0 0; }
.empty-grid { margin-top: 1.1rem; }
.empty-card { padding: 1.1rem 1.2rem; min-height: 145px; transition: transform .18s ease, box-shadow .18s ease; }
.empty-card:hover { transform: translateY(-3px); box-shadow: 0 12px 24px rgba(28, 48, 43, .08); }
.empty-card--01 { border-top: 3px solid var(--green); background: #fffefa; }
.empty-card--02 { border-top: 3px solid var(--saffron); background: #fff9ea; }
.empty-card--03 { border-top: 3px solid #77aaa3; background: #edf5f3; }
.empty-number { display: inline-block; color: var(--clay); font: 700 .68rem/1 system-ui, sans-serif; letter-spacing: .1em; background: #fae9df; padding: .35rem .48rem; border-radius: 7px; }
.step-icon { display: block; width: 46px; height: 34px; margin: .65rem 0 .1rem; overflow: visible; }
.step-icon path, .step-icon rect, .step-icon circle, .step-icon line, .step-icon polyline { vector-effect: non-scaling-stroke; }
.step-icon .icon-stroke { fill: none; stroke: var(--green); stroke-width: 1.8; stroke-linecap: round; stroke-linejoin: round; }
.step-icon .icon-fill { fill: #e5bd66; stroke: var(--green); stroke-width: 1.4; }
.step-icon--02 .icon-fill { fill: #d47c57; }
.step-icon--03 .icon-fill { fill: #77aaa3; }
.empty-title { color: var(--ink); font: 400 1.12rem/1.3 Georgia, serif; margin: .5rem 0 .25rem; }
.empty-copy { color: var(--muted); font: 400 .82rem/1.55 system-ui, sans-serif; margin: 0; }
.network-card {
  position: relative; overflow: hidden; display: grid; grid-template-columns: minmax(220px, .72fr) minmax(0, 1.5fr);
  align-items: center; gap: 1.5rem; margin-top: 1.35rem; padding: 1.1rem 1.5rem;
  border: 1px solid #d9e4dd; border-radius: 20px; background: linear-gradient(110deg, #e8f1eb 0%, #f5f4ec 54%, #f7eee5 100%);
}
.network-copy { position: relative; z-index: 1; }
.network-copy .brief-label { color: var(--green); }
.network-copy h3 { color: var(--ink); font: 400 1.35rem/1.2 Georgia, serif; margin: .45rem 0; }
.network-copy p { color: var(--muted); font: 400 .82rem/1.55 system-ui, sans-serif; margin: 0; max-width: 310px; }
.network-art { display: block; width: 100%; max-height: 190px; }
.network-art .block { fill: rgba(255,255,255,.67); stroke: #d4dfd6; stroke-width: 1; }
.network-art .street { fill: none; stroke: #d2dcd3; stroke-width: 13; stroke-linecap: round; }
.network-art .route-shadow { fill: none; stroke: rgba(37,91,73,.12); stroke-width: 8; stroke-linecap: round; }
.network-art .route-line { fill: none; stroke: #255b49; stroke-width: 3.5; stroke-dasharray: 7 7; stroke-linecap: round; animation: route-drift 20s linear infinite; }
.network-art .customer { fill: #e4b65b; stroke: white; stroke-width: 3; }
.network-art .hub { fill: #d47c57; stroke: white; stroke-width: 3; }
.network-art .cab-body { fill: #e4b65b; stroke: white; stroke-width: 2; }
.network-art .cab-window { fill: #f8f4e8; }
.network-art .cab-wheel { fill: #34443b; stroke: white; stroke-width: 1.5; }
.network-art .cab-sign { fill: #d47c57; stroke: white; stroke-width: 1.5; }
.network-art .cab-word { fill: white; font: 700 5px system-ui, sans-serif; letter-spacing: .4px; }
.scenario-control { border: 1px solid var(--line); border-radius: 18px; background: var(--surface); padding: 1rem 1.2rem; box-shadow: 0 8px 22px rgba(28,48,43,.035); }
.scenario-readout { display: flex; align-items: center; gap: .9rem; min-height: 86px; }
.scenario-car { width: 92px; min-width: 92px; height: auto; }
.scenario-readout-copy { min-width: 0; }
.scenario-readout-label { color: var(--muted); font: 650 .64rem/1.3 system-ui,sans-serif; letter-spacing: .1em; text-transform: uppercase; }
.scenario-readout-value { color: var(--ink); font: 400 1.65rem/1.1 Georgia,serif; margin-top: .2rem; }
.scenario-readout-foot { color: var(--muted); font: 400 .73rem/1.4 system-ui,sans-serif; margin-top: .28rem; }
.capacity-track { height: 5px; margin-top: .7rem; border-radius: 99px; background: #e5ebe5; overflow: hidden; }
.capacity-fill { height: 100%; border-radius: inherit; background: linear-gradient(90deg,#77aaa3,#255b49,#e4b65b); transition: width .2s ease; }

div[data-testid="stFileUploaderDropzone"] {
  background: #fbfcfa; border: 1px dashed #9fb4a3; border-radius: 14px; min-height: 105px;
  transition: background-color .18s ease, border-color .18s ease;
}
div[data-testid="stFileUploaderDropzone"]:hover { background: var(--sage); border-color: var(--green); }
div[data-testid="stFileUploaderDropzone"] button { border-radius: 9px; border-color: #c5d2c7; color: var(--green-deep); }

div[data-testid="stMetric"] {
  background: var(--surface); border: 1px solid var(--line); border-radius: 15px;
  padding: 1rem 1.05rem; box-shadow: 0 3px 12px rgba(25, 48, 35, .025);
}
div[data-testid="stColumn"]:nth-child(1) div[data-testid="stMetric"] { border-top: 3px solid var(--green); }
div[data-testid="stColumn"]:nth-child(2) div[data-testid="stMetric"] { border-top: 3px solid var(--clay); }
div[data-testid="stColumn"]:nth-child(3) div[data-testid="stMetric"] { border-top: 3px solid #77aaa3; }
div[data-testid="stColumn"]:nth-child(4) div[data-testid="stMetric"] { border-top: 3px solid var(--saffron); }
div[data-testid="stColumn"]:nth-child(5) div[data-testid="stMetric"] { border-top: 3px solid var(--blue); }
div[data-testid="stMetricLabel"] p { color: var(--muted); font: 650 .68rem/1.35 system-ui, sans-serif; letter-spacing: .09em; text-transform: uppercase; }
div[data-testid="stMetricValue"] { color: var(--ink); font: 550 1.55rem/1.25 system-ui, sans-serif; }
div[data-testid="stTabs"] button[role="tab"] { color: var(--muted); font-weight: 600; padding: .8rem 1rem; }
div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] { color: var(--green-deep); }
div[data-testid="stTabs"] [data-baseweb="tab-highlight"] { background: var(--clay); height: 3px; border-radius: 99px; }
.stButton button { border-radius: 999px; min-height: 2.85rem; padding: .45rem 1.15rem; font-weight: 650; transition: transform .16s ease, box-shadow .16s ease, background-color .16s ease; }
.stButton button:hover { transform: translateY(-1px); box-shadow: 0 6px 16px rgba(31, 67, 48, .12); }
.stButton button[kind="primary"] { background: var(--green); border-color: var(--green); }
.stButton button[kind="primary"]:hover { background: var(--green-deep); border-color: var(--green-deep); }
button:focus-visible, input:focus-visible, [tabindex]:focus-visible { outline: 3px solid #bd805c !important; outline-offset: 3px !important; }
div[data-testid="stAlert"] { border-radius: 13px; }
div[data-testid="stAlert"][kind="success"] { background: #e5f1e8; border-color: #c7dfcd; }
div[data-testid="stPlotlyChart"], div[data-testid="stDataFrame"] { background: var(--surface); border: 1px solid var(--line); border-radius: 16px; overflow: hidden; }
div[data-testid="stSelectbox"] > label { color: var(--muted); font-size: .78rem; font-weight: 650; letter-spacing: .04em; }
div[data-testid="stSelectbox"] > div > div { border-radius: 12px; border-color: var(--line); background: var(--surface); }

@media (max-width: 850px) {
  .main .block-container { padding: 1rem 1.2rem 3rem; }
  .hero { grid-template-columns: 1fr; gap: 1.5rem; padding-bottom: 2rem; }
  .hero-brief { max-width: 600px; }
  .network-card { grid-template-columns: 1fr; gap: .4rem; }
  .network-art { max-height: 150px; }
}
@media (max-width: 560px) {
  .main .block-container { padding: .75rem .85rem 2rem; }
  .masthead { margin-bottom: 1.8rem; }
  .masthead-meta { font-size: .58rem; gap: .35rem; }
  .brand-mark { width: 34px; height: 34px; }
  .hero h1 { font-size: clamp(2.6rem, 14vw, 4rem); }
  .section-heading { align-items: flex-start; gap: .5rem; flex-direction: column; }
  .upload-panel, .guide-panel { padding: 1.05rem; }
}
@media (max-width: 700px) {
  div[data-testid="stHorizontalBlock"] { flex-wrap: wrap; gap: .65rem; }
  div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] { flex: 1 1 calc(50% - .65rem) !important; min-width: calc(50% - .65rem) !important; }
}
@media (max-width: 440px) {
  div[data-testid="stHorizontalBlock"] > div[data-testid="stColumn"] { flex: 1 1 100% !important; min-width: 100% !important; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { scroll-behavior: auto !important; transition-duration: .01ms !important; animation-duration: .01ms !important; }
}
</style>
"""


def _section_heading(index: str, title: str, description: str) -> None:
    st.html(
        f'<div class="section-heading"><span class="section-index">{index}</span>'
        f'<h2 class="section-title">{title}</h2></div>'
        f'<p class="section-description">{description}</p>'
    )


def _render_solution(instance, result, report: ValidationReport, label: str) -> None:
    _section_heading("03 / PLAN", f"{label} route plan", "A validated view of the routes, distance, and vehicle loading.")
    metrics = st.columns(5)
    metrics[0].metric("Total distance", f"{report.total_distance:,}")
    metrics[1].metric("Vehicles used", len(result.routes))
    metrics[2].metric("Optimization time", f"{result.elapsed_seconds:.2f} s")
    metrics[3].metric("Best found at", f"{result.best_found_seconds:.2f} s")
    metrics[4].metric("Capacity", result.capacity)

    route_options = ["All routes", *[f"Route {index}" for index in range(1, len(result.routes) + 1)]]
    route_focus = st.selectbox(
        "Map focus",
        route_options,
        key=f"{label.lower()}_route_focus",
        help="Focus the map on one vehicle route. Choose All routes to restore the complete plan.",
    )
    focused_route = None if route_focus == "All routes" else int(route_focus.split()[-1])

    figure = go.Figure()
    colors = ["#255b49", "#d47c57", "#526f91", "#8472a0", "#d2a546", "#3f8580", "#bd6d7b", "#7d9366"]
    for route_no, route in enumerate(result.routes, 1):
        if focused_route is not None and route_no != focused_route:
            continue
        color = colors[(route_no - 1) % len(colors)]
        xs = [instance.coordinates[node][0] for node in route]
        ys = [instance.coordinates[node][1] for node in route]
        figure.add_trace(
            go.Scatter(
                x=xs,
                y=ys,
                mode="lines+markers",
                name=f"Route {route_no}",
                showlegend=len(result.routes) <= 12,
                line={"color": color, "width": 2.3},
                marker={"size": 6, "color": color, "line": {"color": "#ffffff", "width": 1}},
                text=[str(node) for node in route],
                hoverinfo="name+text+x+y",
            )
        )
    depot_xy = instance.coordinates[instance.depot]
    figure.add_trace(
        go.Scatter(
            x=[depot_xy[0]], y=[depot_xy[1]], mode="markers+text", name="Depot",
            marker={"symbol": "star", "size": 16, "color": "#b87551", "line": {"color": "#ffffff", "width": 1.5}},
            text=[f"Depot {instance.depot}"], textposition="top center",
            hoverinfo="name+text+x+y",
        )
    )
    figure.update_layout(
        title=f"{label} route map · {route_focus.lower()}",
        xaxis_title="X coordinate",
        yaxis_title="Y coordinate",
        legend_title="Vehicle routes",
        height=500,
        margin={"l": 28, "r": 22, "t": 48, "b": 28},
        paper_bgcolor="#fffefa",
        plot_bgcolor="#fffefa",
        font={"family": "Inter, system-ui, sans-serif", "color": "#34443b", "size": 12},
        hoverlabel={"bgcolor": "#1e2b25", "font": {"color": "#ffffff"}},
        hovermode="closest",
        legend={"orientation": "h", "y": -0.16, "x": 0, "bgcolor": "rgba(255,255,255,0)"},
    )
    figure.update_xaxes(showgrid=True, gridcolor="#edf0ec", zeroline=False, title_font={"size": 11})
    figure.update_yaxes(showgrid=True, gridcolor="#edf0ec", zeroline=False, scaleanchor="x", scaleratio=1, title_font={"size": 11})
    st.plotly_chart(figure, width="stretch")

    _section_heading("04 / FLEET", "Capacity across the fleet", "Compare each vehicle’s load with its available capacity.")
    utilizations = [metric.capacity_utilization * 100 for metric in report.route_metrics]
    route_names = [f"Vehicle {index}" for index in range(1, len(report.route_metrics) + 1)]
    loads = [metric.load for metric in report.route_metrics]
    fill_colors = ["#255b49" if value < 75 else "#d2a546" if value < 90 else "#d47c57" for value in utilizations]
    loading_chart = go.Figure(
        go.Bar(
            x=route_names,
            y=utilizations,
            customdata=loads,
            marker={"color": fill_colors, "line": {"color": "#fffefa", "width": 1}},
            hovertemplate="%{x}<br>Capacity used: %{y:.1f}%<br>Load: %{customdata}<extra></extra>",
        )
    )
    loading_chart.add_hline(y=100, line_color="#bd6d7b", line_dash="dot", annotation_text="Capacity limit", annotation_position="top left")
    loading_chart.update_layout(
        height=300,
        margin={"l": 24, "r": 28, "t": 36, "b": 48},
        paper_bgcolor="#fffefa",
        plot_bgcolor="#fffefa",
        font={"family": "Inter, system-ui, sans-serif", "color": "#34443b", "size": 11},
        showlegend=False,
        hoverlabel={"bgcolor": "#1e2b25", "font": {"color": "#ffffff"}},
    )
    loading_chart.update_xaxes(showgrid=False, tickangle=-35)
    loading_chart.update_yaxes(range=[0, 112], ticksuffix="%", showgrid=True, gridcolor="#edf0ec", zeroline=False, title="Capacity used")
    st.plotly_chart(loading_chart, width="stretch", config={"displayModeBar": False, "scrollZoom": False})

    _section_heading("05 / FLEET", "Vehicle detail", "Visit sequence and utilization for every route.")
    rows = []
    for index, route_metrics in enumerate(report.route_metrics, 1):
        rows.append(
            {
                "Vehicle": index,
                "Visit sequence": " → ".join(map(str, route_metrics.route)),
                "Distance": route_metrics.distance,
                "Load": route_metrics.load,
                "Capacity utilization": f"{route_metrics.capacity_utilization:.1%}",
            }
        )
    st.dataframe(rows, width="stretch", hide_index=True)


st.set_page_config(
    page_title="Route / Desk — CVRP Decision Support",
    page_icon="🚚",
    layout="wide",
    initial_sidebar_state="collapsed",
)
st.html(_STYLE)
st.html(
    '''
    <header class="masthead" aria-label="Route Desk">
      <div class="brand-lockup">
        <span class="brand-mark" aria-hidden="true">R</span>
        <div class="brand-copy">
          <span class="brand-overline">Operations research</span>
          <span class="brand-name">ROUTE / DESK</span>
        </div>
      </div>
      <div class="masthead-meta"><span class="live-dot" aria-hidden="true"></span><span>Decision support</span><span class="meta-divider" aria-hidden="true"></span><span>CVRP / 01</span></div>
    </header>
    <section class="hero" aria-labelledby="hero-title">
      <div>
        <p class="eyebrow">Planning desk · single-depot routing</p>
        <h1 id="hero-title">Make every mile<br><em>work harder.</em></h1>
        <p class="hero-deck">Build practical delivery plans from your own instance. Compare route distance, fleet use, and load with feasibility checked against the original data.</p>
      </div>
      <aside class="hero-brief" aria-label="Benchmark objective">
        <div class="brief-top"><span class="brief-label">The benchmark</span><span class="brief-badge">PROFILE 01</span></div>
        <p>One depot. Every customer.<br><strong>Shortest total distance.</strong></p>
        <svg class="route-graphic" viewBox="0 0 300 78" aria-hidden="true">
          <path d="M18 53 C48 17 69 17 96 39 S142 67 166 34 S219 14 244 43 S270 62 286 25" />
          <circle class="depot" cx="18" cy="53" r="7" />
          <circle class="stop" cx="96" cy="39" r="5" />
          <circle class="stop" cx="166" cy="34" r="5" />
          <circle class="stop" cx="244" cy="43" r="5" />
          <circle class="depot" cx="286" cy="25" r="7" />
        </svg>
        <span class="brief-foot">Integer EUC_2D · seed 42 · 30-second limit</span>
      </aside>
    </section>
    '''.strip()
)

_section_heading("01 / INPUT", "Start with an instance", "Upload a compatible standard CVRP file to open the planning desk.")
upload_col, guide_col = st.columns([1.35, 0.85], gap="large")
with upload_col:
    with st.container(key="upload-panel"):
        st.html('<p class="upload-title">Bring your route data</p><p class="upload-copy">Choose a TSPLIB-style <code>.vrp</code> file. Node IDs, coordinates, demands, depot, and capacity are read from the file.</p>')
        uploaded = st.file_uploader(
            "Select a CVRP file",
            type=["vrp"],
            accept_multiple_files=False,
            help="Your upload is processed in memory in this session and is not saved by the application.",
        )
with guide_col:
    st.html(
        '''
        <aside class="guide-panel" aria-label="Benchmark settings">
          <span class="brief-label">Benchmark profile</span>
          <div class="guide-row"><span class="guide-key">Objective</span><span class="guide-value">Total integer distance</span></div>
          <div class="guide-row"><span class="guide-key">Fleet</span><span class="guide-value">Homogeneous · unrestricted</span></div>
          <div class="guide-row"><span class="guide-key">Search</span><span class="guide-value">Seed 42 · up to 30 sec</span></div>
          <p class="privacy-note">Files are parsed in memory for this session. The application does not write or log their contents.</p>
        </aside>
        '''.strip()
    )

if uploaded is None:
    _section_heading("02 / WORKFLOW", "A clear path from file to fleet", "The benchmark stays separate from any capacity scenario you choose to explore.")
    empty_cols = st.columns(3, gap="medium")
    for col, number, title, copy, icon in zip(
        empty_cols,
        ("01", "02", "03"),
        ("Upload", "Optimize", "Review"),
        (
            "Start with a standard .vrp instance.",
            "Build routes under original capacity and benchmark rules.",
            "Inspect the map, vehicle sequence, distance, and load.",
        ),
        (
            '<svg class="step-icon step-icon--01" viewBox="0 0 48 36" aria-hidden="true"><path class="icon-stroke" d="M24 32s12-11 12-19a12 12 0 1 0-24 0c0 8 12 19 12 19z"/><circle class="icon-fill" cx="24" cy="13" r="4"/><path class="icon-stroke" d="M38 28h7m-3.5-3.5v7"/></svg>',
            '<svg class="step-icon step-icon--02" viewBox="0 0 48 36" aria-hidden="true"><path class="icon-stroke" d="M5 23h3l3-9h24l5 9h3v8h-5m-28 0H8v-8m5 8h21"/><path class="icon-fill" d="M14 15h8v7H12zm10 0h8l4 7H24z"/><circle class="icon-stroke" cx="14" cy="30" r="3"/><circle class="icon-stroke" cx="35" cy="30" r="3"/><rect x="19" y="9" width="10" height="5" rx="2" fill="#e4b65b" stroke="#255b49" stroke-width="1.4"/><path class="icon-stroke" d="M11 25h26"/></svg>',
            '<svg class="step-icon step-icon--03" viewBox="0 0 48 36" aria-hidden="true"><path class="icon-stroke" d="M6 29h36M10 24l8-8 7 5 12-12"/><circle class="icon-fill" cx="10" cy="24" r="3"/><circle class="icon-fill" cx="18" cy="16" r="3"/><circle class="icon-fill" cx="25" cy="21" r="3"/><circle class="icon-fill" cx="37" cy="9" r="3"/><path class="icon-stroke" d="M31 9h6V3"/></svg>',
        ),
    ):
        with col:
            st.html(
                f'<article class="empty-card empty-card--{number}"><span class="empty-number">{number}</span>{icon}<h3 class="empty-title">{title}</h3><p class="empty-copy">{copy}</p></article>'
            )
    st.html(
        '''
        <section class="network-card" aria-label="Illustration of a taxi route through a customer network">
          <div class="network-copy">
            <span class="brief-label">From depot to doorstep</span>
            <h3>Every stop, in its place.</h3>
            <p>A small view of the planning challenge: connect every customer, respect vehicle capacity, and bring each route home.</p>
          </div>
          <svg class="network-art" viewBox="0 0 600 190" role="img" aria-labelledby="network-title">
            <title id="network-title">Illustrative cab route through a neighborhood, connecting its depot and passengers</title>
            <path class="street" d="M24 34H560M24 96H560M24 158H560M78 14V178M198 14V178M318 14V178M438 14V178M540 14V178" />
            <rect class="block" x="96" y="48" width="80" height="34" rx="9"/><rect class="block" x="217" y="109" width="80" height="34" rx="9"/>
            <rect class="block" x="337" y="48" width="80" height="34" rx="9"/><rect class="block" x="457" y="109" width="62" height="34" rx="9"/>
            <path class="route-shadow" d="M48 96C106 96 118 34 178 34S247 96 298 96 365 158 418 158 473 96 550 96"/>
            <path class="route-line" d="M48 96C106 96 118 34 178 34S247 96 298 96 365 158 418 158 473 96 550 96"/>
            <circle class="hub" cx="48" cy="96" r="10"/><circle class="customer" cx="178" cy="34" r="7"/>
            <circle class="customer" cx="298" cy="96" r="7"/><circle class="customer" cx="418" cy="158" r="7"/>
            <circle class="hub" cx="550" cy="96" r="10"/>
            <g transform="translate(325 122)" aria-hidden="true">
              <rect class="cab-body" x="0" y="5" width="29" height="15" rx="5"/><path class="cab-body" d="M6 5l5-7h12l6 7z"/>
              <path class="cab-window" d="M12 0h8l4 5H9z"/><rect x="2" y="11" width="26" height="3" fill="#fffefa"/>
              <path d="M4 11h4v3H4zm8 0h4v3h-4zm8 0h4v3h-4z" fill="#34443b"/>
              <rect class="cab-sign" x="12" y="-8" width="11" height="6" rx="2"/><text class="cab-word" x="17.5" y="-3.5" text-anchor="middle">CAB</text>
              <circle class="cab-wheel" cx="8" cy="20" r="3.2"/><circle class="cab-wheel" cx="24" cy="20" r="3.2"/>
            </g>
          </svg>
        </section>
        '''.strip()
    )
    st.stop()

payload = uploaded.getvalue()
identity = hashlib.sha256(payload).hexdigest()
if st.session_state.get("input_identity") != identity:
    for key in ("benchmark_result", "benchmark_report", "scenario_result", "scenario_report"):
        st.session_state.pop(key, None)
    st.session_state["input_identity"] = identity
    try:
        st.session_state["instance"] = parse_vrp(payload, filename=uploaded.name)
        st.session_state.pop("parse_error", None)
    except VRPParseError as exc:
        st.session_state.pop("instance", None)
        st.session_state["parse_error"] = str(exc)

if "parse_error" in st.session_state:
    _section_heading("02 / CHECK", "We could not read this file", "Review the message below and choose a compatible standard CVRP .vrp file.")
    st.error(st.session_state["parse_error"])
    st.stop()

instance = st.session_state["instance"]
_section_heading("02 / INSTANCE", "Instance at a glance", "Parsed from your upload. No local instance files are required.")
summary = st.columns(4)
summary[0].metric("Customers", len(instance.customers))
summary[1].metric("Depot node", instance.depot)
summary[2].metric("Vehicle capacity", instance.capacity)
summary[3].metric("Input", uploaded.name)


def solve_and_validate(capacity: int | None) -> tuple[object, ValidationReport]:
    result = solve_cvrp(instance, time_limit=30.0, seed=42, capacity=capacity)
    report = validate_solution(instance, result.routes, capacity=result.capacity)
    return result, report


benchmark_tab, scenario_tab = st.tabs(["01  Benchmark", "02  Capacity scenario"])
with benchmark_tab:
    st.html('<p class="section-description">Original capacity · homogeneous vehicles · unrestricted fleet · total integer distance · seed 42</p>')
    if st.button("Optimize benchmark", type="primary", key="run_benchmark"):
        try:
            result, report = solve_and_validate(None)
            st.session_state["benchmark_result"] = result
            st.session_state["benchmark_report"] = report
        except (InfeasibleInstanceError, ValueError, TimeoutError) as exc:
            st.error(str(exc))
    if "benchmark_result" in st.session_state:
        result = st.session_state["benchmark_result"]
        report = st.session_state["benchmark_report"]
        if report.feasible and report.total_distance == result.total_distance:
            st.success("Feasibility independently validated.")
        else:
            st.error("The returned routes failed independent validation.")
            for error in report.errors:
                st.write(f"- {error}")
        _render_solution(instance, result, report, label="Benchmark")

with scenario_tab:
    _section_heading("SCENARIO / CAPACITY", "Explore a different operating condition", "Scenario results are kept separate from the default benchmark.")
    control_col, cab_col = st.columns([1.15, .85], gap="medium")
    with control_col:
        with st.container(key="scenario-control"):
            capacity_percent = st.slider("Vehicle capacity relative to input", 50, 150, 90, 5, key="scenario_capacity_percent")
            st.caption("Slide to explore a lighter or heavier operating day. The benchmark remains unchanged.")
    scenario_capacity = max(1, round(instance.capacity * capacity_percent / 100))
    with cab_col:
        meter_width = min(100, max(0, capacity_percent / 150 * 100))
        st.html(
            f'''
            <aside class="scenario-control" aria-label="Live cab capacity scenario preview">
              <div class="scenario-readout">
                <svg class="scenario-car" viewBox="0 0 120 68" role="img" aria-label="Illustrated yellow city cab">
                  <ellipse cx="59" cy="56" rx="52" ry="5" fill="rgba(28,48,43,.10)"/>
                  <path d="M13 43l6-16c2-5 6-8 12-8h48c7 0 12 3 16 9l8 15 6 4v10H10V47z" fill="#e4b65b" stroke="#255b49" stroke-width="2.5" stroke-linejoin="round"/>
                  <path d="M35 23h17v15H29l5-12zM56 23h20c5 0 9 2 12 7l4 8H56z" fill="#f8f4e8" stroke="#255b49" stroke-width="1.6" stroke-linejoin="round"/>
                  <rect x="50" y="12" width="22" height="10" rx="3" fill="#d47c57" stroke="#fffefa" stroke-width="2"/>
                  <text x="61" y="19" text-anchor="middle" fill="white" font-family="system-ui,sans-serif" font-size="6" font-weight="700" letter-spacing=".5">CITY CAB</text>
                  <path d="M14 43h92" stroke="#fffefa" stroke-width="4"/><path d="M19 43h13m6 0h13m6 0h13m6 0h13m6 0h10" stroke="#34443b" stroke-width="4"/>
                  <circle cx="30" cy="55" r="8" fill="#34443b" stroke="#fffefa" stroke-width="2"/><circle cx="89" cy="55" r="8" fill="#34443b" stroke="#fffefa" stroke-width="2"/>
                  <circle cx="30" cy="55" r="2.5" fill="#d9e1da"/><circle cx="89" cy="55" r="2.5" fill="#d9e1da"/>
                </svg>
                <div class="scenario-readout-copy">
                  <div class="scenario-readout-label">Dispatch preview</div>
                  <div class="scenario-readout-value">{capacity_percent}%</div>
                  <div class="scenario-readout-foot">Capacity · {scenario_capacity} units per cab</div>
                </div>
              </div>
              <div class="capacity-track" role="img" aria-label="Capacity setting {capacity_percent} percent of the allowed scenario range">
                <div class="capacity-fill" style="width:{meter_width:.1f}%"></div>
              </div>
              <p class="privacy-note">Input benchmark capacity: {instance.capacity} units</p>
            </aside>
            '''.strip()
        )
    if st.button("Optimize scenario", key="run_scenario"):
        try:
            result, report = solve_and_validate(scenario_capacity)
            st.session_state["scenario_result"] = result
            st.session_state["scenario_report"] = report
            st.session_state["scenario_capacity"] = scenario_capacity
        except (InfeasibleInstanceError, ValueError, TimeoutError) as exc:
            st.error(str(exc))
    if "scenario_result" in st.session_state:
        result = st.session_state["scenario_result"]
        report = st.session_state["scenario_report"]
        if st.session_state.get("scenario_capacity") != scenario_capacity:
            st.info("Capacity changed. Run the scenario again to refresh these results.")
        elif report.feasible and report.total_distance == result.total_distance:
            st.success("Scenario feasibility independently validated.")
        else:
            st.error("The scenario routes failed independent validation.")
            for error in report.errors:
                st.write(f"- {error}")
        _render_solution(instance, result, report, label="Scenario")
