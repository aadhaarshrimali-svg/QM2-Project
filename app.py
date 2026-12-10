"""Streamlit CVRP decision-support application."""

from __future__ import annotations

import hashlib

import plotly.graph_objects as go
import streamlit as st

from parser import VRPParseError, parse_vrp
from solver import InfeasibleInstanceError, solve_cvrp
from validator import ValidationReport, validate_solution


def _render_solution(instance, result, report: ValidationReport, label: str) -> None:
    metrics = st.columns(5)
    metrics[0].metric("Total distance", f"{report.total_distance:,}")
    metrics[1].metric("Vehicles used", len(result.routes))
    metrics[2].metric("Optimization time", f"{result.elapsed_seconds:.2f} s")
    metrics[3].metric("Best found at", f"{result.best_found_seconds:.2f} s")
    metrics[4].metric("Capacity", result.capacity)

    figure = go.Figure()
    colors = ["#2563eb", "#dc2626", "#059669", "#7c3aed", "#d97706", "#0891b2", "#be185d", "#4d7c0f"]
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
                line={"color": color, "width": 2},
                marker={"size": 7},
                text=[str(node) for node in route],
                hovertemplate="Route %{fullData.name}<br>Node %{text}<br>(%{x}, %{y})<extra></extra>",
            )
        )
    depot_xy = instance.coordinates[instance.depot]
    figure.add_trace(
        go.Scatter(
            x=[depot_xy[0]], y=[depot_xy[1]], mode="markers+text", name="Depot",
            marker={"symbol": "star", "size": 17, "color": "#111827"},
            text=[f"Depot {instance.depot}"], textposition="top center",
            hovertemplate="Depot %{text}<br>(%{x}, %{y})<extra></extra>",
        )
    )
    figure.update_layout(
        title=f"{label} route map",
        xaxis_title="X coordinate",
        yaxis_title="Y coordinate",
        legend_title="Vehicle routes",
        height=620,
        margin={"l": 20, "r": 20, "t": 55, "b": 20},
    )
    figure.update_yaxes(scaleanchor="x", scaleratio=1)
    st.plotly_chart(figure, width="stretch")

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


st.set_page_config(page_title="CVRP Decision Support", page_icon="🚚", layout="wide")
st.title("CVRP Decision-Support System")
st.caption("Single-depot capacitated vehicle routing with integer EUC_2D distance.")
st.markdown(
    "Upload a compatible standard `.vrp` file. The application processes the upload in memory "
    "within your Streamlit session; it does not save it to disk, log its contents, or send it to another service."
)

uploaded = st.file_uploader("Choose a CVRP instance", type=["vrp"], accept_multiple_files=False)
if uploaded is None:
    st.info("Upload a `.vrp` file to inspect the instance and optimize routes.")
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
    st.error(st.session_state["parse_error"])
    st.stop()

instance = st.session_state["instance"]
st.subheader("Instance summary")
summary = st.columns(4)
summary[0].metric("Customers", len(instance.customers))
summary[1].metric("Depot node", instance.depot)
summary[2].metric("Vehicle capacity", instance.capacity)
summary[3].metric("Input", uploaded.name)


def solve_and_validate(capacity: int | None) -> tuple[object, ValidationReport]:
    result = solve_cvrp(instance, time_limit=30.0, seed=42, capacity=capacity)
    report = validate_solution(instance, result.routes, capacity=result.capacity)
    return result, report


benchmark_tab, scenario_tab = st.tabs(["Benchmark mode", "Operating scenario"])
with benchmark_tab:
    st.markdown("Original capacity, homogeneous vehicles, unrestricted fleet, total integer distance, seed 42.")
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
    st.markdown("Run a separate capacity scenario. Scenario results are kept separate from benchmark results.")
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
