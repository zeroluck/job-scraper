"""Bounded exact-cycle continuation via existing serialized GitHub workflows.

Pins a reviewed branch/SHA and one sealed cycle. Never creates discovery cycles,
changes policies/counters, accepts debt, installs a service, or finalizes publication.
"""
import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.parse import quote
import re
import signal
import io
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

REPO = "zeroluck/job-scraper"


class RecoveryBlocked(RuntimeError):
    pass


def decision(state, cycle_id, sequence, revision, now):
    if state["configuration_revision"] != revision:
        raise RecoveryBlocked("configuration revision changed")
    diagnostic = state["diagnostic"]
    if diagnostic["leased_tasks"]:
        raise RecoveryBlocked("a detail lease remains without a completed workflow readback")
    classification = diagnostic["classification"]
    if classification["failed"]:
        raise RecoveryBlocked("classification failures require review; no automatic overrides")
    if classification["processing"]:
        cutoff = now - timedelta(minutes=30)
        claimed_at = classification.get("oldest_claim_at")
        if claimed_at and datetime.fromisoformat(claimed_at.replace("Z", "+00:00")) < cutoff:
            return "classify", 0
        raise RecoveryBlocked("active classification claim remains without a running workflow")
    if classification["pending"]:
        return "classify", 0
    if state["eligible_total"] == 0 and diagnostic["search_status"] == "sealed":
        if diagnostic["requirement_count"]:
            raise RecoveryBlocked("unsatisfied requirements remain without eligible detail work")
        return "complete", 0
    selected = state["selected"] or {}
    if (selected.get("cycle_id"), selected.get("discovery_sequence")) != (cycle_id, sequence) or selected.get("search_status") not in {"running","sealed"}:
        raise RecoveryBlocked("selected running/sealed cycle identity changed")
    policy = diagnostic["source_policy"]
    if policy["circuit_state"] != "closed":
        raise RecoveryBlocked("source challenge circuit is open")
    cooldown = policy.get("cooldown_until")
    if cooldown and cooldown != "-infinity":
        wait = (datetime.fromisoformat(cooldown.replace("Z", "+00:00")) - now).total_seconds()
        if wait > 0:
            return "wait", min(wait, 60)
    if diagnostic["actionable_tasks"] == 0 and selected["search_status"] == "sealed":
        return "wait", 30
    return "source", 0


def native_state(cycle_id):
    if os.getenv("LINKEDIN_RECOVERY_STATE_BACKEND") == "data_api":
        return api_state(cycle_id)
    sql = f"""BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SET LOCAL statement_timeout='30s'; SET LOCAL lock_timeout='3s';
DO $$ BEGIN IF current_database()<>'jobs'
 OR (SELECT oid FROM pg_database WHERE datname=current_database())<>299919
 OR (SELECT system_identifier::text FROM pg_control_system())<>'7701229561420400865'
 THEN RAISE EXCEPTION 'Native identity rejected'; END IF; END $$;
SELECT json_build_object('at',clock_timestamp(),
 'configuration_revision',public.get_scraper_configuration()->'revision',
 'selected',(SELECT jsonb_build_object('cycle_id',v->'cycle_id','discovery_sequence',v->'discovery_sequence','search_status',v->'search_status') FROM (SELECT public.get_resumable_linkedin_discovery_cycle(false) v)s WHERE v IS NOT NULL),
 'eligible_total',(SELECT count(*) FROM public.linkedin_discovery_tasks WHERE status IN ('pending','failed_retryable') AND attempt_count<max_attempts),
 'page_count',(SELECT count(*) FROM public.linkedin_ingestion_pages p JOIN public.linkedin_discovery_cycle_scopes s USING(ingestion_run_id) WHERE s.discovery_cycle_id={cycle_id}),
 'diagnostic',public.linkedin_publication_diagnostics({cycle_id})); ROLLBACK;"""
    result = subprocess.run(["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", "proxmox",
        "pct exec 337 -- runuser -u postgres -- psql -XqAt -v ON_ERROR_STOP=1 -d jobs"],
        input=sql, text=True, capture_output=True, timeout=90)
    if result.returncode:
        raise RecoveryBlocked(f"native readback failed (exit {result.returncode}); no dispatch")
    return json.loads(result.stdout)


