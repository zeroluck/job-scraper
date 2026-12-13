# Scraper parallelization redesign

Date: 2026-12-06. Status: proposal for approval; no production activation.
Inspected revision: `910918fbd45020a7e3cb42aceb11a51ef8353d04`.

Follow-up: the bounded runner experiments were executed on 2026-12-13 UTC.
See `EGRESS_BUDGET_TEST_RESULTS.md`: smoke passed; larger paired arm received
429 on both first requests. Per-egress production activation is not qualified.
The subsequent same-IP-pair crossover observed 1.00× valid-page yield (0% gain)
with both runners stopped by their second request. Sustained throughput remains
unqualified; this is not a statistical rejection of every per-egress design.

## Decision

Build a coordinator, independently leased search/detail fetch workers, immutable
staging, and one canonical writer. Support **two explicit budget modes**:

1. `shared`: all fetch workers use the existing aggregate source spacing and
   cooldown. This is the control and immediate resilience canary.
2. `egress`: each verified egress identity has its own pacing, 429 feedback and
   cooldown, inside a database-enforced experiment/production aggregate ceiling.
   Qualify this mode with a two-runner experiment before adopting it.

Separate runner IPs plausibly supply separate request capacity. Independence is
an empirical hypothesis, not an architectural impossibility or an established
fact. Different IPs can still share a cloud-range or endpoint bucket. Neither a
workflow matrix nor six lane processes alone establishes separate budgets.

Use archetype for search ownership and fairness, **not six duplicated detail
queues**. Start with two pooled fetch workers; permit lane-affinity with stealing.
Keep global job-ID deduplication and satisfy every observing lane from one detail.

Success is more canonical-applied distinct tasks per rolling 24 hours at bounded
error rates, falling fixed-cohort requirements, and ultimately zero publication
diagnostics. More dispatches, grants or HTTP 200s alone are not success.

## Evidence and reconciliation with the prior design

Repository inspection confirms:

- `linkedin_discovery.py:_drain_tasks` claims one task, then fetches and invokes
  `save_details` inline. The SQL claim RPC already supports batches of 1–100,
  `SKIP LOCKED`, ten-minute leases and lease tokens. It rejects invalid batch
  sizes rather than silently clamping them (`repair_linkedin_retry_accounting.sql`).
- `run_discovery` returns before detail drain if search coverage is incomplete.
  Raising request caps does not fix this search-before-detail barrier.
- `linkedin_source_policy.py:finish` already retains selected response headers
  (`Retry-After`, `Date`, `Server`, `X-Li-UUID`, `X-Li-Fabric`) and run metadata.
  Add egress identity and timing; do not build a redundant header collector.
- The main workflow serializes the entire scrape/classify/publish/watchdog chain
  under `linkedin-freehire-pipeline`; a matrix under that unchanged workflow
  cannot provide independent orchestration across workflow invocations.
- Existing history guards require a drained global queue before new historical
  recovery. Preserve this boundary until a separately verified replacement exists.

The cycle-73 counts, 13/98 delivery gap, recent 15×200/5×429 sample and historical
78-row inventory are the supplied handoff snapshot, not freshly queried live
state. Re-read them before execution; cycle IDs are never rollout constants.

This proposal explicitly revises `stage2-parallelworkersplan.md`:

| Prior section | New decision |
| --- | --- |
| Lines 5, 49–60: one aggregate pacing budget; separate IP cannot grant capacity | Keep shared mode as control; add testable per-egress pacing and independent 429 cooldowns with aggregate ceilings. Remove the categorical independence denial. |
| Lines 16–25: first prove one worker exceeds 40–45 minutes | Retain throughput measurements, but permit a bounded two-egress experiment now. Testing budget independence does not require that latency prerequisite. |
| Lines 64–94: immutable staging, deduplicated details, single writer | Retain; make these prerequisites for concurrent production fetching. |
| Lines 106–114: lane/geography fairness | Retain, extend to many-to-many detail attribution and fixed-cohort drainage. |
| Lines 119, 132–143: global response to 429, shared-only rollout | In shared mode unchanged; in egress mode a 429 cools its bucket, correlated failures trigger aggregate stop. Challenges/403/999 still stop source execution. |

