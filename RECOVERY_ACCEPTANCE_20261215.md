# Recovery acceptance — December15,2026

## Current evidence, not a completion claim

Fresh identity-guarded native repeatable-read/read-only receipt:
`establish-20261215T070749Z.json` under
`docs/audits/2026-12-13-linkedin-continuation/` (ignored evidence archive).
Authority: database `jobs`, OID299919, system identifier7701229561420400865,
Proxmox CT337. Configuration revision10; selected cycle74/sequence74.

| Measure | Verified baseline before the new canary |
| --- | --- |
| Eligible details |1,081:1,077 pending +4retryable |
| Unsatisfied requirements |1,691 |
| Search |51 committed pages;0/13 scopes complete |
| Classifier / leases |0pending/processing/failed;0leases |
| Last completed declared coverage |December5,06:09:41UTC;cycle73 |
| Current74 manifest |December4,23:39:44UTC through December13,04:39:44UTC |
| Current74 dropped slices |None across all13 scopes |
| Historical barriers |failed50/51/71;78expired unresolved debt rows |
| Immutable publication |generation71;23,745rows;October9 publication |
| Source policy |closed circuit;60-second spacing;prior cooldown elapsed |

The current manifest overlaps the preceding declared frontier. It does **not**
establish coverage through its endpoint until legitimate search completion, nor
does a guest terminal empty page establish exhaustive historical inventory.
Even completing74 would leave its December13 endpoint behind the current time.
No debt/loss acceptance or fake completion was performed.

## What the elapsed time actually established

From December13,19:38:15UTC through December15,07:07:49UTC:

-66 tasks were newly admitted;47 tasks completed;0new confirmed-unavailable or
  failed-terminal tasks. Queue conservation is exact:1,062 +66 -47 =1,081.
-47completions /35.49wall-clock hours ≈1.32/hour. Net queue **growth** was19tasks.
  Sparse discovery during this interval is not a representative arrival forecast.
-The last scheduled worker `49413283230` did real work:18task applications and
  five search-page commits, with settled classification afterward. It reduced
  the queue1,090→1,081. That successful half-hour does not erase idle periods.
-Recorded details in this same period returned47×200 and35×429:57.3% response
  acceptance. At the currently enforced60-second start spacing, preserving this
  response mix would yield only about34.4successful details/hour **even if every
  request were a detail and there were no cooldowns, search, setup or idle time**.
  This is a conditional optimistic planning calculation, not a vendor quota or
  proof that future acceptance cannot improve.
-Only9/98 requested seven-day scheduled events were recorded in the new runner
  qualification. Observed scrape jobs start promptly once events exist; missed
  events and stopped supervision are distinct from request acceptance.
-The previous supervisor ended after an actual bounded source-retry failure,
  not its five-hour deadline. Its fourth worker `49163926246` failed on repeated
  detail429s; the subsequent scheduled worker `49217137461` did the same. A
  stop-on-any-failed-worker controller turns an ordinary persisted throttle into
  hours of idle time. This behavior was established from its retained final
  status artifact and actual worker exceptions.

## Explicit pass criteria

### 1. Enough useful throughput to catch up

For a72-hour planning horizon from this baseline:

- Net backlog reduction must average at least1,081/72 =**15.01tasks/hour**.
- The November13–22 reference contains5,992newly observed tasks/216hours =
  **27.74tasks/hour**. This is an observed reference, not a current-demand claim.
- To clear the current queue within72hours while servicing that reference demand,
  settlement capacity must average at least**42.75tasks/hour**, roughly1,026/day,
  with source/search/classifier/dispatch overhead included.
- Measure at least24consecutive wall-clock hours, including zero-progress runs,
  failures, cooldowns and missed dispatches. Report fixed-cohort settlements,
  new admissions, global queue balance, canonical applications/IDs/inserts and
  remaining retry/terminal failures separately. Failing rows are not drained work.

**Not established.** Current observed rates and response acceptance do not meet
this requirement. More dispatches can remove idle time but cannot manufacture
source acceptance. Batching under this shared limiter does not multiply physical
request capacity. The completed egress/crossover tests did not qualify sustained
independent capacity or canonical-applied throughput.

### 2. Continuous source-time coverage

- Complete74 with real scope/page evidence; retain its original windows/cursors.
- Start the next reviewed capture from the proven previous frontier with overlap,
  never seal time or a shifted anchor chosen to evade a horizon guard.
- Keep every unsearched or dropped interval visible; require no expired/truncated
  slice in any newly created no-gap manifest. Require freshness≤36hours after
  completion and no growing uncovered interval during normal operation.
- Resolve all original historical obligations using qualified scope/window/source
  evidence. Empty guest pagination at the known source boundary is insufficient
  to certify missing inventory. A supported exhaustive source/export/archive or
  empirically qualified exhaustive partition is still needed for that claim.

