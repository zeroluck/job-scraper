# LinkedIn remediation — 2026-11-21

## December13 supervision follow-up

Fresh review found cycle73 still searching, with1,011 due unattempted details,
1,598 requirements, and zero leases/classifier backlog. The December5 controller
had stopped on a generic `gh` failure while its sixth workflow later succeeded.
Strict publication remains generation71, with cycles50/51/71 and78 expired debt
rows unresolved. These are baseline observations, not completion claims.

`recover_linkedin_cohort.py` now retries transient **read-only** GitHub operations
at most three times. Dispatches are never replayed automatically. Error receipts
identify the operation and safe failure category without arbitrary stderr.
`--resume` reconciles a durable active run before checking global workflow
activity; counters, no-progress count, exact identity/release and the original
deadline survive restart. An uncertain dispatch, failed workflow, changed identity,
or exhausted no-progress bound requires review. Existing evidence is never
overwritten by a fresh start. Legacy records without durable authorization fields
are not resumable; reconcile them manually and use a fresh evidence directory.

The read-only health check reports the age of due, unattempted details and flags
search-before-detail starvation, missing source progress, and null running-cycle
coverage alongside the existing publication/dispatch/credential signals. It reads
only `first_observed_at` from eligible attempt-zero tasks; it never claims work or
calls scope preparation. An independent workflow runs this check every four hours
without the writer concurrency group and reports failures even if API setup fails.
It shares GitHub's scheduling failure domain; it is not an off-platform watchdog
or a demonstrated repair of missing scheduled events.

Acceptance: focused retry/uncertain-dispatch/resume/alert regressions, actionlint,
actual runner/API read qualification, and a bounded live continuation with native
readback. Continued throttling, historical completeness and unattended consumer
credential renewal remain separate acceptance gates.

Verified execution results, through `2026-12-13T03:27:32Z`:

- Deployed supervision/health commits `4e566d7` and `7f1145e`;28 focused tests,
  actionlint and diff checks passed. Actual SDK/health qualification
  `49059110136` passed. Independent watchdog `49059216990` passed while the
  writer was active and posted the overdue-detail/starvation alert to issue14.
  Its direct dependencies are pinned to the versions exercised by that run.
- Exact73/73 continuation `49058567771` succeeded across all four pipeline jobs.
  Eleven real terminal no-results responses brought cycle73 to338 pages and
  all13 completed scopes; sealing occurred at `2026-12-13T03:05:53.064678Z`.
  Declared covered-through remains December5, not the December13 seal time.
- Native fixed-cohort readback proved7 task applications,7 distinct canonical
  IDs,7 new canonical rows, zero broken listing links and zero retained leases.
  Classification settled all7; pending/processing/failed returned to zero.
  The remaining cohort is1,003 pending +1 retryable =1,004 tasks; requirements
  declined1,598→1,591. Publication is still generation71 with78 expired debt rows
  and failed predecessors50/51/71. No debt/coverage loss was accepted.
- Persisted canary grants prove28 physical HTTP responses within the combined50
  ceiling: search11×200 +3×429; details7×200 +7×429. There are no unfinished
  grants or missing detail-attempt receipts. The final detail lease was released
  for a persisted cooldown/runtime checkpoint, not declared completed.
- A new bounded local controller started at `2026-12-13T03:27:07Z`, pinned to
  `recovery/linkedin-cohort73-20261213` /
  `7f1145e9ec58e23f815bf54e4a4aa2e4ea041178`, cycle73/sequence73 and revision10.
  Deadline: `2026-12-14T03:27:07Z`; maximum32 source and32 classification runs;
  each source run keeps the combined50-request and existing300-task ceilings.
  First active workflow: `49061580258`. It cannot create a replacement cycle.
  Live status/receipts are in the ignored audit directory
  `docs/audits/2026-12-13-linkedin-continuation/`. Starting a controller is not
  completed drainage or always-on service deployment.