The prior document remains the historical design; this proposal supersedes those
specific decisions only after approval. No circuit reset, debt acceptance or
watermark relaxation is part of the redesign.

## Throughput model and conventional levers

For a rolling day, let `D` be delivered invocations, `C` the aggregate physical
request ceiling, `R_i` the invocation request cap, `T_i` its usable runtime, and
`s` effective spacing. Ignoring cooldowns, HTTP latency and overhead:

`shared requests/day <= min(C, sum_i min(R_i, 1 + floor(T_i / s)))`.

For egress mode sum the available bucket capacities, then apply the **same
explicit aggregate ceiling**. Deduct cooldown, retries, search work and failed
details before estimating applied tasks. Actual measurements replace estimates.

| Lever | Expected contribution and limitation |
| --- | --- |
| Repair delivery 13/98 → 98/98 | Up to 7.54× invocation opportunities, not guaranteed throughput. At 50 each: 650 → 4,900 attempts/week, assuming budget and source capacity permit. |
| 50 → 800 cap | Up to 16× cap headroom, not 16× rate. In 1,920s at 60s spacing only ~33 starts fit; at 2.5s ~769 starts fit before overhead. Search-only 1,620s gives ~28 or ~649 starts respectively. Cooldown reduces both. |
| Batch claims | Reduces database round trips, not source spacing; must fit remaining lease/runtime. |
| Two workers, shared limiter | Latency hiding, crash resilience and separating search/detail progress; approximately unchanged source capacity if limiter-bound. |
| Per-egress budgets | Potential capacity multiplication, conditional on source bucket independence and aggregate allowance; verify applied yield. |
| Lane partition | Search ownership, locality and fairness; no inherent rate increase and substantial cross-lane overlap. |
| Historical recovery | Clears independent publication barriers only with qualified evidence; faster current ingestion alone cannot clear them. |

Do not multiply all optimistic factors together. The current controller's ≤32
invocations/kind/24h and ≤50 requests/invocation also constrain delivery. Raising
workflow input alone does not update controller authority. History currently has
separate search/detail caps (potentially 1,600 combined); replace this ambiguity
with a DB aggregate reservation shared by both phases before wider execution.
Keep the 300-task/invocation ceiling initially; requests include retries and
terminal-confirmation requests, so 800 requests cannot promise 800 completions.

## Budget and telemetry schema

Names below are proposed, not existing RPCs/tables. Reuse existing grants and
feedback receipts and preserve their attempt-on-first-source-grant semantics.

### Durable identities and policies

- `linkedin_worker_sessions`: UUID, run/job/attempt, release SHA, role, registered
  egress identity, observed address/family, provider/range label, first/last
  verification, heartbeat, expiration, policy version and experiment arm.
  Obtain the public address using a trusted non-LinkedIn echo service before
  source requests; verify again periodically and after transport changes.
  This is an egress observation, not proof LinkedIn sees the identical NAT.
- `linkedin_request_buckets`: `(source, egress_identity, endpoint_group)`, interval,
  next start, cooldown, feedback counters and version. Initially one endpoint
  group for both guest endpoints; split only if measurements justify it.
  Workers sharing an address share a bucket. Unknown/unverified identity uses
  shared mode or refuses the egress experiment; it never gets a fresh bucket.
- Extend `linkedin_source_request_policy` with mode, policy epoch, active-worker
  cap, aggregate rolling-hour/day ceilings, experiment request ceiling and global
  stop state. Retain the current shared pacing state for rollback.
- Extend grants with session, bucket, phase, cycle, lane attribution, experiment,
  sequence, policy epoch and reservation expiry. Extend feedback with elapsed
  time, endpoint, response classification and observed egress verification ID.
  Keep raw IP access restricted; expose stable pseudonymous bucket IDs publicly.

### Atomic enforcement