def api_state(cycle_id):
    """Runner read-only state; no SSH/admin credentials or mutating state RPCs."""
    from data_client import create_data_client
    db = create_data_client()
    db.options.headers["Prefer"] = "tx=rollback"
    configuration = db.rpc("get_scraper_configuration", get=True).execute().data
    selected = db.rpc("get_resumable_linkedin_discovery_cycle", {"p_partial": False}, get=True).execute().data
    diagnostic = db.rpc("linkedin_publication_diagnostics", {"p_cycle_id": cycle_id}, get=True).execute().data
    eligible = 0
    offset = 0
    while True:
        tasks = (db.table("linkedin_discovery_tasks").select("id,attempt_count,max_attempts")
                 .in_("status", ["pending", "failed_retryable"]).order("id")
                 .range(offset, offset+499).execute().data)
        eligible += sum(t["attempt_count"] < t["max_attempts"] for t in tasks)
        if len(tasks) < 500:
            break
        offset += 500
    if diagnostic.get("requested_cycle_id") != cycle_id:
        raise RecoveryBlocked("API diagnostic cycle identity changed")
    if selected and selected.get("cycle_id") != cycle_id:
        raise RecoveryBlocked("API selector changed; no dispatch")
    return {"at": datetime.now(timezone.utc).isoformat(),
            "configuration_revision": configuration["revision"],
            "selected": ({key: selected[key] for key in ("cycle_id", "discovery_sequence", "search_status")}
                         if selected else None),
            "eligible_total": eligible,
            "page_count": sum(s["committed_page_count"] for s in selected["scopes"]) if selected else 0,
            "scope_windows": [{key:s.get(key) for key in (
                "scope_key", "source_window_earliest_at", "source_window_latest_at", "status",
                "expired_window_earliest_at", "expired_window_latest_at", "truncated_window_earliest_at",
                "truncated_window_latest_at", "committed_page_count")} for s in selected["scopes"]] if selected else [],
            "diagnostic": diagnostic}


def gh(*args, binary=False):
    # Only these GET operations are replay-safe. In particular, never retry a
    # dispatch whose response may have been lost after GitHub accepted it.
    read_only = args[:2] in {("run", "list"), ("run", "view")} or (
        args[0] == "api" and len(args) == 2
    )
    operation = " ".join(args[:2]) if args[0] != "api" else "api GET"
    for attempt in range(3 if read_only else 1):
        try:
            result = subprocess.run(["gh", *args], text=not binary, capture_output=True, timeout=60)
        except subprocess.TimeoutExpired:
            reason = "timeout"
            transient = True
        else:
            if result.returncode == 0:
                return result.stdout
            # Classify, rather than persist arbitrary stderr containing tokens,
            # URLs, headers or request data.
            stderr = result.stderr.decode("utf-8", errors="replace") if isinstance(result.stderr, bytes) else result.stderr
            transient = bool(re.search(
                r"HTTP (?:429|5\d\d)|timed? out|timeout|connection reset|unexpected EOF|"
                r"temporary failure|could not resolve|network is unreachable|secondary rate limit",
                stderr, re.IGNORECASE,
            ))
            status = re.search(r"HTTP ([1-5]\d\d)", stderr)
            reason = (f"HTTP {status[1]} (exit {result.returncode})" if status
                      else "transient transport error" if transient else f"exit {result.returncode}")
        if not read_only or not transient or attempt == 2:
            raise RecoveryBlocked(f"GitHub {operation} failed ({reason}); existing run identity retained; reconcile before dispatch")
        time.sleep((2, 5)[attempt])


def busy():
    supervisor = os.getenv("LINKEDIN_SUPERVISOR_RUN_ID")
    for status in ("in_progress", "queued"):
        runs = json.loads(gh("run", "list", "--repo", REPO, "--status", status,
            "--limit", "100", "--json", "databaseId,workflowName,headSha"))
        if any(str(run["databaseId"]) != supervisor for run in runs):
            return True
    return False


