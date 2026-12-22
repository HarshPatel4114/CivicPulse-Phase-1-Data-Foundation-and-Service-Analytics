"""Interactive CivicPulse service dashboard."""

from __future__ import annotations

from pathlib import Path

import duckdb
import streamlit as st

from dashboard_data import (
    DEFAULT_SNAPSHOT,
    daily_trend,
    filter_tickets,
    load_tickets,
    rank_categories,
    summarize,
)


@st.cache_data(show_spinner=False)
def cached_tickets(path: str, modified_ns: int):
    """Cache the snapshot until the file changes."""
    return load_tickets(Path(path))


def format_hours(value: float | None) -> str:
    return "—" if value is None else f"{value:,.1f} h"


def main() -> None:
    st.set_page_config(page_title="CivicPulse Service Analytics", layout="wide")
    st.title("CivicPulse Service Analytics")
    st.caption("Explore accepted service tickets by creation date, category and area.")

    if not DEFAULT_SNAPSHOT.is_file():
        st.error("Dashboard data is missing. Build the warehouse, then run `python export_dashboard_data.py`.")
        st.stop()

    try:
        tickets = cached_tickets(str(DEFAULT_SNAPSHOT), DEFAULT_SNAPSHOT.stat().st_mtime_ns)
    except (OSError, duckdb.Error, ValueError) as exc:
        st.error(f"Could not read the dashboard snapshot. Regenerate it and try again. {exc}")
        st.stop()

    if tickets.empty:
        st.info("The dashboard snapshot contains no tickets.")
        st.stop()

    first_date = tickets["created_date"].min().date()
    last_date = tickets["created_date"].max().date()
    st.sidebar.header("Filters")
    selected_dates = st.sidebar.date_input(
        "Created date",
        value=(first_date, last_date),
        min_value=first_date,
        max_value=last_date,
    )
    categories = st.sidebar.multiselect("Category", sorted(tickets["category"].unique().tolist()))
    areas = st.sidebar.multiselect("Area", sorted(tickets["area"].unique().tolist()))
    st.sidebar.caption("Leave category or area empty to include all values.")

    if len(selected_dates) != 2:
        st.info("Select both a start and an end date to view the dashboard.")
        st.stop()
    start, end = selected_dates
    selected = filter_tickets(tickets, start, end, categories, areas)
    if selected.empty:
        st.info("No tickets match these filters. Try a wider date range or fewer selections.")
        st.stop()

    values = summarize(selected)
    cards = st.columns(5)
    cards[0].metric("Ticket volume", f"{values['volume']:,}")
    cards[1].metric("Median close time", format_hours(values["median_hours"]))
    cards[2].metric("90th percentile", format_hours(values["p90_hours"]))
    cards[3].metric("Open backlog", f"{values['open_backlog']:,}")
    share = values["within_target_share"]
    cards[4].metric("Closed within target", "—" if share is None else f"{share:.1%}")
    st.caption("Backlog counts tickets currently marked OPEN in the selected creation period. Target share excludes closures without a valid target or duration.")

    st.subheader("Categories ranked by volume")
    st.dataframe(
        rank_categories(selected),
        hide_index=True,
        width="stretch",
        column_config={
            "rank": st.column_config.NumberColumn("Rank", format="%d"),
            "category": "Category",
            "volume": st.column_config.NumberColumn("Tickets", format="%d"),
            "median_hours": st.column_config.NumberColumn("Median close (h)", format="%.1f"),
            "p90_hours": st.column_config.NumberColumn("90th percentile (h)", format="%.1f"),
            "open_backlog": st.column_config.NumberColumn("Open backlog", format="%d"),
            "within_target_share": st.column_config.NumberColumn("Closed within target", format="percent"),
        },
    )

    st.subheader("Daily ticket trend")
    st.line_chart(
        daily_trend(selected, start, end),
        x="Date",
        y="Tickets created",
        width="stretch",
    )


if __name__ == "__main__":
    main()