`acquire_linkedin_request_grant_v2` validates session, policy epoch, live task or
scope lease and exact permitted cycle/manifest. In fixed lock order, lock global
policy, aggregate reservation/counter state, then bucket; test global stop,
session count, rolling ceilings and the relevant spacing/cooldown. Reserve one
physical attempt atomically. Consume immediately before each actual HTTP attempt;
transport retries and redirects that cause additional source requests need their
own grants. Disable unaccounted automatic retries/redirects. Expired unconsumed
reservations can release quota; consumed attempts never do.

Consumption rechecks epoch/stop/lease and scheduled start. Feedback is idempotent,
bound to that consumed grant, and stale worker feedback cannot overwrite newer
policy state. An unreported consumed request counts against caps and is visible
as unknown, not a success. Use DB time for windows and lease checks.

In shared mode retain source-wide pacing and cooldown. In egress mode ordinary
429/Retry-After updates the emitting bucket; source-wide explicit stop is still
global. Never reset a bucket because a new job uses its IP, replace a throttled
runner to chase a new address, or move its already assigned work to another
bucket during its cooldown. Other preallocated workers may continue their own
assigned work within the experiment cap. Repeated correlated 429s stop the arm.
Global DB locking is brief accounting, not source-wide request serialization.

## Worker and data changes

### Coordinator and search leases

One short coordinator resumes the exact cycle or creates its manifest once under
a DB coordinator lease. It issues an immutable plan keyed by cycle/sequence,
configuration/manifest hashes, policy epoch and release SHA. Workers cannot
create replacement cycles, widen windows or seal a partially owned manifest.

Add scope lease token/owner/expiry/heartbeat and claim/renew/release RPCs.
Claim `(cycle, scope)` units, with next-page advancement guarded by scope lease
and expected page cursor. Commit page, observations, requirements, attribution
and cursor atomically. A lost response retries with a stable page idempotency
key and receives the existing receipt; it must not advance twice. Only the
coordinator seals after all required scopes complete under existing semantics.
Do not activate concurrent search before these leases exist.

Search ownership starts with weighted lane allocation across **two** workers,
not six dedicated runners. Use the existing archetype scope identity; do not
change `partition_filters` merely to label workers, since that changes identity.
New subdivision filters require manifest/hash/version and parent coverage proof.
`SCRAPE_ARCHETYPE` creates partial-run behavior today; it is not the new worker
selector. Add explicit worker role/claim parameters against the complete cycle.

### Detail queue and staging

Keep existing task identity and global deduplication. Add normalized
`linkedin_task_attributions(task_id, cycle_id, scope_key, archetype,
observation_id)` with uniqueness on the observation linkage. Backfill from
durable observations/requirements, not first-lane `provenance` alone. Preserve
unknown attribution explicitly if historic evidence lacks it.

Separate fetching from `_drain_tasks` canonical callback:

1. Claim eligible details with existing lease/token and oldest-cohort priority.
2. Fetch under the chosen gate and persist immutable payload/hash, source grant,
   parser version, task/lease and observation linkage.
3. Atomically stage payload and record durable handoff; do not mark canonical
   application complete or satisfy requirements on staging alone.
4. One writer consumes staged records, validates payload/provenance, applies
   canonical and every observing lane membership, and records apply receipts
   through the existing canonical contract under
   `linkedin-canonical-publication-v1`.

Implement an explicit fetch-to-apply handoff RPC/state: the writer obtains a
fresh apply lease/token accepted by a revised canonical apply RPC. A recorded
handoff fences the old fetch token; never pass an expired ten-minute fetch
lease to the writer. Writer crash retries the same payload/apply receipt.
An old worker cannot stage after lease loss. A duplicate payload may be retained
once per source-job/content hash with separate attempt/provenance links.
An observation arriving after apply must link to the existing eligible detail
and enqueue membership/application work without another unnecessary fetch.

