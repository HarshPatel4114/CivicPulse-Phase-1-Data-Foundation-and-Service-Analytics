"""Hand-calculated checks for the five shared service measures."""

import pandas as pd
import pytest

import measures


@pytest.fixture
def tickets():
    return pd.DataFrame(
        {
            "state": ["CLOSED", "resolved", "CLOSED", "CLOSED", "OPEN", "AWAITING CUSTOMER", "CLOSED"],
            "resolution_hours": [2, 4, 8, 10, None, None, -1],
            "sla_target_hours": [2, 3, None, 10, 5, 5, 5],
        }
    )


def test_volume(tickets):
    assert measures.volume(tickets) == 7


def test_median_time_to_close(tickets):
    assert measures.median_time_to_close(tickets) == 6


def test_p90_time_to_close(tickets):
    assert measures.p90_time_to_close(tickets) == pytest.approx(9.4)


def test_open_backlog(tickets):
    assert measures.open_backlog(tickets) == 1


def test_share_closed_within_time_allowed(tickets):
    assert measures.share_closed_within_time_allowed(tickets) == pytest.approx(2 / 3)


def test_no_eligible_closures(tickets):
    selected = tickets[tickets["state"].isin(["OPEN", "AWAITING CUSTOMER"])]
    assert measures.median_time_to_close(selected) is None
    assert measures.p90_time_to_close(selected) is None
    assert measures.share_closed_within_time_allowed(selected) is None
