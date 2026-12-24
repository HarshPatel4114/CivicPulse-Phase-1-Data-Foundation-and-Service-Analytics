from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

OUT_DIR = Path("report")
OUT_DIR.mkdir(exist_ok=True)

PARQUET_PATH = Path("data/dashboard_tickets.parquet")
if not PARQUET_PATH.exists():
    raise FileNotFoundError(f"Could not find {PARQUET_PATH}")

df = pd.read_parquet(PARQUET_PATH)
cols_lower = {c.lower(): c for c in df.columns}

def find_col(candidates):
    for name in candidates:
        if name in cols_lower:
            return cols_lower[name]
    return None

plt.rcParams.update({"figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False})

# Chart 1: Ticket status breakdown
state_col = find_col(["state", "status", "ticket_state", "ticket_status"])
if state_col:
    counts = df[state_col].astype(str).str.upper().value_counts()
    fig, ax = plt.subplots(figsize=(7, 4))
    counts.plot(kind="bar", color="#2563EB", ax=ax)
    ax.set_title("Ticket Status Breakdown (Dashboard Export)")
    ax.set_ylabel("Number of Tickets")
    ax.set_xlabel("")
    ax.tick_params(axis="x", rotation=20)
    for p in ax.patches:
        ax.annotate(
            f"{int(p.get_height()):,}",
            (p.get_x() + p.get_width() / 2, p.get_height()),
            ha="center",
            va="bottom",
            fontsize=8,
        )
    fig.tight_layout()
    fig.savefig(OUT_DIR / "chart_1_ticket_status.png")
    plt.close(fig)
    print("Saved report/chart_1_ticket_status.png")

# Chart 2: Resolution time distribution (hours)
res_col = find_col(["resolution_hours", "close_hours", "duration_hours"])
if res_col:
    hours = pd.to_numeric(df[res_col], errors="coerce").dropna()
    hours = hours[(hours >= 0) & (hours <= hours.quantile(0.95))]
    med = hours.median()
    p90 = hours.quantile(0.90)
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(hours, bins=30, color="#0D9488", edgecolor="white")
    ax.axvline(med, color="#DC2626", linestyle="--", label=f"Median: {med:.1f} h")
    ax.axvline(p90, color="#D97706", linestyle="--", label=f"p90 (trimmed): {p90:.1f} h")
    ax.set_title("Resolution Time Distribution (Up to 95th Percentile)")
    ax.set_xlabel("Resolution Time (hours)")
    ax.set_ylabel("Number of Tickets")
    ax.legend()
    fig.tight_layout()
    fig.savefig(OUT_DIR / "chart_2_resolution_time.png")
    plt.close(fig)
    print("Saved report/chart_2_resolution_time.png")

# Chart 3: Monthly ticket volume
date_col = find_col(["created_date", "created_at", "opened_at", "ticket_date", "date"])
if date_col:
    dates = pd.to_datetime(df[date_col], errors="coerce").dropna()
    monthly = dates.dt.to_period("M").value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(8, 4))
    monthly.index = monthly.index.astype(str)
    monthly.plot(kind="line", marker="o", color="#4F46E5", ax=ax)
    ax.set_title("Monthly Ticket Volume")
    ax.set_ylabel("Tickets Created")
    ax.set_xlabel("Month")
    ax.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "chart_3_monthly_volume.png")
    plt.close(fig)
    print("Saved report/chart_3_monthly_volume.png")

# Chart 4: Ticket volume by area / city
area_col = find_col(["area", "city", "location", "zone", "branch"])
if area_col:
    area_counts = df[area_col].astype(str).value_counts().head(10)
    fig, ax = plt.subplots(figsize=(7, 4))
    area_counts.sort_values().plot(kind="barh", color="#0284C7", ax=ax)
    ax.set_title("Top Areas by Ticket Volume")
    ax.set_xlabel("Number of Tickets")
    ax.set_ylabel("")
    fig.tight_layout()
    fig.savefig(OUT_DIR / "chart_4_area_volume.png")
    plt.close(fig)
    print("Saved report/chart_4_area_volume.png")

print("Done. Check report/ for generated PNG charts.")