- Additional already-executed egress evidence was inspected: control
  `49057060047` returned200,200,429; larger paired `49057460801` returned429 on
  both first requests. Keep production shared pacing. No additional experiment
  was dispatched by this remediation; independent runner budgets failed this
  qualification, despite the earlier four-request smoke success.
- Fresh CT335 service metadata confirms stage-only runner renewal is active;
  production `autonomy337-renew-job_runner.{service,timer}` are absent. Consumer
  activation needs the approved repository-scoped GitHub App installation/refresh
  identity and functional consumer readback. The current interactive OAuth login
  is not that unattended credential. Existing runner expiry is January4,2027.
  `GITHUB_APP_OPERATIONS_SETUP.md` contains the owner-specific registration link,
  minimum permissions, installation scope and consumer activation acceptance.
  Live repository metadata confirms `zeroluck` owns the repository and the current
  `thomasmaerz` CLI identity has push access but not repository administration.

## December5 refresh after idle interval

The November22 proposed overnight cycle70 controller was **not started**. Before
acting on the delayed approval, fresh native and GitHub state was collected.
The old637-task plan was obsolete: scheduled/recovery runs had advanced to sealed
cycle72, completed709 original-cohort tasks, and confirmed4 unavailable postings.
One original task remained terminal after throttle-heavy attempts. Classification
had290 pending jobs and1 stale claim. No detail leases or actionable details
remained; strict publication still had one task requirement plus historical barriers.

The current failure was **expired native `JOB_DATA_API_TOKEN`**, not another
LinkedIn transport failure. All worker/gate/health calls failed with
`PGRST303: JWT expired` after the previous runner token expired December1.
The existing server-held signer was used to renew only the GitHub `job_runner`
secret at `2026-12-05T05:53:51Z`, with database/OID/cluster and zero-active-workflow
guards. No bearer or private-key bytes were logged or staged. New expiry:
`2027-01-04T05:53:45Z`. Actual SDK/read-only reporting qualification passed in
run `47486136957`. Production unattended renewal is still not installed; staged
renewal timers are not consumer installation evidence.

`check_data_api_expiry.py` now reports only expiry/lifetime, warns7 days before
expiry, and gives an explicit failure before worker requests for expired tokens.
This is diagnostic decoding, not an authorization bypass. The watchdog issue step
runs even when API/health setup fails, so expired credentials cannot silently
disable the only alert. Health includes the actual credential expiry metadata.

The one throttle-exhausted posting (task178725, source4490150836) was reviewed
against all its retained attempts: only429 and unconfirmed404 responses. A
single exact-ID extension raised max_attempts5→6 while retaining attempt_count5
and all error/request history. No requirement/debt was accepted. Guarded scraper
run `47486978942` obtained429→404→404 with fresh grants under the same lease and
recorded `source_unavailable_404_confirmed` at attempt6. This satisfied the real
terminal-evidence predicate. Original cohort outcome:709 complete +5 confirmed
unavailable; zero actionable tasks, leases, or unsatisfied task requirements.

Current historical barriers are cycles50,51,71 and78 expired debt rows; these
are newer live findings, not the previous65-row snapshot. Generation71 remains
23,745 rows from cycle49. Nothing in this continuation accepts those obligations.

December5 operational results:

- Four bounded classification invocations reclaimed the stale claim through the
  existing eligibility path and reached0 pending/processing/failed. The old
  discovered cohort is settled at709 complete +5 source-confirmed unavailable.
- Full workflow `47487418414` on release
  `e3f1de51d30923e4eda3d0ab3ebdb77ad860cd8c` passed all four jobs after renewal.
  It created current cycle73 and committed19 search pages before its bounded
  budget checkpoint;98 distinct detail tasks were discovered. Search remains
  resumable, and publication accurately remains deferred rather than fresh.