def save(path, value):
    if path.name == "status.json":
        value = {**value, "updated_at": datetime.now(timezone.utc).isoformat()}
    pending = path.with_suffix(".pending")
    pending.write_text(json.dumps(value, indent=2) + "\n")
    pending.replace(path)


def dispatch(action, args):
    sha = json.loads(gh("api", f"repos/{REPO}/commits/{quote(args.ref, safe='')}"))["sha"]
    if sha != args.sha:
        raise RecoveryBlocked("reviewed release reference changed")
    if action == "source":
        workflow = "scrape_jobs.yml"
        inputs = {"lookback_hours":48,"archetype":"","reset_linkedin_circuit":"false",
                  "resume_cycle_id":args.cycle_id,"resume_sequence":args.sequence,"source_attempt_limit":50}
    else:
        workflow = "freehire_compat.yml"
        inputs = {"limit": 100, "apply": "true", "drain_backlog": "false",
                  "replacement_backfill": "false", "request_budget": 10, "max_durable_attempts": 6}
    output = gh("workflow", "run", workflow, "--repo", REPO, "--ref", args.ref,
                *[part for key, value in inputs.items() for part in ("-f", f"{key}={value}")])
    match = re.search(r"/actions/runs/(\d+)", output)
    if not match:
        raise RecoveryBlocked("dispatch identity uncertain; do not dispatch a duplicate")
    return match[1]


def wait_run(run_id, args, on_poll=None):
    started = time.monotonic()
    while time.monotonic() - started < 5400:
        run = json.loads(gh("run", "view", run_id, "--repo", REPO, "--json", "headSha,status,conclusion,url"))
        if run["headSha"] != args.sha:
            raise RecoveryBlocked("workflow did not use the reviewed SHA")
        if on_poll:
            on_poll(run)
        if run["status"] == "completed":
            return run
        time.sleep(30)
    raise RecoveryBlocked("workflow completion deadline exceeded; existing workflow remains bounded by its own limits")


def qualified_source_backoff(run_id, args, after):
    """Only a typed source failure with healthy downstream jobs may be retried."""
    decision(after, args.cycle_id, args.sequence, args.configuration_revision, datetime.now(timezone.utc))
    jobs = json.loads(gh("run", "view", run_id, "--repo", REPO, "--json", "jobs"))["jobs"]
    expected = {"scrape": "failure", "freehire_compat": "success",
                "publication_gate": "failure", "gate_watchdog": "success"}
    if {j["name"]: j["conclusion"] for j in jobs} != expected:
        return False
    scrape = next(j for j in jobs if j["name"] == "scrape")
    if [s["name"] for s in scrape["steps"] if s["conclusion"] == "failure"] != ["Run scraper script"]:
        return False
    artifacts = json.loads(gh("api", f"repos/{REPO}/actions/runs/{run_id}/artifacts"))["artifacts"]
    matches = [a for a in artifacts if a["name"] == "linkedin-source-execution" and not a["expired"]]
    if len(matches) != 1 or matches[0]["size_in_bytes"] > 8192:
        return False
    archive = gh("api", f"repos/{REPO}/actions/artifacts/{matches[0]['id']}/zip", binary=True)
    with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
        if zipped.namelist() != ["receipt.json"] or zipped.getinfo("receipt.json").file_size > 4096:
            return False
        receipt = json.loads(zipped.read("receipt.json"))
    return receipt == {"format": "linkedin-execution-v1", "run_id": str(run_id), "sha": args.sha,
        "cycle_id": str(args.cycle_id), "sequence": str(args.sequence), "outcome": "rate_limited",
        "step_outcome": "failure", "source_retry_exhausted": True}


