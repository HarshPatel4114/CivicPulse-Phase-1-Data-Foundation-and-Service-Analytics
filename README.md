
# CivicPulse - Phase 1: Data Foundation and Service Analytics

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
python -m pip install -r requirements.txt
```

## Project Structure

### Folders

| Folder | Contents |
|---|---|
| `csv_files/` | Twelve monthly ticket CSV exports and `TB_tickets_targets.csv`, which contains issue-based home and business response-time targets. This input folder is ignored by Git. |
| `data/` | The source ZIP archive plus generated DuckDB databases. `civicpulse.duckdb` is used by the single-month loader; `civicpulse_warehouse.duckdb` contains the full warehouse. Database files are generated locally and ignored by Git. |
| `Docs/` | Client discovery material, including the list of questions for the client. |
| `src/loader/` | Python code for loading one monthly CSV into DuckDB. |
| `src/warehouse/` | Python code that builds the warehouse from all monthly CSVs and the targets file. |
| `tests/` | Existing checks for repeat loading and monthly-file loading behavior. |
| `.github/modernize/.runtime/agent-hooks/` | Repository automation helper scripts and telemetry hooks. |
| `.venv/` | Local Python virtual environment created during setup; it is not committed. |

### Root files

| File | Purpose |
|---|---|
| `run_pipeline.py` | One-command entry point for loading the earliest monthly CSV into `data/civicpulse.duckdb`. |
| `build_warehouse.py` | One-command entry point for building all warehouse tables. |
| `open_duckdb_uis.py` | Starts both DuckDB UI servers on ports 4213 and 4214 and opens them in a browser. |
| `design.md` | Documents the current ticket warehouse schema, source mappings, and data-quality rules. |
| `requirements.txt` | Python packages used by the project. |
| `Dockerfile` | Defines the container image and its default pipeline command. |
| `.dockerignore` | Lists files and folders excluded from Docker build context. |
| `.gitignore` | Lists local data, database, environment, and tool files excluded from Git. |
| `README.md` | Setup, pipeline, warehouse, UI, and project documentation. |

## Run Pipeline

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

### Week 3 - 2/4 Tasks Completed

- [X] Build fact, dimension and daily tables from documented SQL files stored in the repo ·
- [X] Agree the measure definitions with the client and record the three review figures with a reproducing query.
- [ ] Publish a Streamlit dashboard with date, category and area filters, a ranked table and trends by day 17.
- [X] Define volume, median and 90th percentile time to close, open backlog and share closed within the time allowed once each in one module.

**Status:** 