Search and detail workers run independently for the same manifest. Remove the
search-before-detail return barrier; sealing remains a separate coordinator
decision. Terminal unavailable evidence follows existing confirmation rules.
Staged payload alone, parse failure or exhausted retries never manufacture
terminal evidence or satisfy historical coverage.

### Batching and fairness

Begin with batches of at most five, not 100. Bound each claim by remaining task
ceiling, request allowance and estimated lease/runtime capacity:

`batch <= min(5, remaining_tasks, floor(usable_lease_seconds / estimated_task_seconds))`.

Estimated task time includes grant wait, request timeout, staging and RPC margin;
when no task fits, defer instead of claiming. At 60-second spacing a five-item
batch already consumes ~300s before overhead. Heartbeat owned tasks, release all
unstarted claims on cooldown/deadline, and do not charge local deferral as a
source attempt. Raise batch size only after lease-age measurements support it.

Preserve oldest blocking cohort as the principal priority. Within that cohort,
weighted deficit round-robin across lanes/geographies prevents starvation.
Charge a multi-lane task once to a deterministic eligible lane; record benefit
for every attribution. Permit stealing only among eligible assigned buckets and
outside cooldown restrictions. Initially reserve 80% of grants for details and
20% for resumable search, with borrowing when the other queue is empty. These
are tunable scheduling weights, not claims about optimal source capacity.
Do not create new expansion cycles while the targeted backlog grows. Track
requirements created and satisfied separately: net backlog alone hides churn.

## Workflow and dispatch changes

- Add a short `linkedin_coordinator.yml` invoked by both native cron and an
  independently operated scheduler. Persist expected NY slots using timezone
  rules and `(slot, purpose)` uniqueness; both triggers converge on one DB plan.
- The external scheduler runs on an independently monitored host/service using
  a narrowly scoped GitHub App token. Poll due slots every five minutes, record
  request, API acceptance, Actions run, actual job start and completion. Retry
  absent dispatches idempotently; API acceptance is not delivery proof.
- Keep 14 expected slots/day initially. Catch-up coalesces missed slots into
  bounded work on the existing manifest rather than creating a burst of cycles.
  Pause dispatch if a plan is active or rolling quotas are exhausted.
- Add a two-job fetch matrix using a coordinator plan ID and per-job session;
  matrix size is **total workers**, not workers per kind/lane. Cap via DB sessions.
  Use job/plan-specific Actions concurrency; remove fetch jobs from the global
  pipeline group only after DB leases and source budgets enforce exclusion.
- Run the single canonical writer under its own non-cancelling Actions group
  plus the existing advisory lock. Run classification independently using its
  existing claims. Coordinator/finalizer retains strict gate semantics and
  reads committed application/classification state, never matrix success alone.
- Retire/disable old monolithic source execution on cutover, or route it through
  the same new gate. Manual/history workflows and non-Actions producers must
  honor the policy epoch; no unmetered legacy producer may coexist.
- Extend `scripts/linkedin_health.py` to distinguish native schedule delivery
  from effective slot fulfillment. Keep reporting 13/98-style native loss;
  external backfill must not make native cron appear repaired. Add slot-start
  p95, missed-slot age, sessions/leases, queue age and independent heartbeat.
- Renew the `job_runner` credential before 2027-01-04 and install monitored
  renewal or advance expiry alerts. Dispatch reliability cannot cure auth expiry.

## Experiment: qualify independent egress capacity

First add telemetry in shared mode and collect a matched baseline. IP addresses
are dynamic per job and are not guaranteed distinct. Record actual identities;
do not infer them from runner names. Hold release, parser, user agent, endpoint
mix, task age and request spacing constant; do not rotate cookies/accounts.

1. **Control A:** one worker, existing policy; record available source time,
   physical attempts, 429s, distinct valid details and canonical applications.
2. **Control B:** two workers, same aggregate policy and aggregate cap. Verify
   stage-2 correctness and quantify database/latency gains separately.