- The delayed overnight-continuation approval was revalidated against that new
  cycle. `recover_linkedin_cohort.py` was requalified to resume **only73/73**,
  configuration10, and a fixed reviewed release. It cannot create replacement
  cycles. Each source workflow has an explicit combined50-physical-request cap
  across search and details; existing runtime and300-task ceilings remain.
  It waits for shared cooldowns, performs native identity/readback checks between
  invocations, classifies eligible work through existing workflows, and stops on
  actual source/workflow failures, changed release/identity, or3 no-progress runs.
  Maximum32 invocations of each kind and24 hours; no publication/debt overrides.
  Current receipts/status live under `docs/audits/2026-12-05-linkedin-continuation/`.

## November22 operational follow-up

The initial recovery did not restore reliable execution. Three subsequent
scheduled invocations still failed on the first429, despite25 successful detail
applications. Fresh readback at `2026-11-22T22:11:10Z` found674 actionable tasks,
zero leases/classifier backlog, and the same strict historical publication barrier.

Two defects in the initial throttling change were confirmed:

- A single429 aborted the entire invocation before using the already bounded
  request-retry path. It should retry with a fresh durable grant under the same
  valid lease; sustained denial remains alertable after bounded retry exhaustion.
- The denial-streak counter reset only after20 successful responses, so isolated
  throttles accumulated across successful requests and across days. The live
  counter was8 while retained outcome history proved a trailing streak of1.
  Successful HTTP outcomes must end the denial streak immediately; the separate
  pacing-recovery counter remains cautious.

The incremental forward `fix_linkedin_isolated_rate_limits.sql` repairs the
derived streak from retained grant history without shortening any cooldown,
changing request spacing, clearing the circuit, or resetting task attempts.
Search/detail retries remain subject to the original physical limits and
lease/runtime deadlines. 404 confirmation now counts actual404 responses,
independently of earlier429 retries.

Acceptance:429→200 recovers without failing or duplicating task attempts;
200→429→200→429 does not inflate a denial streak; repeated429s still back off
and stop within physical/runtime limits; native owner/ACLs and strict publication
state remain unchanged; a bounded live batch must demonstrate persisted progress
past a throttle before operational recovery is claimed.

The first follow-up live canary (`45078236259`) proved recovery of429→200
after60.69 seconds under the same lease, and applied6 tasks using9 physical
requests. It subsequently encountered two more429s near its600-second cutoff.
That exposed another outcome conflation: an unfunded next cooldown was still
treated as exhausted source retries. `LinkedInRateLimitDeferred` now represents
that resumable checkpoint explicitly. It releases the lease and reports
`rate_limited` without a fatal execution result; exhausting the actual HTTP
retry allowance, real challenges, and broken contracts remain failures.
Gate/watchdog output includes the discovery outcome and an active-cooldown
alert, so bounded execution success cannot be mistaken for fresh publication.

Live verification after those corrections:

- `45080265788`: scraper-only success,10 physical HTTP200 responses,10 task
  applications, zero leases; explicit `budget_deferred` at its request ceiling.
- `45081397185`: the complete publication pipeline succeeded across scraping,
  classification, gate, and watchdog. Details applied21 more tasks before the
  runtime checkpoint. Classification applied18 results plus2 metadata updates
  using1/10 provider requests. The gate reported discovery `budget_deferred`
  separately from strict publication `deferred`, with generation71 unchanged.
- The follow-up cohort decreased from674 to637 actionable tasks. Classification
  pending/processing/failed and detail leases were zero after the full invocation.
  This is verified progress, not a completed backlog or historical publication.

An unstarted bounded controller candidate and its tests were retained privately
as `unstarted_recover_linkedin_cohort.py` and
`unstarted_test_recover_linkedin_cohort.py` in the ignored evidence archive.
It was not deployed or used to replay the obsolete cycle70 plan after approval.

## Authority and decisions

