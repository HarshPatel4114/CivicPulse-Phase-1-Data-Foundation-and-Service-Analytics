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

# Roles 

There are five roles in the project :
```
Loader : Harsh P. Patel
Checks  : Srushti Masal
Warehouse : Abhijit Sahoo
Measures  : Harsh P. Patel
Dashboard & Report :  Srushti Masal
```