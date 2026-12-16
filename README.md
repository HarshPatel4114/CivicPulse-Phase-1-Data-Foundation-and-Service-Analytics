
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

- [x] Create a GitHub repo with Python 3.11+ environment, Docker file and one-command pipeline stub
- [x] Read the client's Business Requirements Document and send the first list of questions to the client contact by day 3
- [x] Agree the team split of five roles: loader, checks, warehouse, measures, dashboard and report
- [x] Get the design document approved by day 7, covering DuckDB tables and the row-check reason codes

**Status:** All tasks completed successfully.

### Week 2 - 3/4 Tasks Completed

- [X] Load one monthly file end to end by day 9 with a run log entry recording rows read, loaded and set aside
- [ ] Set aside failing rows with a reason code in a rejects table, never dropping or correcting them
- [X] Confirm loading the same month twice leaves row counts unchanged, using a repeat-load test
- [X] Load all twelve monthly files in any order by day 13 with no duplicate rows

**Status:** 3 tasks completed; 1 task remaining.