This session is authorized to commit/push, deploy qualified narrow fixes, and
run bounded canaries/backlog drains. The user explicitly chose to **preserve the
strict publication contract**. Historical debt acceptance and coverage-loss
acceptance are not authorized.

Native authority: `https://pgsql.jdb.l.cd`, SSH `proxmox`, CT337, database `jobs`,
OID `299919`, system identifier `7701229561420400865`. Storage remains separately
configured Supabase Storage. Administrative operations must check all three
database identity values inside their transaction.

## Baseline and acceptance ledger

Fresh guarded read at `2026-11-21T19:42:57Z`:

| Measure | Before |
| --- | ---: |
| Selected sealed cycle / sequence | 70 / 70 |
| Ready detail tasks | 714 (703 pending, 11 retryable) |
| Leased tasks | 0 |
| Unsatisfied requirements / distinct tasks | 1,184 / 714 |
| Classification current / pending / failed / processing | 34,048 / 105 / 12 / 0 |
| LinkedIn canonical jobs | 34,165 |
| Immutable generation / rows / source cycle | 71 / 23,745 / 49 |
| Immutable publication timestamp | 2026-10-09T05:55:59.480245Z |
| Strict source watermark | 2026-09-30T10:53:12.315752Z |
| Failed predecessors / expired debt | 50, 51 / 65 |

Acceptance is incremental:

1. Continuation derives from the exact prior sealed scope and contiguous page
   proof, not execution completion. Regression spans: 7, 14, 48 hours. Missing
   page proof fails closed. Existing execution timestamps retain their meaning.
2. Budget-deferred, rate-limited, challenged, failed, and completed executions
   export exact cycle identity and distinct outcomes. Bounded search deferral
   permits independent classification. Source denials remain alertable.
3. Claiming does not charge a source attempt. The first source grant per live
   lease charges once; physical retries retain individual attempt evidence.
   Local grant refusal releases the lease without spending source allowance.
4. Retry-only queues use the same actionable-count RPC in manual preflight and
   execution. Task ceiling remains 300. Canary physical/runtime inputs narrow
   the existing budget; no new search or classifier is added to manual drains.
5. Shared cooldown survives process restarts. Starting effective spacing is
   5 seconds. A 429 doubles spacing up to 60 seconds and persists a 60-second
   exponential cooldown (up to one hour), extended by Retry-After up to seven
   days. Twenty successful responses permit only a 10% recovery, with a
   5-second floor. This is an empirical starting policy, not a vendor quota.
6. Every adaptive HTTP retry requires a grant and details require a live lease.
   Redirect following is disabled so one grant cannot hide additional sends.
   A durable 429 yields the invocation rather than amplifying retries.
7. Zero actionable work/leases, real canonical/listing linkage, and retained
   404/410 evidence are required for detail completion. Task applications,
   distinct source IDs, distinct canonical IDs, and canonical inserts must be
   reported separately from persisted evidence.
8. Classification must settle pending/processing cohorts, retain attempt
   history, and identify every residual failure. The physically enforced LLM
   invocation budget remains in effect.
9. Strict publication remains blocked until qualified historical recovery or
   a later explicit product decision. A green workflow and current view count
   do not satisfy immutable-publication acceptance.

## Migration and role qualification

The five forwards were applied atomically to native CT337 at
`2026-11-21T20:11:38Z`, with database identity, exact prior function hashes,
selected cycle70/sequence70, closed circuit, zero leases, and zero active/queued
workflows checked immediately before application. Actual `job_runner` readback
returned the same 714 actionable tasks, 1,184 requirements, 65 expired debt, and
generation71. Receipt: `linkedin-remediation-deploy-20261121T201138Z.json` in the
session's protected temporary evidence directory.

Apply only the five incremental files, in order:

1. `supabase_setup/reconcile_linkedin_actionable_selector.sql`
2. `supabase_setup/repair_linkedin_continuation.sql`
3. `supabase_setup/repair_linkedin_retry_accounting.sql`
4. `supabase_setup/linkedin_durable_throttling.sql`
5. `supabase_setup/linkedin_publication_diagnostics.sql`

