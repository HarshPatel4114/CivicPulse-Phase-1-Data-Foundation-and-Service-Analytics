
# CivicPulse - Phase 1: Data Foundation and Service Analytics

[Live deployment](https://civic-pulse-team10.vercel.app/)

## Requirements
- Python 3.11+
- Docker (optional)

## Setup

Clone the repository:

```bash
git clone https://github.com/HarshPatel4114/CivicPulse-Phase-1-Data-Foundation-and-Service-Analytics.git
cd CivicPulse-Phase-1-Data-Foundation-and-Service-Analytics
```

Create virtual environment:

```bash
python -m venv .venv
```

Activate on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements-dev.txt
```

## Project Structure

### Folders

| Folder | Contents |
|---|---|
| `csv_files/` | Monthly ticket CSV exports and `TB_tickets_targets.csv`, which contains issue-based home and business response-time targets. This input folder is ignored by Git. |
| `data/` | The source ZIP, local DuckDB databases and `dashboard_tickets.parquet`, the dashboard snapshot. The snapshot is included for hosting. DuckDB database files are ignored by Git. |
| `Docs/` | Client discovery material, including the list of questions for the client. |
| `src/loader/` | Python code for loading one monthly CSV into DuckDB. |
| `src/warehouse/` | Python code that builds the warehouse from all monthly CSVs and the targets file. |
| `sql/` | SQL models and queries for ticket tables, daily counts and review figures. |
| `tests/` | Checks for loading, warehouse validation, service measures, dashboard filters and charts, snapshot export and the ASGI entry point. |
| `report/` | Client findings, report PDF and generated service analytics charts. |
| `.github/modernize/.runtime/agent-hooks/` | Repository automation helper scripts and telemetry hooks. |
| `.venv/` | Local Python virtual environment created during setup; it is not committed. |

### Root files

| File | Purpose |
|---|---|
| `app.py` | Streamlit ASGI entry point for local use and Python hosting. |
| `dashboard.py` | Dashboard interface with filters, summary cards, ranked table and daily chart. |
| `dashboard_data.py` | Loads and filters the snapshot and prepares the dashboard views. |
| `measures.py` | Shared definitions for the five service measures. |
| `export_dashboard_data.py` | Exports the dashboard snapshot from the local warehouse. |
| `generate_report_charts.py` | Generates four PNG charts from the dashboard snapshot. |
| `run_pipeline.py` | One-command entry point for loading the earliest monthly CSV into `data/civicpulse.duckdb`. |
| `build_warehouse.py` | One-command entry point for building all warehouse tables. |
| `open_duckdb_uis.py` | Starts both DuckDB UI servers on ports 4213 and 4214 and opens them in a browser. |
| `design.md` | Documents the current ticket warehouse schema, source mappings, and data-quality rules. |
| `requirements.txt` | Python packages needed to run the dashboard and warehouse tools. |
| `requirements-dev.txt` | Additional packages for development and testing. |
| `Dockerfile` | Defines the container image and its default pipeline command. |
| `.dockerignore` | Lists files and folders excluded from Docker build context. |
| `.gitignore` | Lists local data, database, environment, and tool files excluded from Git. |
| `.vercelignore` | Excludes local inputs, databases and development files from Vercel uploads. |
| `README.md` | Setup, pipeline, warehouse, UI, and project documentation. |

## Architecture diagram

The diagram illustrates the monthly ingestion path, warehouse and snapshot
components, and Streamlit service dashboard. See [Architecture.png](report/Architecture.png).

![CivicPulse architecture](report/Architecture.png)

## Run Pipeline

**Current note:** `run_pipeline.py` contains unresolved merge markers. Resolve the merge before using this entry point. The full warehouse and dashboard steps below use separate entry points.

```bash
python run_pipeline.py
```

By default, this loads the earliest monthly CSV in `csv_files/` into
`data/civicpulse.duckdb` and adds a row to `run_log`. To choose a file or
database explicitly:

```bash
python run_pipeline.py --input csv_files/TB_tickets_2025_11.csv --database data/civicpulse.duckdb
```

## Build the Full Warehouse

Build all warehouse tables from the twelve monthly CSVs and the SLA target
file:

```bash
python build_warehouse.py
```

The default output is `data/civicpulse_warehouse.duckdb`. To use another
database file or input directory, pass `--database` or `--input-dir`.
See `design.md` for the source mappings, validation rules, and table grains.

## Streamlit dashboard

### Run locally

Complete the setup above, then run this from the repository root in PowerShell
without activating the virtual environment.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

If the virtual environment is already active, use

```powershell
python -m streamlit run app.py
```

Open the address printed in the terminal, usually [http://localhost:8501](http://localhost:8501).
Keep the terminal open while using the dashboard. Press `Ctrl+C` to stop it.

### Use the dashboard

1. In the sidebar, select a start and end **Created date**. Both dates are included.
2. Select one or more **Category** and **Area** values. Leave either selection empty to include all values for that filter.
3. Review the five summary cards. The category table ranks matching tickets by volume, and the daily chart shows tickets created each day.
4. Change any filter to update the cards, table and chart. If no tickets match, broaden the date range or remove selections.

The chart includes days with zero matching tickets. The table breaks volume ties
alphabetically by category. The five measures come from `measures.py`.

### Refresh the data

The dashboard reads `data/dashboard_tickets.parquet`. After rebuilding the
warehouse with `python build_warehouse.py`, refresh the snapshot with

```powershell
python export_dashboard_data.py
```

The snapshot contains one row per accepted ticket with creation date, category,
area, state, resolution hours and SLA target hours. It omits ticket IDs and
customer fields. Review this row-level data before publishing it. Include the
snapshot in the repository used for hosting.

Close times use valid durations for CLOSED and RESOLVED tickets. The 90th
percentile uses linear interpolation. Backlog counts tickets currently marked
OPEN within the selected creation period. The within-target share includes only
closures with a valid duration and target, and counts equality as within target.

### Hosting

`app.py` exposes a Streamlit ASGI application for Python hosting. Vercel supports
Python ASGI applications and WebSockets with Fluid compute. WebSocket connections
are subject to function duration limits. This deployment has not been verified
on Vercel. After importing the repository, use the Python entry point `app.py`
and confirm that the snapshot is included. Test the filters and chart from a
separate browser after deployment. See [Vercel's Python runtime](https://vercel.com/docs/functions/runtimes/python)
and [WebSocket limits](https://vercel.com/docs/functions/websockets).
Alternatively, [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy)
can deploy the app directly.

### Dashboard checks

```powershell
python -m pytest tests/test_measures.py tests/test_dashboard.py tests/test_dashboard_export.py tests/test_asgi.py -q
```

## Client findings report and charts

The Week 4 deliverables are in `report/`.

- [Client findings](report/findings.md) summarizes ticket volume, resolution time, backlog and SLA performance, with reporting caveats and recommendations.
- [CivicPulse report PDF](report/CIVICPULSE%20Report.pdf) provides the formatted report.
- [Measure review notes](Docs/review_figures.md) and [review SQL](sql/review_figures.sql) document the review figures and queries.

The chart generator reads `data/dashboard_tickets.parquet` and writes these images.

| Chart | Output |
|---|---|
| Ticket status breakdown | [chart_1_ticket_status.png](report/chart_1_ticket_status.png) |
| Resolution time distribution | [chart_2_resolution_time.png](report/chart_2_resolution_time.png) |
| Monthly ticket volume | [chart_3_monthly_volume.png](report/chart_3_monthly_volume.png) |
| Top areas by ticket volume | [chart_4_area_volume.png](report/chart_4_area_volume.png) |

To regenerate the charts from the repository root, install the chart and Parquet
dependencies in the active environment, then run the generator.

```powershell
python -m pip install matplotlib pyarrow
python generate_report_charts.py
```

The resolution histogram trims durations above the 95th percentile. Its
median and p90 labels describe the trimmed data. Use the dashboard measures
for full-distribution close-time statistics. The within-target share applies
to completed tickets with a valid duration and matching SLA target.

The report and review notes include earlier raw-ingest figures. Reconcile them
with the intended warehouse and current snapshot before reusing them for a
new reporting period.

## Open Both DuckDB UIs

After both database files have been created, run:

```bash
python open_duckdb_uis.py
```

This starts the monthly-load database UI at `http://localhost:4213` and the
full-warehouse database UI at `http://localhost:4214`, then opens both pages
in your browser. Keep the terminal open while using them; press `Ctrl+C` in
that terminal to stop both UI servers.

## Docker

Build:

```bash
docker build -t civicpulse .
```

Run:

```bash
docker run --rm civicpulse
```

## Project Roles

| Role | Assigned Member |
|---|---|
| Loader | Harsh P. Patel |
| Checks | Srushti Masal |
| Warehouse | Harsh P. Patel |
| Measures | Harsh P. Patel |
| Dashboard & Report | Srushti Masal |

## Weekly Task Completion

### Week 1 - 4/4 Tasks Completed


- [X] Create a GitHub repo with Python 3.11+ environment, Docker file and one-command pipeline stub
- [X] Read the client's Business Requirements Document and send the first list of questions to the client contact by day 3
- [X] Agree the team split of five roles: loader, checks, warehouse, measures, dashboard and report
- [X] Get the design document approved by day 7, covering DuckDB tables and the row-check reason codes

**Status:** All tasks completed successfully.

### Week 2 - 4/4 Tasks Completed

- [X] Load one monthly file end to end by day 9 with a run log entry recording rows read, loaded and set aside
- [X] Set aside failing rows with a reason code in a rejects table, never dropping or correcting them
- [X] Confirm loading the same month twice leaves row counts unchanged, using a repeat-load test
- [X] Load all twelve monthly files in any order by day 13 with no duplicate rows

**Status:** All 4 tasks completed successfully.

### Week 3 - 4/4 Tasks Completed

- [X] Build fact, dimension and daily tables from documented SQL files stored in the repo ·
- [X] Agree the measure definitions with the client and record the three review figures with a reproducing query.
- [X] Publish a Streamlit dashboard with date, category and area filters, a ranked table and trends by day 17.
- [X] Define volume, median and 90th percentile time to close, open backlog and share closed within the time allowed once each in one module.

**Status:** All 4 tasks completed successfully.
