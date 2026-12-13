# Contiguous recovery and capacity acceptance

## December13 findings

Actual fixed-cohort evidence at `2026-12-13T04:00:44Z`:

-22 of1,011 tasks completed;989 remained. Zero leases or classification backlog
  at that completed-workflow readback; no broken canonical/listing linkage.
- Canary plus first drain had37 detail responses:22×200 and15×429. The first
  detail-only phase settled15 tasks in a roughly33-minute complete pipeline run.
- From the retained baseline, wall-clock settlement rate was23.12/hour. The
  November13–22 reference contains5,992 newly observed tasks /216hours =27.74/hour.
  That is historical observed demand, not a claim about current arrival rate.
- Against that reference, this sample has negative net catch-up capacity. Clearing
  the989-task remainder within72hours while servicing that demand would require
  at least41.48 settlements/hour, before reserving source capacity for search.
  **Workable catch-up is not qualified.** The script also requires at least24hours
  of observations; a successful short workflow is not sustained acceptance.

All13 page-proven declared coverage unions still have November8 and November10
holes, and their latest endpoint is `2026-12-05T06:09:41.167455Z`. The78 expired
historical debt rows remain separate obligations. Guest result-set exhaustion
does not establish historical inventory completeness, even where declared ranges
overlap. No debt or source loss is accepted by this change.

## Changes

1. Actual claim fairness is now one newest claim followed by four oldest claims.
   The previous code allocated its first61 claims to newest work from the nominal
   300-task ceiling; a50-request/runtime-limited invocation could never reach the
   oldest queue. The regression failed before the fix. Claims remain one at a time
   to preserve ten-minute leases during long shared cooldowns.
2. Budget-deferred incomplete search now services committed details during its
   reserved detail runtime. Shared physical limits still include both phases;
   exhausted source retries and challenges still stop. No incomplete scope is
   sealed and no coverage watermark is advanced by draining details.
3. The scheduled pipeline enforces no dropped-interval manifests. It uses a
   bounded336-hour contiguous recovery cap so the existing eight-day lag can be
   searched from its real frontier with six-hour overlap rather than silently
   dropping the beyond-seven-day slice. Any expired/truncated slice fails before
   cycle creation. Existing scope preparation can still update debt-expiry
   metadata; this is not a read-only scraper entrypoint.
4. An explicit successor capture can search current coverage while the sealed
   predecessor's globally deduplicated details remain pending. This removes the
   opposite dependency loop: waiting for every detail before searching current
   source time. It requires an exact sealed predecessor ID/sequence, all13 complete
   original scopes, the no-gap guard and the336-hour cap. It cannot override a
   running cycle, mix history/detail-only modes, or widen its combined50-request
   physical cap. Logical search minimums resume across invocations; only real
   source no-results responses permit completion.

## Qualification

240 focused discovery/budget/retry/fairness/guard/controller/health/capacity/history/
orchestration tests passed, with actionlint and diff checks. Real identity-guarded native revision10
configuration and contiguous-page proofs were captured read-only. An offline run
of the actual manifest builder rejected the168-hour dropped slice and accepted all
13 full336-hour manifests, each beginning no later than the December5 frontier.
It made zero source requests or database writes. The retained receipt is
`capture-preflight-20261213T040556Z.json` in the ignored continuation audit folder.
This is preflight qualification, not a live completed capture or inventory proof.

## Bounded operational sequence

First stop/reconcile the local exact-cycle controller and let its active worker
finish; do not cancel a leased worker to start another. Capture execution itself
re-reads the read-only diagnostic and rejects active leases, unsettled classification,
an open circuit or a changed/unsealed predecessor before any new cycle creation.
Verify revision10 and exact sealed predecessor73/73 before the first capture. A
dispatched workflow can queue under the existing writer concurrency group. Other user-owned
experiments use the same workflow concurrency group and must be respected.

Using a reviewed immutable release reference containing this change:

```sh
gh workflow run scrape_jobs.yml --ref REVIEWED_REF \
  -f lookback_hours=48 -f archetype= -f reset_linkedin_circuit=false \
  -f capture_after_cycle_id=73 -f capture_after_sequence=73 \
  -f source_attempt_limit=50
```

Read back the real new cycle/sequence and all13 persisted windows immediately.
Verify containment of the prior proven frontier and absence of expired/truncated
slices. Subsequent invocations use **resume_cycle_id / resume_sequence** for that
new cycle; do not repeat capture-after inputs or assume its identity in advance.
Re-pin any bounded controller to the new exact identity/release after fresh review.
The old73-only controller must not be replayed against a new selected cycle.

Capture still consumes shared source capacity and may add details faster than they
can be settled. It is not an automatic capacity qualification or a perpetual
rolling coordinator. Verify the actual admission/settlement balance and continuity
before another capture; never advance the anchor simply to pass a horizon guard.

## Reproducible capacity assessment

`scripts/linkedin_recovery_capacity.py` consumes the retained fixed-cohort baseline,
timestamped cohort state and identity-guarded demand receipt. It fails qualification
with exit2 when observations are insufficient, catch-up lacks headroom, coverage
is stale or historical debt remains. It separates task settlements, canonical
identities and canonical inserts; failed-terminal rows are not settlements.

```sh
python scripts/linkedin_recovery_capacity.py \
  --baseline BASELINE.json --snapshot STATE.json --demand-receipt DEMAND.json \
  --demand-start 2026-11-13 --demand-end 2026-11-22 \
  --target-hours 72 --recovery-cap-hours 336
```

Until throughput and coverage acceptance pass, report **progressing but not caught
up / gap-free**, including the actual remaining intervals. The GitHub App remains
an owner-access gate: both available CLI and browser sessions are `thomasmaerz`,
which has push access but not repository administration. Owner `zeroluck` must
register/install the private App before always-on dispatch/renewal can be activated.