The companion history mirror concatenates those exact files:
`job-scraper-web/supabase/migrations/20261121195836_linkedin_ingestion_remediation.sql`.
The manifest preserves the hosted historical ledger explicitly as historical;
CT337 currently has no migration-history table. Record native application
timestamps, identity, file digests, and role readback separately. Do not invent
hosted application stamps or replay consolidated schema files over native SQL.

`tests/test_linkedin_native_remediation.py` restores a fresh schema-only native
capture into network-isolated PostgreSQL 17.11, preserving function owners,
ACLs, and RLS policies. It exercises actual `job_runner` calls, anonymous-role
denial, source-attempt accounting, retry-only selection, cooldown across separate
processes/connections, duplicate-feedback idempotency, and the challenge circuit.
Migrations are reapplied to verify idempotency. This is distinct from a live
Data API/workflow canary, which is also required before operational acceptance.

Local whole-suite qualification: 693 passed, 12 skipped, six existing failures
reproduced individually against deployed-source worktree `7ffa7a3`. Those are
the disabled job-manager undefined `response_text_lower`, four legacy tests
with incomplete database doubles, and Python 3.14's strict private-CA fixture.
New focused tests and the isolated native-role qualification pass separately.

## Bounded operations

Initial application release: `9b88fed27ec7b7cd3a8659e8934cf027dd3d7ba5`.
Companion migration mirror: `9931abf59fb6c95e6b865906b35f51afc6087b75`.
Both repositories' migration-drift Actions checks passed.

The first SDK preflight, run `44945429211`, correctly stopped before source
traffic with `PGRST202`. Native `db-channel-enabled=false` means SQL NOTIFY does
not refresh this service's schema cache. After fresh identity/lease/workflow
checks, SIGUSR1 was sent only to the main process of
`jobs-postgrest-native.service` at `2026-11-21T20:19:04Z`. PID304 and service
start time remained unchanged; no restart or credential/configuration change
was performed. Subsequent actual GitHub `job_runner` SDK preflights passed.
Future native schema deployments must include this schema-only reload and
actual Data API readback; administrative SQL alone is insufficient.

Live source qualification through `2026-11-21T20:25:27Z`:

| Run | Physical detail HTTP outcomes | Persisted outcome |
| --- | --- | --- |
| 44945630179 | one 429 | yielded; 60-second shared cooldown; spacing 5→10 seconds |
| 44945821681 | six 200, one 429 | six applications; yielded; 120-second cooldown; spacing 10→20 seconds |

Each physical attempt has a durable grant/lease-attempt row. Both runs retained
cycle70/sequence70, released all leases, and recorded runner/release/response
headers. The first six applications cover six distinct source IDs and six
canonical IDs, including four new canonical inserts. Broken listing linkage:
zero. Remaining cohort: 696 pending +12 retryable =708; the momentary ready
count excludes any future retry until its availability timestamp.

These canaries demonstrate bounded feedback and successful ingestion, **not**
yet low-429 sustainable throughput. Do not increase dispatch frequency or
concurrency on this evidence.

The 12 inherited classification failures were freshly reviewed: six recorded
provider429, six provider503, durable attempt counts6–9. All are excluded by the
normal cap6. The manual classifier now exposes a physical request budget and
a supported, invocation-local cap10 eligibility override. Use that override
only after a healthy provider canary; it preserves all prior attempt counts.
Shared provider-pool failures stop later batches/pages instead of amplifying
calls across the invocation.

## Final operational checkpoint

Identity-guarded readback at `2026-11-21T21:02:37Z`; exact real-role and canonical
receipts are retained in `linkedin-recovery-final-proof.json`.

