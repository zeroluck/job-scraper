# LinkedIn multi-runner budget test results

Observed: 2026-12-13, 02:32–02:41 UTC (2026-12-12 in America/New_York).
Harness commit: `a96d3eea534653484680f008724f306b16ca6881`.
Branch: `test/linkedin-egress-budget-20261212`; not merged or deployed.

## Decision

**Do not enable production per-runner budgets from these results.** The initial
two-runner feasibility screen succeeded, but the subsequent comparison failed
the qualification stop rule: both distinct paired egress addresses received 429
on their first source requests. Both runners stopped. A subsequently requested
same-runner quantitative comparison is recorded below.

A new runner did not reliably provide a usable fresh budget. These observations
do **not** establish that all addresses share one bucket, nor disprove the
possibility of independently usable budgets on some addresses/ranges. They do
reject treating an arbitrary new GitHub runner as reliably independent capacity.

## Executed experiments

All requests used the guest search endpoint, fixed `software engineer` /
`United States` / `r86400` parameters, the same user agent, no supplied cookies, no proxies,
no redirects and no transport retries. Each worker had a 60-second minimum
start-to-start interval and stopped on its first 429. Paired runners synchronized
their initial requests and used disjoint page indices. Public egress was checked
before every source request. Existing production circuit/cooldown state was
read before registration and every request; no state was reset.

| Test | Runner IP | Source responses | Valid cards | Stop |
| --- | --- | --- | --- | --- |
| Two-runner smoke, worker 0 | `3.42.157.193` | 200, 200 | 20 | 2-attempt cap |
| Two-runner smoke, worker 1 | `3.41.210.136` | 200, 200 | 20 | 2-attempt cap |
| Single-runner control | `20.115.78.65` | 200, 200, 429 | 20 | First 429 |
| Larger paired arm, worker 0 | `172.202.111.152` | 429 | 0 | First 429 |
| Larger paired arm, worker 1 | `68.154.79.19` | 429 | 0 | First 429 |

Total: **9 physical LinkedIn requests, 6 HTTP 200, 3 HTTP 429**. Every 200 had
10 parsed job entity URNs. Card counts are observations, not canonical task
completions; overlap across tests is expected. No detail endpoint requests or
canonical applications occurred.

The smoke pair's first starts were 0.161s apart; their subsequent per-worker
starts were approximately 60.03s and 60.04s later. Thus actual parallel access
worked in that window; this was not serialized through the production limiter.
The larger pair's initial starts were 0.085s apart and both were throttled.

The control 429 at `02:38:18.606606Z` was followed by the pair at
`02:41:01.525201Z` and `02:41:01.609769Z`. None of the three 429 responses
contained `Retry-After` in the retained headers. All had identical body SHA256:
`7f21baf22d7ae7f8481decf0db0d6768cf061515e5b489d179cb22bcdc8739ff`.
No 403/999 or original-detector challenge was observed.

## Evidence

- Smoke: https://github.com/zeroluck/job-scraper/actions/runs/49056740898
- Single control: https://github.com/zeroluck/job-scraper/actions/runs/49057060047
- Larger pair: https://github.com/zeroluck/job-scraper/actions/runs/49057460801

Each run has `egress-result-<worker>` artifacts containing `ready.json` and
`result.json`, including public IP, release SHA, policy snapshot, timestamps,
response headers, body hash, parsed job URNs and explicit stop reason. Retention
is seven days. A successful Actions conclusion means the bounded probe ran;
**it does not mean source qualification succeeded**. The results above are
transcribed from downloaded JSON receipts, not inferred from workflow status.

Local copies are under the approved temporary directory:
`/var/folders/yz/h41k1jb943d4xnnbgdbkf2sc0000gn/T/opencode/egress-<run_id>-<worker>/`.

## Scope and limitations

- This was an evidence-only transport feasibility test. It deliberately used
  isolated per-process caps rather than the not-yet-implemented per-egress DB
  grants. The workflow-wide existing concurrency group excluded ordinary
  pipeline workflows during each experiment. No production request-grant,
  feedback, job, requirement, debt or publication writes were made by the probe.
  Therefore these attempts are in experiment artifacts, not production grant
  accounting. The harness must not be used as an ingestion replacement.
- Two per-runner attempts constituted the initial smoke screen. The larger
  test authorized up to ten per runner, but source stop conditions prevented
  reaching that ceiling. The 300-attempt/multi-day qualification was not run:
  continuing after both buckets throttled would violate the proposed stop rule.
- This is decisive against **activating this tested configuration**, not a
  statistically decisive identification of LinkedIn's rate-limit key. The
  successful and throttled tests used different egress addresses and successive
  windows; provider/range reputation, inherited address history, endpoint state,
  geography and time effects remain confounders. Public echo IP is an observed
  egress identity, not direct proof of the address seen by LinkedIn.
- Each runner reused a Requests session, which can retain source-set guest
  cookies. No account/authentication cookies were supplied. Request-cookie
  telemetry was not recorded, so these results cannot isolate IP from guest
  session effects.
- Only search was exercised. No detail-drain, canonical-writer throughput,
  staging, fairness, full-day yield or historical recovery claims follow.
- The fixed page offsets advance by 25 while responses contained ten cards.
  These are diagnostic disjoint offsets, not exhaustive enumeration or coverage
  proof. The paired and single arms also do not exhaust the same page set due
  to early stops; do not calculate a causal throughput multiplier from them.