3. **Treatment C:** two verified distinct addresses, bucket-local policy and
   fixed preallocated disjoint tasks. Start both buckets at no faster than the
   currently approved shared interval (currently reported 60s), honoring any
   outstanding cooldown/global circuit. Do not reinterpret old cooldown as
   permission to start a new bucket. Initial authorization: **20 attempts total,
   at most 10 per runner, 15 minutes**, including retries. Stop the affected
   bucket on its first 429; honor Retry-After. Stop the arm if both buckets 429
   within five minutes, or any challenge/403/999 occurs.
4. Repeat matched A/B/C windows on at least three days, rotating time order,
   not identities to escape cooldown. A 20-attempt window is only a feasibility
   screen. If clean, approve a second tier capped at 100 attempts per arm/day
   for at least three days; use a fixed per-bucket starting interval. Report
   binomial uncertainty and samples, not a confident low-429 claim from 20 calls.

All tiers require explicit DB experiment ceilings and expire automatically.
Never dispatch extra jobs to obtain a preferred IP. If two runners share an
address, they share one bucket and that window cannot test independence.
Observe whether one bucket's 429 predicts another's failures at comparable
request age/rate. Group by range/provider as well as IP, but do not conclude
cloud-range independence from two addresses.

Proposed qualification gate for a longer treatment: at least 300 attempts/arm
across ≥3 days and ≥3 observed egress pairs; treatment canonical-applied distinct
tasks per active source hour ≥1.5× matched control; observed 429 ≤2% and no more
than one percentage point above control; no challenges; no lost leases,
duplicate canonical apply or accounting discrepancies. Publish confidence
intervals; a wide interval or insufficient demand means inconclusive, not pass.
Also compare full-day applied yield and cost, since short bursts may consume a
long-window budget and lose the apparent gain later.

If qualified, retain two workers and set production daily cap to the observed
sustainable daily capacity, not `2 × 800 × dispatches`. Require an explicit
policy update for further workers, rate or caps. If results show shared-range
throttling or no applied-yield improvement, keep shared mode and the independent
delivery/staging/fairness improvements; the experiment still resolves the design
question without committing to six runners.

## Current cohort and historical publication recovery

Freeze an audited current-cycle target cohort before testing: task IDs,
requirement IDs, exact cycle/sequence, counts and timestamp. Track that cohort to
zero separately from work created later. Backpressure new expansion while
details drain; continue required search pages without falsely sealing coverage.
Only real terminal evidence/canonical linkage satisfies requirements.

Historical work is a separate critical path, after the current queue satisfies
the existing history preflight:

1. Inventory the actual 78 debt rows with IDs, origin cycles, parent definitions,
   original intervals, status and any existing evidence; checksum the export.
   Map them explicitly to the 6×13 target ledger. Equal counts are not a mapping.
2. Freeze/refresh the manifest without moving original obligations. Requalify
   retrieval semantics and the 416/416/520-unit enumeration candidate; its old
   August-7 anchor exceeding its horizon is not fixed by silently moving it.
   Offset-250 empty pages and capped broad search do not prove inventory.
3. Rehearse qualified bounded enumeration in isolation, then ingest through
   original durable observation → requirement → leased detail → canonical apply
   paths, retaining parent, page, partition, period and source evidence.
   Per-egress throughput cannot repair unavailable historical inventory.
4. Implement a narrow `reconcile_linkedin_expired_debt_ids` RPC only after the
   evidence contract qualifies. Inputs: explicit IDs, expected current state,
   sealed recovery cycle, manifest/evidence hashes and idempotency key. Under
   locks, prove exact original-parent identity and full interval containment,
   qualified enumeration/page provenance, no coverage holes, and all associated
   requirements satisfied by valid canonical/terminal evidence. Reject the
   entire batch on any mismatch, unresolved requirement or unqualified coverage.
   Update only those `expired_unresolved` rows to `resolved`, preserve original
   intervals, store an immutable per-row resolution receipt, and audit before/
   after counts. Restrict execution; no wildcard IDs, generic acceptance or
   merely operator-asserted completeness flag. Mirror the authoritative migration
   into the companion migration chain as repository SQL requires.