| Measure | Before | After |
| --- | ---: | ---: |
| Selected sealed cycle / sequence | 70 /70 | 70 /70 |
| Ready detail tasks | 714 | **699** (687 pending +12 retryable) |
| Leased detail tasks | 0 | **0** |
| Unsatisfied requirements / distinct tasks | 1,184 /714 | **1,165 /699** |
| Classification current | 34,048 | **34,175** |
| Classification pending / failed / processing | 105 /12 /0 | **0 /0 /0** |
| LinkedIn canonical jobs | 34,165 | **34,175** |
| Immutable generation / rows / source cycle | 71 /23,745 /49 | **unchanged** |
| Failed predecessors / expired debt | 50,51 /65 | **unchanged** |

Detail receipts distinguish **15 task applications**, **15 distinct source
IDs**, **14 distinct canonical IDs**, **10 canonical inserts**, and **5 updates**.
All completed cohort tasks have correct listing-state linkage. All40 existing
terminal-unavailable tasks retain qualifying same-lease 404/410 request evidence.
The cohort's attempt-counter increase is exactly20, matching20 physical detail
grants; no counters decreased. No new requirement acceptance, debt resolution,
or failed-cycle resolution was created. The strict finalizer's definition is
byte-for-byte unchanged.

Additional source results:

| Run | Physical outcomes | Starting effective spacing |
| --- | --- | ---: |
| 44946222894 | one200, one429 | 20 seconds |
| 44946844011 | three200, one429 | 40 seconds |
| 44946988227 (ordinary scheduled run) | five200, one429 | 60 seconds |

The scheduled run first observed the persisted cooldown from the previous
runner, made no source request until its expiry, then yielded on its own429.
Across these five source invocations: **15 HTTP200 /5 HTTP429**, with complete
grant/lease-attempt evidence and zero unfinished grants. Even the60-second
spacing run had a429. Sustainable low-429 throughput is **not qualified**;
further manual source drains were stopped rather than increasing concurrency
or resetting the policy. Effective spacing is60 seconds, circuit remains
closed, and the last persisted cooldown expires `2026-11-21T21:04:33.015321Z`.
Re-read that policy before any subsequent operation.

Classification runs `44946415438` and `44946663750` applied79 and44 results,
using4/4 and2/4 physical provider requests respectively. After the healthy
first run, the second used the reviewed cap10 eligibility override to recover
all12 inherited failures. Each of those12 now has exactly its previous attempt
count plus one. The scheduled run then classified another7 eligible rows with
1/10 physical provider requests **despite its scrape job failing**. No claims
or failures remain in the observed classifier cohort.

Live read-only qualification runs `44947160096` and `44947708380` passed SDK
reads, exact native diagnostic RPCs, and intentionally failed-upstream gate
reporting without invoking a finalizer. The report correctly separated
`current_view_rows` from generation71's23,745 immutable rows. The scheduled
pipeline also exported cycle70 on failure and reported predecessors50/51,
65 debt rows,1,165 requirement rows,699 distinct tasks, and a10-row sample.

Seven-day dispatch readback found **21 scheduled events /98 requested slots**.
Actual scrape-job start metadata was inspected for all21 events; maximum
creation-to-scrape-start wait was72 seconds. The missing events' cause remains
unestablished. Source details and classification have made real progress;
strict publication has not advanced.

### Remaining acceptance blockers and next actions

1. Qualify source access with bounded low-429 canaries under the shared policy
   before resuming the699-task drain. Preserve the300-task ceiling and inspect
   persisted cohort progress after every invocation. The current response rate
   cannot support a completion claim or a reliable freshness SLO.
2. Requalify a historical retrieval interface or supported subdivision against
   original-parent controls. The78 targets remain inventory-unproven; no debt
   recovery is asserted. At the current60-second policy, even the candidate's
   smallest416-request batch cannot fit its1,620-second envelope. Its dated
   anchor, batching/checkpoint contract, and physical budgets all need review.
