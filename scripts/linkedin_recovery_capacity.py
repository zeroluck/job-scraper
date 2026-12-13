"""Qualify fixed-cohort drainage from retained read-only evidence, not green runs."""
import argparse
from datetime import date, datetime
import json
from pathlib import Path


def assess(baseline, snapshot, demand, *, demand_start, demand_end, target_hours=72, recovery_cap_hours=168):
    def timestamp(value):
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if result.tzinfo is None:
            raise ValueError("evidence timestamps must be timezone aware")
        return result
    start, end = date.fromisoformat(demand_start), date.fromisoformat(demand_end)
    if end <= start or target_hours <= 0 or recovery_cap_hours <= 0:
        raise ValueError("positive demand and catch-up windows required")
    initial = baseline["diagnostic"]
    diagnostic = snapshot["diagnostic"]
    if initial["requested_cycle_id"] != diagnostic["requested_cycle_id"]:
        raise ValueError("fixed-cohort cycle identity changed")
    elapsed = (timestamp(snapshot["at"]) - timestamp(baseline["at"])).total_seconds()/3600
    if elapsed <= 0:
        raise ValueError("snapshot must follow baseline")
    total = len(baseline["tasks"])
    counts = {}
    for row in snapshot["states"]:
        counts[row["status"]] = counts.get(row["status"], 0) + row["count"]
    if sum(counts.values()) != total:
        raise ValueError("fixed-cohort count changed; do not compare unrelated queues")
    settled = counts.get("complete", 0) + counts.get("terminal_unavailable", 0)
    remaining = total - settled
    incoming = sum(row["tasks"] for row in demand["discovery_demand_by_day"]
                   if start <= date.fromisoformat(row["observed_date"]) < end)
    demand_hours = (end-start).days*24
    arrival_rate = incoming/demand_hours
    rate = settled/elapsed
    net = rate-arrival_rate
    required_rate = max(arrival_rate*1.2, arrival_rate+remaining/target_hours)
    frontier = diagnostic.get("covered_through_at")
    coverage_age = ((timestamp(snapshot["at"])-timestamp(frontier)).total_seconds()/3600
                    if frontier else None)
    rate_qualified = (elapsed >= 24 and incoming > 0 and rate >= required_rate
                      and counts.get("failed_terminal", 0) == 0)
    coverage_qualified = (coverage_age is not None and coverage_age <= 36
                          and diagnostic.get("coverage_debt_count") == 0)
    blockers = []
    if elapsed < 24:
        blockers.append("fewer than 24 hours observed; short-run extrapolation is not sustained capacity")
    if incoming == 0:
        blockers.append("no incoming-work reference; an idle discovery stream cannot establish capacity")
    if net <= 0:
        blockers.append("measured settlement rate does not exceed reference incoming demand")
    elif rate < required_rate:
        blockers.append("insufficient headroom for the requested catch-up horizon")
    if counts.get("failed_terminal", 0):
        blockers.append("failed-terminal cohort work is unresolved, not drained")
    if coverage_age is None or coverage_age > 36:
        blockers.append("source coverage is not current")
    if coverage_age is not None and coverage_age+6 > recovery_cap_hours:
        blockers.append(f"continuation plus indexing overlap exceeds the {recovery_cap_hours}-hour recovery cap")
    if diagnostic.get("coverage_debt_count", 0):
        blockers.append("historical coverage debt remains unresolved")
    return {
        "at": snapshot["at"], "cycle_id": diagnostic["requested_cycle_id"],
        "cohort_tasks": total, "settled_tasks": settled, "remaining_tasks": remaining,
        "cohort_states": counts, "observation_hours": elapsed,
        "settlements_per_wall_clock_hour": rate,
        "reference_new_tasks": incoming, "reference_hours": demand_hours,
        "reference_arrivals_per_hour": arrival_rate,
        "net_tasks_per_hour_against_reference": net,
        "estimated_catch_up_hours_against_reference": remaining/net if net > 0 else None,
        "target_catch_up_hours": target_hours, "required_settlements_per_hour": required_rate,
        "covered_through_at": frontier, "coverage_age_hours": coverage_age,
        "recovery_cap_hours": recovery_cap_hours,
        "drain_rate_qualified": rate_qualified,
        "gap_free_recovery_qualified": rate_qualified and coverage_qualified,
        "blockers": blockers,
        "basis": "Fixed-cohort real settlements and wall-clock time; historical observed arrivals are a planning reference, not a forecast. Sparse current discovery understates demand. Declared guest-search coverage does not prove exhaustive source inventory.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--demand-receipt", type=Path, required=True)
    parser.add_argument("--demand-start", required=True)
    parser.add_argument("--demand-end", required=True, help="Exclusive UTC date")
    parser.add_argument("--target-hours", type=float, default=72)
    parser.add_argument("--recovery-cap-hours", type=int, default=168)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = assess(json.loads(args.baseline.read_text()), json.loads(args.snapshot.read_text()),
                    json.loads(args.demand_receipt.read_text()), demand_start=args.demand_start,
                    demand_end=args.demand_end, target_hours=args.target_hours,
                    recovery_cap_hours=args.recovery_cap_hours)
    text = json.dumps(report, indent=2)+"\n"
    if args.output:
        with args.output.open("x") as handle:
            handle.write(text)
    print(text, end="")
    return 0 if report["gap_free_recovery_qualified"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