def run(args):
    folder = Path(args.evidence_dir).resolve()
    folder.mkdir(parents=True, exist_ok=True)
    if args.dry_run:
        state = native_state(args.cycle_id)
        action, seconds = decision(state, args.cycle_id, args.sequence, args.configuration_revision, datetime.now(timezone.utc))
        print(json.dumps({"action": action, "wait_seconds": seconds, "state": state}, indent=2))
        return
    previous = None
    if getattr(args, "resume", False):
        previous = json.loads((folder / "status.json").read_text())
        for key in ("cycle_id", "sequence", "configuration_revision", "ref", "sha", "max_runs"):
            if previous.get(key) != getattr(args, key):
                raise RecoveryBlocked(f"resume {key} changed or missing")
        if not previous.get("deadline_at"):
            raise RecoveryBlocked("legacy record lacks a durable deadline; reconcile manually")
        if previous.get("retry_source_rate_limits", False) != getattr(args, "retry_source_rate_limits", False):
            raise RecoveryBlocked("resume source retry authority changed")
        if previous.get("dispatch_pending") and not previous.get("active_run_id"):
            raise RecoveryBlocked("dispatch identity uncertain; reconcile manually, never redispatch")
        if previous.get("no_progress", 0) >= 3 or (
            previous["runs"] and previous["runs"][-1]["conclusion"] != "success"
            and not previous["runs"][-1].get("qualified_source_backoff")
            and not previous.get("active_run_id")
        ):
            raise RecoveryBlocked("previous workflow/progress failure requires review; no automatic resume")
        # Validate before taking the lock or touching an existing receipt.
        datetime.fromisoformat(previous["deadline_at"])
    elif (folder / "status.json").exists():
        raise RecoveryBlocked("evidence directory already has a controller record; use --resume")
    lock = folder / "controller.lock"
    if getattr(args, "resume", False) and lock.exists():
        try:
            os.kill(int(lock.read_text()), 0)
        except ProcessLookupError:
            lock.unlink()
        else:
            raise RecoveryBlocked("controller lock has a live owner; no second controller")
    with lock.open("x") as handle:
        handle.write(str(os.getpid()))
    record = {"pid": os.getpid(), "started_at": datetime.now(timezone.utc).isoformat(),
               "cycle_id": args.cycle_id, "sequence": args.sequence, "ref": args.ref,
               "sha": args.sha, "configuration_revision": args.configuration_revision,
               "source_runs": 0, "classification_runs": 0, "runs": [], "status": "running",
               "deadline_at": (datetime.now(timezone.utc) + timedelta(hours=args.hours)).isoformat(),
               "max_runs": args.max_runs, "no_progress": 0}
    record.update(retry_source_rate_limits=getattr(args, "retry_source_rate_limits", False), source_failures=0)
    try:
        if previous is not None:
            record = previous
            record.update(pid=os.getpid(), status="running")
        deadline = datetime.fromisoformat(record["deadline_at"])
        while datetime.now(timezone.utc) < deadline:
            save(folder / "status.json", record)
            if record.get("active_run_id"):
                # Reconcile our own worker before busy(), which includes it.
                run_id = record["active_run_id"]
                action = record["dispatch_pending"]["action"]
                index = record["dispatch_pending"]["index"]
                state = json.loads((folder / f"{index:03d}-before.json").read_text())
            else:
                if busy():
                    time.sleep(60)
                    continue
                state = native_state(args.cycle_id)
                record["latest_state"] = state
                action, seconds = decision(state, args.cycle_id, args.sequence, args.configuration_revision, datetime.now(timezone.utc))
                not_before = record.get("retry_not_before")
                if action == "source" and not_before:
                    delay = (datetime.fromisoformat(not_before) - datetime.now(timezone.utc)).total_seconds()
                    if delay > 0:
                        action, seconds = "wait", min(60, delay)
                record["next_action"] = action
                if action == "complete":
                    record["status"] = "discovered_cohort_complete_publication_contract_unchanged"
                    return
                if action == "wait":
                    time.sleep(max(1, seconds))
                    continue
                counter = "source_runs" if action == "source" else "classification_runs"
                if record[counter] >= args.max_runs:
                    raise RecoveryBlocked(f"bounded {counter} ceiling reached")
                index = len(record["runs"]) + 1
                save(folder / f"{index:03d}-before.json", state)
                record["last_operation"] = f"dispatch_{action}"
                record["dispatch_pending"] = {"action": action, "index": index}
                save(folder / "status.json", record)
                run_id = dispatch(action, args)
                record[counter] += 1
                record["active_run_id"] = run_id
                save(folder / "status.json", record)
            def heartbeat(view):
                record["workflow_status"] = view
                save(folder / "status.json", record)
            result = wait_run(run_id, args, on_poll=heartbeat)
            after = native_state(args.cycle_id)
            save(folder / f"{index:03d}-after.json", after)
            record["runs"].append({"action": action, "run_id": run_id, **result})
            record["latest_state"] = after
            record.pop("active_run_id", None)
            record.pop("dispatch_pending", None)
            record["last_operation"] = "workflow_reconciled"
            save(folder / "status.json", record)
            if result["conclusion"] != "success":
                if (action != "source" or not record["retry_source_rate_limits"]
                        or record["source_failures"] >= 2 or not qualified_source_backoff(run_id, args, after)):
                    raise RecoveryBlocked(f"workflow {run_id} failed; persisted readback retained; no blind retry")
                record["source_failures"] += 1
                record["runs"][-1]["qualified_source_backoff"] = True
                record["retry_not_before"] = (datetime.now(timezone.utc)+timedelta(minutes=30)).isoformat()
                print(f"Source retry exhaustion verified for run {run_id}; bounded 30-minute backoff; failure remains recorded", flush=True)
            if action == "source":
                progressed=(after["page_count"]>state["page_count"] or after["diagnostic"]["requirement_count"]<state["diagnostic"]["requirement_count"])
                record["no_progress"] = 0 if progressed else record["no_progress"]+1
                if record["no_progress"] >= 3:
                    raise RecoveryBlocked("three source invocations without cohort progress")
            elif after["diagnostic"]["classification"]["pending"] >= state["diagnostic"]["classification"]["pending"]:
                raise RecoveryBlocked("classification invocation did not drain pending work")
            save(folder / "status.json", record)
        record["status"] = "bounded_recovery_time_window_finished"
    except BaseException as error:
        record["status"] = "stopped" if isinstance(error, KeyboardInterrupt) else "blocked"
        record["reason"] = f"{type(error).__name__}: {error}"
        print(record["reason"], flush=True)
        return 1
    finally:
        record["updated_at"] = datetime.now(timezone.utc).isoformat()
        save(folder / "status.json", record)
        lock.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cycle-id", type=int, required=True)
    parser.add_argument("--sequence", type=int, required=True)
    parser.add_argument("--configuration-revision", type=int, required=True)
    parser.add_argument("--ref", required=True)
    parser.add_argument("--sha", required=True)
    parser.add_argument("--evidence-dir", required=True)
    parser.add_argument("--max-runs", type=int, default=32)
    parser.add_argument("--hours", type=int, default=24)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--background", action="store_true")
    parser.add_argument("--resume", action="store_true", help="Reconcile a recorded controller without extending its deadline or budgets")
    parser.add_argument("--retry-source-rate-limits", action="store_true",
                        help="Allow at most two attested source failures with 30-minute backoff inside the original bounds")
    args = parser.parse_args()
    if min(args.cycle_id, args.sequence, args.configuration_revision) < 1 or not 1 <= args.max_runs <= 32 or not 1 <= args.hours <= 24 or not re.fullmatch(r"[a-f0-9]{40}", args.sha):
        parser.error("invalid identity or bounded recovery limits")
    if args.background:
        folder = Path(args.evidence_dir).resolve()
        folder.mkdir(parents=True, exist_ok=True)
        if (folder / "controller.lock").exists() and not args.resume:
            raise SystemExit("Recovery controller lock exists; inspect its owner before starting another")
        with (folder / "controller.log").open("a") as log:
            process = subprocess.Popen([sys.executable, str(Path(__file__).resolve()),
                *[arg for arg in sys.argv[1:] if arg != "--background"]], stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        print(json.dumps({"pid": process.pid, "status_file": str(folder / "status.json")}))
    else:
        def stop(_signal, _frame):
            raise KeyboardInterrupt("controller stop requested; no further dispatches")
        signal.signal(signal.SIGTERM, stop)
        raise SystemExit(run(args) or 0)


if __name__ == "__main__":
    main()