3. Preserve the user's strict publication decision. Cycles50/51 and65 expired
   obligations still prevent a new immutable generation. Consumer acceptance
   for a new generation and unchanged-input idempotency remain blocked behind
   evidence-backed historical recovery.
4. Install independently monitored dispatch/health execution and verify
   consecutive cycles before claiming sustained operation. Disabled downstream
   writers still require individual native-write qualification.

Private, Git-ignored captures and reproducible collectors are archived under
`docs/audits/2026-11-21-linkedin-remediation-evidence/`. Public workflow receipts
remain available through the run IDs above. The original ignored audit report
and the unrelated uncommitted enumeration worktree remain intact.

Before each dispatch re-read cycle/sequence, actionable work, leases, cooldown,
circuit, configuration, release SHA, and active/queued workflows. Use the
existing `linkedin-freehire-pipeline` global concurrency group.

Start manual scraper-only qualification with `http_attempt_limit=10` and
`runtime_seconds=120`; inspect persisted grants, canonical applications, task
states, and 429 rate. Repeat a small canary before choosing a larger bounded
batch. A 429 yields the run and extends the shared policy. Respect that state;
do not reset it or reset task counters. The ordinary 300-task ceiling remains.

## Historical target ledger

`linkedin_historical_targets.json` freezes six exact periods across every one
of the 13 original parent definitions, pinned by SHA-256 to unchanged
`recovery_parameters.json`. The Cartesian product defines **78 individually
identified scope-period targets**, not 65 debt rows.

H1–H3: specific remaining source boundary. Cycle56 observed 2,221 distinct IDs,
finished discovered details, and reportedly inserted 527 canonical jobs; it
does not establish exhaustive historical inventory. Every parent stopped at
offset 250. Guest endpoint time filters have no qualified historical upper
bound. DD sorting, interactive pagination, and work-mode facets have not
established an exhaustive alternative.

N1–N3: remaining recoverable search work with unproven inventory. These are
interval holes in completed window proof, not measured missed-job counts.
Any new continuity audit findings must be appended, preserving old targets.

The uncommitted all-parent enumeration candidate was inspected and preserved:
416/416/520 planned units, durable local checkpoints, evidence-only output,
unverified work-mode semantics, no ingestion/debt authority. Its frozen August
7 anchor now exceeds its 100-day horizon. It requires explicit requalification;
passing earlier tests or moving the anchor does not authorize execution.

No new expired-debt resolver is justified until qualified evidence exists. The
supported recovery design must take explicit debt IDs, prove exact parent and
interval containment, require page/observation and canonical outcomes, preserve
original intervals, and retain an auditable resolution receipt. Broad capped
searches alone cannot supply that proof.

## Health and sustained-operation criteria

`scripts/linkedin_health.py` measures requested versus recorded 7-day dispatches,
run-start metadata delay, covered-through age, classification pending/claim
age, actionable/leased work, and immutable publication age. Initial warning
thresholds are 80% dispatch delivery, 36-hour search coverage, 24-hour pending
classification/publication, and 30-minute classifier claims. These are explicit
operational thresholds, not claims of an already achieved SLO. Pending
classification age currently uses canonical `first_seen_at`; it is explicitly
labelled as a proxy because time entering pending status is not persisted.

Gate diagnostics report predecessor IDs, exact requirement/distinct-task/debt
counts, capped examples, and actual immutable generation metadata even after
upstream interruption. The compatibility view count is labelled
`current_view_rows`, not a fresh generation count.

Multiple consecutive completed cycles and independent dispatch monitoring are
still required. A watchdog running only when Actions dispatches cannot detect
its own total scheduling outage. Run the read-only health collector from a
separately monitored scheduler before claiming sustained dispatch reliability.
Run-start timestamps alone do not establish runner-job queue delay; the collector
also reads actual scrape-job start times. Neither establishes the cause of
missing schedule events. Analyzer/scorer/job-manager/resume workflows require
their own native-write qualification before enabling.
