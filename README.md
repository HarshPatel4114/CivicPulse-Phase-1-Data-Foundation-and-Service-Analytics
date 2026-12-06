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

## Docker

Build:

```bash
docker build -t civicpulse .
```

Run:

```bash
docker run --rm civicpulse
```