**Not established.** Older obligations remain and current search is unfinished.
The strict publication gate must continue to reject freshness/completeness claims.

### 3. Reliable delivery and bounded recovery from throttling

- Observe≥80% requested dispatch delivery over a rolling day and week, actual
  worker starts, no abandoned supervisor, and bounded recovery after429.
- Preserve source Retry-After/cooldown, task attempts/leases, challenge stop,
  exact cycle/configuration/release, physical caps and publication semantics.
- A classifier/API/setup/unknown failure must stop; a typed retry-exhausted source
  failure can wait and retry inside the original finite authorization envelope.

**Partially established.** Bounded GitHub-hosted dispatch works without a personal
token or local SSH. Long-term scheduling delivery remains unqualified. Production
consumer credential renewal still requires the owner-provided App integration;
runner credential expires January4,2027.

## Narrow supervision fix and qualification

Commit `4015f3e4015001d2230242462873f7c4a131aa94` adds an explicit, non-secret
`linkedin-execution-v1` artifact to the worker. Only the actual bounded search or
detail retry-exhaustion path attests `source_retry_exhausted=true` immediately
before raising the existing failure. Workflow failure remains failure.

The supervisor can now opt into at most**two** attested source-failure continuations
with a**30-minute minimum backoff**, also respecting any longer persisted cooldown.
It verifies exact run/SHA/cycle/sequence, a source-script-only scrape failure,
successful classification/watchdog and a healthy native diagnostic. Missing,
changed, untyped, setup, classifier, challenge, lease or unknown failures still
stop. The five-hour deadline,10source/10classifier invocation ceilings, combined
50physical requests/invocation,300task limit and three-no-progress stop remain.
There is no source-policy/counter reset or database migration.

256focused tests passed, including real CLI import behavior, typed/malformed
receipts, changed identity, unhealthy readback,30-minute wait and third-failure
refusal. Workflow lint and diff checks passed. Live SDK/API/configuration/native
state qualification `49484933519` passed on the reviewed release.

Fresh bounded supervisor:
https://github.com/zeroluck/job-scraper/actions/runs/49485090659

It pins74/74, revision10 and release4015f3e on
`fix/linkedin-attested-backoff-20261215`; first worker is49485134049.
Do not move that remote ref during qualification. Its launch around07:07UTC means
the exact original deadline is around12:07UTC, retained in the final evidence
artifact. Running it is not a completed throughput or continuity qualification.

## Decisions that follow from the evidence

1. Keep the current source pacing; qualify the finite supervisor backoff and
   retain its actual per-run results. Do not replay expired controllers blindly.
2. Treat42.75applied/settled tasks/hour and15.01net/hour as the explicit72-hour
   capacity gate against the stated reference, not an achieved result.
3. If the bounded shared-source test remains below that gate, establish a
   supported higher-throughput/exhaustive source or a genuinely qualified capacity
   change. The existing small parallel experiments do not provide that evidence.
4. Keep historical/source-time gaps and stale publication visible until proven
   recovered. No software-only retry change can retrieve provably deleted source
   history or turn capped pagination into an exhaustive inventory.

## First new live worker —07:41UTC

Worker `49485134049` completed all four jobs successfully on4015f3e. Native
readback at `2026-12-15T07:41:45Z` established:

-15task applications,15distinct canonical IDs,13canonical inserts. Classification
  settled all15 (14classifications and1metadata update);0leases and0pending/
  processing/failed classifier work at readback.
-Outstanding relevant tasks1,081→1,073;requirements1,691→1,674. Actual cumulative
  admission/settlement conservation from the original reference snapshot remains
  exact:1,062 +73new admissions -62completions =1,073. There are no new failed-
  terminal or confirmed-unavailable rows hidden in that balance.
-Search51→54committed pages;0/13completed scopes. Historical debt/publication
  remain unchanged. This is task progress, not a new coverage frontier.
-The complete workflow took33m59s:26.48applications/hour and14.12net relevant
  tasks/hour in this short invocation. The latter is just below the baseline
  15.01net/hour requirement;26.48applications/hour is below42.75/hour reference-
  demand capacity. A productive half-hour is not24-hour qualification.
-Artifact16856105098 contains the exact receipt for run49485134049, cycle74/74,
  reviewed4015f3e SHA, `outcome=rate_limited`, `step_outcome=success`, and
  `source_retry_exhausted=false`. The cooldown/runtime checkpoint is correctly
  distinguished from genuine retry exhaustion. The new30-minute failure-backoff
  path is offline-tested but has not yet been exercised by a live exhausted
  worker in this new supervisor; do not claim otherwise.
-Supervisor49485090659 reconciled this worker and dispatched49490222784. It
  remains within its original bounded window; its remote reference is unchanged.

Retained receipts: `github-run-49485134049.json` and
`establish-20261215T074146Z.json` in the ignored continuation audit directory.
