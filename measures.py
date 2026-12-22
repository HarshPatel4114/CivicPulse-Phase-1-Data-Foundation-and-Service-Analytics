"""CivicPulse service measures for a frame of accepted tickets."""

from __future__ import annotations

import pandas as pd


def _states(tickets: pd.DataFrame) -> pd.Series:
    return tickets["state"].astype("string").str.strip().str.upper()


def _closed_durations(tickets: pd.DataFrame) -> pd.Series:
    durations = pd.to_numeric(tickets["resolution_hours"], errors="coerce")
    valid = _states(tickets).isin(["CLOSED", "RESOLVED"])
    return durations[valid & durations.ge(0) & durations.lt(float("inf"))].dropna()


def volume(tickets: pd.DataFrame) -> int:
    """Count accepted tickets in the selected set."""
    return len(tickets)


def median_time_to_close(tickets: pd.DataFrame) -> float | None:
    """Return median closure time in hours for closed or resolved tickets."""
    durations = _closed_durations(tickets)
    return float(durations.median()) if not durations.empty else None


def p90_time_to_close(tickets: pd.DataFrame) -> float | None:
    """Return the linearly interpolated 90th percentile of closure hours."""
    durations = _closed_durations(tickets)
    return float(durations.quantile(0.9)) if not durations.empty else None


def open_backlog(tickets: pd.DataFrame) -> int:
    """Count tickets whose current state is OPEN in the selected set."""
    return int(_states(tickets).eq("OPEN").sum())


def share_closed_within_time_allowed(tickets: pd.DataFrame) -> float | None:
    """Return the fraction of eligible closures at or below their SLA target.

    Closed or resolved tickets without a valid duration or target are excluded.
    Return None when no tickets are eligible.
    """
    tickets = tickets.reset_index(drop=True)
    durations = _closed_durations(tickets)
    targets = pd.to_numeric(tickets.loc[durations.index, "sla_target_hours"], errors="coerce")
    eligible = targets.ge(0) & targets.lt(float("inf"))
    if not eligible.any():
        return None
    return float(durations[eligible].le(targets[eligible]).mean())
