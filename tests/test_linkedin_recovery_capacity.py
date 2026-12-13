from copy import deepcopy
from datetime import datetime, timedelta, timezone

import pytest

from scripts.linkedin_recovery_capacity import assess


def evidence(hours=24, complete=360, remaining=120):
    end=datetime(2026,12,13,4,tzinfo=timezone.utc)
    diagnostic={"requested_cycle_id":73,"covered_through_at":(end-timedelta(hours=2)).isoformat(),
                "coverage_debt_count":0}
    baseline={"at":(end-timedelta(hours=hours)).isoformat(),"tasks":[{}]*(complete+remaining),
              "diagnostic":deepcopy(diagnostic)}
    snapshot={"at":end.isoformat(),"diagnostic":diagnostic,
              "states":[{"status":"complete","count":complete},{"status":"pending","count":remaining}]}
    demand={"discovery_demand_by_day":[{"observed_date":"2026-12-10","tasks":240},
                                      {"observed_date":"2026-12-11","tasks":9999}]}
    return baseline,snapshot,demand


def run(values):
    return assess(*values,demand_start="2026-12-10",demand_end="2026-12-11")


def test_fast_short_canary_is_not_sustained_catch_up_acceptance():
    report=run(evidence(hours=1))
    assert report["reference_arrivals_per_hour"]==10
    assert report["drain_rate_qualified"] is False


def test_positive_progress_below_incoming_demand_cannot_catch_up():
    report=run(evidence(complete=120))
    assert report["settlements_per_wall_clock_hour"]==5
    assert report["net_tasks_per_hour_against_reference"]==-5
    assert report["estimated_catch_up_hours_against_reference"] is None
    assert report["gap_free_recovery_qualified"] is False


def test_sustained_headroom_with_current_coverage_can_qualify():
    report=run(evidence())
    assert report["settlements_per_wall_clock_hour"]==15
    assert report["estimated_catch_up_hours_against_reference"]==24
    assert report["required_settlements_per_hour"]==12
    assert report["gap_free_recovery_qualified"] is True


def test_fast_drainage_cannot_hide_stale_coverage_debt_or_terminal_failure():
    values=evidence()
    values[1]["diagnostic"].update(covered_through_at="2026-12-05T06:09:41Z",coverage_debt_count=78)
    values[1]["states"][1]={"status":"failed_terminal","count":120}
    report=run(values)
    assert report["remaining_tasks"]==120
    assert report["drain_rate_qualified"] is False
    assert report["gap_free_recovery_qualified"] is False
    assert any("168-hour" in item for item in report["blockers"])


@pytest.mark.parametrize("change",["cycle","cohort","time"])
def test_incomparable_evidence_fails_closed(change):
    values=evidence()
    if change=="cycle": values[1]["diagnostic"]["requested_cycle_id"]=74
    elif change=="cohort": values[1]["states"][0]["count"]-=1
    else: values[1]["at"]=values[0]["at"]
    with pytest.raises(ValueError):
        run(values)
