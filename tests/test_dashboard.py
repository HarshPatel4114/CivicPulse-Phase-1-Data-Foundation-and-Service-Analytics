"""Checks for dashboard filtering, views and the Streamlit entry point."""

from datetime import date
from pathlib import Path

import duckdb
import pandas as pd
import pyarrow.ipc as ipc
import pytest
from streamlit.testing.v1 import AppTest

import dashboard_data


@pytest.fixture
def tickets():
    return pd.DataFrame(
        {
            "created_date": pd.to_datetime(["2026-01-01", "2026-01-01", "2026-01-03", "2026-01-03"]),
            "category": ["Internet", "Billing", "Internet", "Billing"],
            "area": ["North", "South", "North", "North"],
            "state": ["CLOSED", "OPEN", "RESOLVED", "OPEN"],
            "resolution_hours": [2.0, None, 4.0, None],
            "sla_target_hours": [2.0, 3.0, 3.0, None],
        }
    )


def test_filter_rank_and_daily_trend(tickets):
    selected = dashboard_data.filter_tickets(
        tickets, date(2026, 1, 1), date(2026, 1, 3), ["Internet"], ["North"]
    )
    ranked = dashboard_data.rank_categories(selected)
    assert ranked["category"].tolist() == ["Internet"]
    assert ranked["volume"].tolist() == [2]
    assert ranked["median_hours"].tolist() == [3.0]
    assert ranked["within_target_share"].tolist() == [0.5]
    trend = dashboard_data.daily_trend(selected, date(2026, 1, 1), date(2026, 1, 3))
    assert trend["Tickets created"].tolist() == [1, 0, 1]


def test_rank_ties_are_alphabetical(tickets):
    assert dashboard_data.rank_categories(tickets)["category"].tolist() == ["Billing", "Internet"]


def test_streamlit_filters_update_views(tickets, tmp_path, monkeypatch):
    snapshot = tmp_path / "tickets.parquet"
    with duckdb.connect() as connection:
        connection.register("tickets", tickets)
        connection.execute("COPY tickets TO ? (FORMAT PARQUET)", [str(snapshot)])
    monkeypatch.setattr(dashboard_data, "DEFAULT_SNAPSHOT", snapshot)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "dashboard.py")).run()
    assert not app.exception
    assert app.metric[0].value == "4"
    initial_chart = app.get("vega_lite_chart")[0].proto.datasets[0].data.data
    assert ipc.open_stream(initial_chart).read_all()["Tickets created"].to_pylist() == [2, 0, 2]
    app.multiselect[0].set_value(["Internet"])
    app.multiselect[1].set_value(["North"])
    app.date_input[0].set_value((date(2026, 1, 1), date(2026, 1, 1)))
    app.run()
    assert not app.exception
    assert app.metric[0].value == "1"
    assert app.dataframe[0].value["category"].tolist() == ["Internet"]
    assert app.dataframe[0].value["volume"].tolist() == [1]
    filtered_chart = app.get("vega_lite_chart")[0].proto.datasets[0].data.data
    assert ipc.open_stream(filtered_chart).read_all()["Tickets created"].to_pylist() == [1]

    app.multiselect[0].set_value(["Billing"]).run()
    assert not app.exception
    assert app.info[0].value.startswith("No tickets match")
    assert not app.dataframe
    assert not app.get("vega_lite_chart")