- The source circuit check cannot stop a sibling instantaneously on denial;
  Actions matrix fail-fast is the cross-runner stop mechanism. No denial occurred.

## Next implementation decision

Proceed with independent dispatch repair, fixed-cohort backpressure, lease-aware
batching, durable staging and shared-limiter parallel correctness. These do not
depend on reliable fresh runner budgets. Keep per-egress production activation
disabled. A future approved experiment needs stable preallocated egress cohorts,
matched endpoint/task mixes and repeated time-balanced observations; it must not
replace throttled runners to seek unblocked addresses.

Focused local tests passed for request-cap enforcement/valid-card capture,
first-429 no-retry behavior and challenge failure for matrix cancellation.
No production database migration or strict publication contract change occurred.

## Quantitative follow-up: same-runner crossover

Run: https://github.com/zeroluck/job-scraper/actions/runs/49063590894

Source observations: 2026-12-13 04:02:37–04:04:37 UTC.
Harness: `7273f7f62000dbc3d4f8c997a107c1904144b191`.

### Design

Keep **the same two runner jobs and observed public IPs** throughout the test.
Alternate twelve one-minute slots between:

- `serial`: one eligible runner may send, alternating ownership. This models
  two workers with one aggregate request/minute, not a single fixed-IP baseline.
- `parallel`: both runners may send, with independent one-request/minute caps.

Each arm has six planned one-minute windows. Total allowance: six serial plus
twelve parallel requests, eighteen combined, at most nine per runner. Preserve
the original first-429 stop rule for each address, including future slots;
never replace a stopped runner. Clear guest cookies before every request.
Offsets remain below 250, with some repeated diagnostic offsets. This measures
valid search-response yield, not exhaustive inventory or detail-task drainage.

One earlier queued run, `49063500309`, was cancelled **before any job started**
to bound offsets below the known pagination boundary. It supplied no source
observations and is excluded from counts. The executed comparison waited for
the existing publication-pipeline concurrency group to become available.

### Actual timeline

| UTC start | Arm | Worker/IP | Outcome | Valid cards |
| --- | --- | --- | --- | --- |
| 04:02:37.155179 | Serial | 0 / `135.119.37.130` | 200 | 10 |
| 04:03:37.270682 | Parallel | 1 / `40.78.21.18` | 200 | 10 |
| 04:03:37.765284 | Parallel | 0 / `135.119.37.130` | 429; stop worker 0 | 0 |
| 04:04:37.578508 | Serial | 1 / `40.78.21.18` | 429; stop worker 1 | 0 |

Every address returned one valid page, then 429 on its second request about
60 seconds later. The simultaneous parallel requests were 0.495 seconds apart.
One succeeded while the other throttled: behavior was heterogeneous, consistent
with address/session/backend-specific conditions, but not proof of a per-IP key.
Successful responses reported `prod-lor1`; the two 429s reported `prod-lva1`
and `prod-ltx1`, adding a backend-routing confounder.

### Quantified outcome

| Metric | Serial/shared-rate arm | Parallel/independent-rate arm |
| --- | ---: | ---: |
| Planned request allowance | 6 | 12 |
| Physical requests actually sent | 2 | 2 |
| Valid HTTP 200 responses | 1 | 1 |
| HTTP 429 responses | 1 | 1 |
| Valid card observations | 10 | 10 |
| Distinct job IDs within arm | 10 | 10 |
| Requests not attempted after stop | 4 | 10 |

**Observed fixed-plan yield multiplier: 1.00×; improvement: 0%.** Doubling the
permitted parallel rate produced no additional valid pages/cards in this run.
Both arms had 50% observed 429s (1/2), and neither runner completed its nine-call
allowance. Both stopped after about two minutes of source observations; six
minutes of sustained work per arm were **not** observed. Using the six planned
minutes as a policy-denominator yields 1/6 valid response/minute for each arm,
including zero work after stopping. This is a fixed-plan stopped yield, not a
qualified steady-state source rate or a basis for daily capacity predictions.

Sample uncertainty is large: the Wilson 95% interval for a 1/2 response success
fraction is approximately 9.5–90.5%, even before temporal/backend dependence.
Thus 1.00× is the observed result, not a precise estimate of the long-run causal
speedup. Do not claim this small stopped experiment statistically rules out 2×.

Across all four executed experiments: **13 physical requests, eight valid 200
responses and five 429s**, from seven observed addresses. These pooled counts
describe heterogeneous tests, not independent identically distributed trials.

### Operational answer

- **Can two runners fetch concurrently? Yes**, directly observed in the smoke
  test and again with mixed 200/429 responses in the crossover.
- **Does this tested two-runner/60-second-per-IP configuration measurably improve
  usable search yield? No observed improvement: 1.00×, 0% gain**, with early
  throttling and inadequate evidence for sustained operation.
- **Is 2× sustainable production capacity established? No.** Tasks drained/24h
  remains unmeasured; no detail fetches or canonical applications were tested.
- **Is universal per-IP independence disproved? No.** The test bounds what was
  actually achieved and rejects immediate activation, not every future design.

Reproduce the summary from downloaded `egress-result-0`/`egress-result-1`:

```sh
python3 scripts/summarize_egress_crossover.py worker-0/result.json worker-1/result.json
```

The summarizer verifies matching run/SHA/start/windows, distinct observed IPs,
counts unattempted opportunities separately from failed requests, and refuses to
divide by a zero serial yield. Five focused local checks pass, including the
18-request schedule envelope and fixed-window/zero-yield summary behavior.
