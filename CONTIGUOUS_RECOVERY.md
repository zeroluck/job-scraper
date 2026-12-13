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

## Live follow-up — December13,19:57 UTC

The delayed continuation was refreshed rather than replaying the old73 controller:

- Capture run `49065840706` succeeded and created **74/74**, revision10. Actual
  read-only runner qualification `49154412398` re-read all13 persisted scopes:
  earliest `2026-12-04T23:39:44.974991Z`, latest
  `2026-12-13T04:39:44.974991Z`, no expired/truncated slice in any scope. These
  windows contain the prior December5 frontier. Search is still running;28 pages
  were committed as of19:38UTC. This is real contiguous manifest admission, not
  completed coverage or inventory recovery.
- The capture and following scheduled run each applied/classified3 details while
  search remained incomplete. The logs prove oldest tasks184280/184281 and then
  184282/184283 were serviced, alongside newest work. The starvation/fairness fix
  is live. Before that, original73 drainage applied38 fixed-cohort tasks across
  three successful source invocations; its queue declined1,011→973.
- New search work subsequently grew the global queue to1,062 tasks /1,687
  requirements. The classifier was settled and leases zero at19:38UTC. Workable
  net catch-up is **not** established; a falling fixed cohort is not a falling
  global backlog. Generation71 and78 expired historical debt rows are unchanged.
- The API is reachable from GitHub runners. Local administrative SSH to Proxmox
  timed out on refresh. No database administrative changes were attempted through
  another authority. Read-only recovery state now works through signed SDK GETs,
  including all scopes, due/future eligibility and exact identity/revision checks;
  it does not require a copied database credential or general SSH key.
- A GitHub-hosted bounded supervisor uses its built-in short-lived `GITHUB_TOKEN`
  with Actions write and Contents read. This removes the App/owner dependency for
  the **bounded dispatcher**, not for production database-token renewal. It has a
  five-hour deadline,10source/10classifier invocation ceilings and50physical
  requests per source invocation. It serializes workers through the existing
  pipeline group, excludes itself from busy checks, re-reads state after each
  worker, and stops on a changed cycle/release, failed worker or three no-progress
  invocations. It is a manual bounded run, not installed perpetual scheduling.
- Supervisor `49154737110`, pinned to
  `0c6986451dd8190382a5f84a517f6b88174cc21a` /
  `fix/linkedin-contiguous-capture-20261213`, successfully dispatched/reconciled
  worker `49154785730`. Its next worker is `49156424157`. Keep that remote branch
  unchanged while the supervisor runs. The controller launch is around19:41UTC;
  its exact deadline/counters are retained in its final30-day evidence artifact.
- Search runtime is now6minutes within the unchanged32-minute total envelope,
  reserving the rest for committed detail work. Actual worker `49154785730`
  completed successfully but **made zero task applications or search progress**:
  three search429s and one detail429 led to persisted exponential cooldowns and
  an exact-lease release. The queue stayed1,062. Neither more worker availability
  nor the larger detail time allocation establishes source capacity under denial.
-243 focused tests pass after the direct-CLI import regression was added;
  actionlint passes. Qualification found/fixed GET-null bigint encoding and the
  direct CLI import path before a supervisor worker was dispatched. The first
  supervisor test also rejected a mismatched input SHA before dispatch. These
  failures are retained as failed qualifications, not reported as successful runs.
- An additional capacity-count experiment on an isolated qualification branch
  received no usable exact-count metadata on either HEAD or limited GET. That
  unqualified addition was removed; it was never deployed to main or the active
  supervisor. Use retained native fixed-cohort receipts and real worker apply
  receipts for rate claims, rather than substituting missing count metadata.

User correction about dual CLI accounts was checked directly: `gh auth status
--json hosts` lists only `thomasmaerz`; `gh auth switch --hostname github.com
--user zeroluck` returns `not logged in to github.com account zeroluck`. No owner
App was registered. A different authenticated CLI configuration would need its
explicit config path, or the owner must authenticate/install the App. No private
credential file was searched or printed.

### Measured subsequent worker —20:31 UTC

The supervisor automatically dispatched and reconciled `49156424157`, then
dispatched `49160092553` without local SSH or a personal token on the runner.
The completed worker applied16 tasks to16 distinct canonical IDs (10inserts,
6updates); classification settled all16 (15classification results and1metadata
update). It also committed four search pages (six physical search attempts).
Global unresolved tasks declined1,062→1,056; thus only six of the16 applications
translated into net queue reduction while search admitted further work. This is
a net queue balance, not a separate exact census of all task-state transitions;
requirements declined1,687→1,671. No retained lease/classifier backlog remained
at the completed workflow readback. Source throttling still checkpointed work.

That worker took33m58s from dispatch to workflow completion:28.26 applications/hour
and10.60 net queued tasks/hour. Across the first two supervised workers together,
including the zero-progress invocation and inter-run wait,16applications over
49m45s gives19.30/hour and a six-task net backlog reduction gives7.24/hour. These
are short observed rates, not a daily forecast. The historical27.74/hour demand
reference exceeds that combined settlement rate. A72-hour planning horizon for
the1,056 remainder would require at least14.67 net tasks/hour while servicing new
work; this combined sample does not meet it. No sustained catch-up qualification
or gap-free recovery is claimed. The supervisor continues within its original
five-hour/ten-source-run envelope and existing source-stop rules.

Completed-workflow evidence is retained locally as `github-run-49156424157.json`,
alongside the prior zero-progress run and actual API scope-window receipt. No
task applications are counted as distinct canonical inserts merely because the
workflow succeeded. Historical debt and immutable publication remain unchanged.
