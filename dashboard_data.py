"""Load, filter and organize ticket data for the Streamlit dashboard."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import duckdb
import pandas as pd

import measures

DEFAULT_SNAPSHOT = Path(__file__).resolve().parent / "data" / "dashboard_tickets.parquet"


def load_tickets(snapshot: Path) -> pd.DataFrame:
    """Load the dashboard snapshot into a frame with normalized dates."""
    if not snapshot.is_file():
        raise FileNotFoundError(f"Dashboard snapshot not found: {snapshot}")
    with duckdb.connect() as connection:
        tickets = connection.execute(
            "SELECT created_date, category, area, state, resolution_hours, "
            "sla_target_hours FROM read_parquet(?)",
            [str(snapshot)],
        ).df()
    tickets["created_date"] = pd.to_datetime(tickets["created_date"]).dt.normalize()
    return tickets


def filter_tickets(
    tickets: pd.DataFrame,
    start: date,
    end: date,
    categories: list[str],
    areas: list[str],
) -> pd.DataFrame:
    """Filter by inclusive creation dates and optional category and area lists."""
    mask = tickets["created_date"].between(pd.Timestamp(start), pd.Timestamp(end))
    if categories:
        mask &= tickets["category"].isin(categories)
    if areas:
        mask &= tickets["area"].isin(areas)
    return tickets.loc[mask]


def summarize(tickets: pd.DataFrame) -> dict[str, int | float | None]:
    """Collect the shared service measures for a selected set of tickets."""
    return {
        "volume": measures.volume(tickets),
        "median_hours": measures.median_time_to_close(tickets),
        "p90_hours": measures.p90_time_to_close(tickets),
        "open_backlog": measures.open_backlog(tickets),
        "within_target_share": measures.share_closed_within_time_allowed(tickets),
    }


def rank_categories(tickets: pd.DataFrame) -> pd.DataFrame:
    """Rank categories by ticket volume, breaking ties by category name."""
    rows = [
        {"category": category, **summarize(group)}
        for category, group in tickets.groupby("category", sort=True)
    ]
    columns = ["category", "volume", "median_hours", "p90_hours", "open_backlog", "within_target_share"]
    ranked = pd.DataFrame(rows, columns=columns).sort_values(
        ["volume", "category"], ascending=[False, True], ignore_index=True
    )
    ranked.insert(0, "rank", range(1, len(ranked) + 1))
    return ranked


def daily_trend(tickets: pd.DataFrame, start: date, end: date) -> pd.DataFrame:
    """Return daily ticket volume, including days with no matching tickets."""
    counts = {
        day: measures.volume(group)
        for day, group in tickets.groupby("created_date", sort=True)
    }
    days = pd.date_range(start, end, freq="D", name="Date")
    return pd.Series(counts, dtype="int64", name="Tickets created").reindex(
        days, fill_value=0
    ).rename_axis("Date").reset_index()
