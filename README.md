# CVRP Decision-Support System

A Streamlit application and importable/CLI solver for the classical single-depot capacitated vehicle routing problem (CVRP).

## Run locally

The project targets Python 3.13, which is also supported by Streamlit Community Cloud.

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

Upload a compatible standard `.vrp` file in the browser. The app reads node IDs, depot, coordinates, demands, and capacity from that file. It processes the upload in memory within the Streamlit session and does not write the upload to disk, log its contents, or send it to another service.

## Benchmark defaults

The benchmark mode uses the original input capacity, homogeneous vehicles, unrestricted fleet size, total integer distance, no optional constraints, and random seed 42. Every EUC_2D edge is rounded as `floor(sqrt(dx² + dy²) + 0.5)` before summation. The complete optimization run, including distance-matrix construction, is limited to 30 seconds. The app independently validates coverage, route endpoints, capacity, and objective distance after optimization.

The solver is implemented in this project: a parallel Clarke-Wright savings construction followed by 2-opt, relocate, and swap improvements. It does not use a routing solver or optimization service. Scenario mode changes vehicle capacity and reports results separately from benchmark mode.

## Command-line and importable solver

Run the same solver defaults without a browser:

```bash
.venv/bin/python cli.py path/to/instance.vrp
.venv/bin/python cli.py path/to/instance.vrp --json
```

The CLI returns complete depot-delimited routes, route loads and distances, independently validated feasibility, elapsed optimization time, and the time the best feasible solution was found. `run_file` in `cli.py` is also importable. `--capacity` is an optional separate scenario; omit it for the benchmark.

## Deploy on Streamlit Community Cloud

Create a public app from this public repository, branch `main`, entry point `app.py`, and choose Python 3.13 in Advanced settings. The app has no dependency on local instance files; supplied benchmark datasets and `NOTE.md` are intentionally excluded from Git.