5. Use `resolve_failed_linkedin_discovery_cycle(..., 'recovered', ...)` for actual
   failed predecessors 50/51/71 after their individual obligations qualify.
   Do not flip failed cycles back to running or assume cycle73 is failed.
6. Re-read diagnostics for the requested sealed cycle: predecessors, debt and
   unsatisfied requirements all zero; verify operational watermark and sequence,
   then run the unchanged finalizer and verify the immutable generation.

If retrieval cannot establish original inventory, strict historical publication
remains blocked. Record the precise remaining evidence gap. Acceptance without
retrieval requires a separate user decision and is not an automatic fallback.

## Implementation sequence and verification

| Phase | Changes | Required exit evidence |
| --- | --- | --- |
| 0: baseline | Extend receipts and health; independently monitored dispatch; alert credential expiry | Every source attempt traceable to session/grant; expected-slot ledger reconciles to Actions; fixed-cohort baseline captured |
| 1: single-worker efficiency | Lease-aware small batches; separate search/detail scheduling; explicit combined caps | Reduced claim-RPC/task cost; backlog falls; deferrals do not consume task attempts; no lease loss |
| 2: durable parallel foundation | Scope leases, immutable staging, fetch/apply handoff, attribution, coordinator, single writer | Kill/restart and duplicate-delivery replay preserve pages, cursor, requirements, membership and canonical idempotency |
| 3: shared two-worker canary | Two jobs with unchanged aggregate limiter | No increase in allowed aggregate pressure; safety checks pass; measure resilience/latency gain |
| 4: egress qualification | Versioned v2 budget mode, experiments A/B/C | Tiered caps and stop rules verified; measured independence/yield criteria pass or produce explicit inconclusive/rejected result |
| 5: sustained operation | Two-worker production cap from measurements; independent dispatch | Seven consecutive days ≥95% slots started within 15min; improved tasks/24h; no unexplained accounting or stale leases |
| 6: strict historical path | Qualified enumeration and explicit-ID reconciliation | Original obligations resolved by evidence, diagnostics zero, verified generation publication |

Phase 0/1 implementation must not assume that the source sample already supports
800-attempt invocations. Increase 50→800 only when the 50 cap actually binds
before runtime/cooldown and the rolling aggregate authority has been updated.
Independent scheduler deployment requires selecting an actual monitored host;
a second Actions cron is not independent monitoring.

Focused implementation checks must cover concurrent grant consumption/rolling
window boundaries, reservation expiry, same-IP bucket collision, policy epoch
cutover, feedback replay, Retry-After, source denial, attempt accounting, search
lease fencing/page replay, fetch-to-apply lease transfer, cross-lane membership,
late attribution, worker death during staging/apply, and all-or-nothing debt-ID
reconciliation. Rehearse against an isolated authority before production SQL.

Dashboard per arm/bucket/endpoint/lane and daily total: attempts, status classes,
429/Retry-After/cooldown, unknown feedback, unique valid IDs, duplicate overlap,
staged/unapplied age, canonical applications, requirements created/satisfied,
fixed-cohort remaining, queue oldest age, claim RPCs/task, lease losses,
source-active versus wall-clock time, runner minutes, cost/applied task, and all
publication diagnostic counts. Preserve raw denominator and observation window.

Rollback: set global stop/policy epoch, stop new claims, let or explicitly fence
active leases, retain staged observations, then resume the compatible single
worker/shared-budget release. Wait outstanding cooldowns; do not reset counters,
delete evidence or rewind watermarks. Migration rollback is additive/feature-
flag based, not destructive schema removal. Re-enable the monolithic workflow
only after verifying it cannot race the new workers/writer.

## Approval scope

Approve architecture and implementation phases 0–3 first. Approving this document
does not dispatch treatment experiments or historical recovery. Phase 4 needs
the stated experiment ceilings approved and installed; production egress mode
needs the measurement gate. Historical activation requires qualified retrieval
and a reviewed reconciliation contract. No implementation, live dispatch, issue
update or database mutation was performed in preparing this proposal.
