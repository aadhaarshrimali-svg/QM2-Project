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
  --paper: #f5f5f0;
  --surface: #ffffff;
  --ink: #1e2b25;
  --muted: #69766f;
  --line: #dce3dc;
  --green: #315d49;
  --green-deep: #244a39;
  --sage: #e9f0e9;
  --clay: #b87551;
  --radius: 18px;
}

[data-testid="stAppViewContainer"] { background: var(--paper); color: var(--ink); }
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
.hero-brief { border-left: 2px solid #b9cbbb; padding: .25rem 0 .2rem 1.2rem; margin-bottom: .2rem; }
.hero-brief p { color: var(--ink); font: 400 1.05rem/1.55 Georgia, serif; margin: .55rem 0 .75rem; }
.brief-foot { color: var(--muted); font: 500 .78rem/1.5 system-ui, sans-serif; }

.section-heading { display: flex; align-items: baseline; gap: .75rem; margin: 2.5rem 0 1rem; }
.section-index { color: var(--clay); white-space: nowrap; }
.section-title { color: var(--ink); font: 400 1.75rem/1.2 Georgia, "Iowan Old Style", serif; margin: 0; letter-spacing: -.02em; }
.section-description { color: var(--muted); font: 400 .91rem/1.55 system-ui, sans-serif; margin: -.45rem 0 1.2rem; }
.upload-panel, .guide-panel, .empty-card {
  background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius);
  padding: 1.35rem 1.5rem; min-height: 100%;
}
.st-key-upload-panel { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); padding: 1.25rem 1.35rem; }
.st-key-upload-panel [data-testid="stVerticalBlock"] { gap: .55rem; }
.upload-title { color: var(--ink); font: 400 1.4rem/1.25 Georgia, serif; margin: .15rem 0 .35rem; }
.upload-copy { color: var(--muted); font: 400 .9rem/1.6 system-ui, sans-serif; margin: 0 0 1rem; }
.guide-panel { background: #eef2eb; border-color: #e2e9e0; }
.guide-row { display: flex; justify-content: space-between; gap: 1rem; padding: .7rem 0; border-bottom: 1px solid #d7e0d6; }
.guide-row:last-child { border-bottom: 0; }
.guide-key { color: var(--muted); font: 600 .72rem/1.4 system-ui, sans-serif; letter-spacing: .06em; text-transform: uppercase; }
.guide-value { color: var(--ink); font: 550 .84rem/1.4 system-ui, sans-serif; text-align: right; }
.privacy-note { color: var(--muted); font: 400 .78rem/1.55 system-ui, sans-serif; margin: .9rem 0 0; }
.empty-grid { margin-top: 1.1rem; }
.empty-card { padding: 1.1rem 1.2rem; }
.empty-number { color: var(--clay); font: 650 .7rem/1 system-ui, sans-serif; letter-spacing: .1em; }
.empty-title { color: var(--ink); font: 400 1.12rem/1.3 Georgia, serif; margin: .5rem 0 .25rem; }
.empty-copy { color: var(--muted); font: 400 .82rem/1.55 system-ui, sans-serif; margin: 0; }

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
div[data-testid="stMetricLabel"] p { color: var(--muted); font: 650 .68rem/1.35 system-ui, sans-serif; letter-spacing: .09em; text-transform: uppercase; }
div[data-testid="stMetricValue"] { color: var(--ink); font: 550 1.55rem/1.25 system-ui, sans-serif; }
div[data-testid="stTabs"] button[role="tab"] { color: var(--muted); font-weight: 600; padding: .8rem 1rem; }
div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] { color: var(--green-deep); }
div[data-testid="stTabs"] [data-baseweb="tab-highlight"] { background: var(--green); height: 2px; }
.stButton button { border-radius: 999px; min-height: 2.85rem; padding: .45rem 1.15rem; font-weight: 650; transition: transform .16s ease, box-shadow .16s ease, background-color .16s ease; }
.stButton button:hover { transform: translateY(-1px); box-shadow: 0 6px 16px rgba(31, 67, 48, .12); }
.stButton button[kind="primary"] { background: var(--green); border-color: var(--green); }
.stButton button[kind="primary"]:hover { background: var(--green-deep); border-color: var(--green-deep); }
button:focus-visible, input:focus-visible, [tabindex]:focus-visible { outline: 3px solid #bd805c !important; outline-offset: 3px !important; }
div[data-testid="stAlert"] { border-radius: 13px; }
div[data-testid="stPlotlyChart"], div[data-testid="stDataFrame"] { background: var(--surface); border: 1px solid var(--line); border-radius: 16px; overflow: hidden; }

@media (max-width: 850px) {
  .main .block-container { padding: 1rem 1.2rem 3rem; }
  .hero { grid-template-columns: 1fr; gap: 1.5rem; padding-bottom: 2rem; }
  .hero-brief { max-width: 600px; }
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
    st.markdown(
        f'<div class="section-heading"><span class="section-index">{index}</span>'
        f'<h2 class="section-title">{title}</h2></div>'
        f'<p class="section-description">{description}</p>',
        unsafe_allow_html=True,
    )


def _render_solution(instance, result, report: ValidationReport, label: str) -> None:
    _section_heading("03 / PLAN", f"{label} route plan", "A validated view of the routes, distance, and vehicle loading.")
    metrics = st.columns(5)
    metrics[0].metric("Total distance", f"{report.total_distance:,}")
    metrics[1].metric("Vehicles used", len(result.routes))
    metrics[2].metric("Optimization time", f"{result.elapsed_seconds:.2f} s")
    metrics[3].metric("Best found at", f"{result.best_found_seconds:.2f} s")
    metrics[4].metric("Capacity", result.capacity)

    figure = go.Figure()
    colors = ["#315d49", "#9a674b", "#5a7281", "#75657e", "#71896c", "#ad873e", "#4f706d", "#a76e67"]
    for route_no, route in enumerate(result.routes, 1):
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
        title=f"{label} route map",
        xaxis_title="X coordinate",
        yaxis_title="Y coordinate",
        legend_title="Vehicle routes",
        height=540,
        margin={"l": 28, "r": 22, "t": 48, "b": 28},
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font={"family": "Inter, system-ui, sans-serif", "color": "#34443b", "size": 12},
        hoverlabel={"bgcolor": "#1e2b25", "font": {"color": "#ffffff"}},
        legend={"orientation": "h", "y": -0.16, "x": 0, "bgcolor": "rgba(255,255,255,0)"},
    )
    figure.update_xaxes(showgrid=True, gridcolor="#edf0ec", zeroline=False, title_font={"size": 11})
    figure.update_yaxes(showgrid=True, gridcolor="#edf0ec", zeroline=False, scaleanchor="x", scaleratio=1, title_font={"size": 11})
    st.plotly_chart(figure, width="stretch")

    _section_heading("04 / FLEET", "Vehicle detail", "Visit sequence and utilization for every route.")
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
st.markdown(_STYLE, unsafe_allow_html=True)
st.markdown(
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
        <span class="brief-label">The benchmark</span>
        <p>One depot. Every customer.<br><strong>Shortest total distance.</strong></p>
        <span class="brief-foot">Integer EUC_2D · seed 42 · 30-second limit</span>
      </aside>
    </section>
    '''.strip(),
    unsafe_allow_html=True,
)

_section_heading("01 / INPUT", "Start with an instance", "Upload a compatible standard CVRP file to open the planning desk.")
upload_col, guide_col = st.columns([1.35, 0.85], gap="large")
with upload_col:
    with st.container(key="upload-panel"):
        st.markdown('<p class="upload-title">Bring your route data</p><p class="upload-copy">Choose a TSPLIB-style <code>.vrp</code> file. Node IDs, coordinates, demands, depot, and capacity are read from the file.</p>', unsafe_allow_html=True)
        uploaded = st.file_uploader(
            "Select a CVRP file",
            type=["vrp"],
            accept_multiple_files=False,
            help="Your upload is processed in memory in this session and is not saved by the application.",
        )
with guide_col:
    st.markdown(
        '''
        <aside class="guide-panel" aria-label="Benchmark settings">
          <span class="brief-label">Benchmark profile</span>
          <div class="guide-row"><span class="guide-key">Objective</span><span class="guide-value">Total integer distance</span></div>
          <div class="guide-row"><span class="guide-key">Fleet</span><span class="guide-value">Homogeneous · unrestricted</span></div>
          <div class="guide-row"><span class="guide-key">Search</span><span class="guide-value">Seed 42 · up to 30 sec</span></div>
          <p class="privacy-note">Files are parsed in memory for this session. The application does not write or log their contents.</p>
        </aside>
        '''.strip(),
        unsafe_allow_html=True,
    )

if uploaded is None:
    _section_heading("02 / WORKFLOW", "A clear path from file to fleet", "The benchmark stays separate from any capacity scenario you choose to explore.")
    empty_cols = st.columns(3, gap="medium")
    for col, number, title, copy in zip(
        empty_cols,
        ("01", "02", "03"),
        ("Upload", "Optimize", "Review"),
        (
            "Start with a standard .vrp instance.",
            "Build routes under original capacity and benchmark rules.",
            "Inspect the map, vehicle sequence, distance, and load.",
        ),
    ):
        with col:
            st.markdown(
                f'<article class="empty-card"><span class="empty-number">{number}</span><h3 class="empty-title">{title}</h3><p class="empty-copy">{copy}</p></article>',
                unsafe_allow_html=True,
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
    st.markdown('<p class="section-description">Original capacity · homogeneous vehicles · unrestricted fleet · total integer distance · seed 42</p>', unsafe_allow_html=True)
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
    capacity_percent = st.slider("Vehicle capacity relative to input", 50, 150, 90, 5, key="scenario_capacity_percent")
    scenario_capacity = max(1, round(instance.capacity * capacity_percent / 100))
    st.write(f"Scenario capacity: **{scenario_capacity}** (input benchmark capacity: {instance.capacity})")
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
