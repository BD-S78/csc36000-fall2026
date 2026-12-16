# Individual report: use case 3 — AI wildlife labeling

**Report due: December 16, 2026, at 6:30 p.m.** Submit it on the main branch of your group's repository.

- Student name: Bryan Dong
- Group: Group 6
- Repository checkout commit: 288d483
- Final exam choice: multiple-choice quiz


## 1. My use case and its required outcomes

Two departments share an image-labeling service for four photographs. Department Alpha adds `bird`; Department Beta adds `wetland`. A request handler accepts each submission, an AI worker returns the department's fixed label, three storage nodes keep copies of the four records (12 copies total), and a separate archive reader records each completed labeling.

The service must:

1. **Normal service:** return a fresh result (`status=completed` and `write_acknowledged=true`) for all 60 submissions within 15 s.
2. **During failure:** return a fresh result for at least 95% of offered submissions within 15 s; the rest must fail explicitly within the same limit, with nothing pending.
3. **Data and recovery:** after recovery, keep both `bird` and `wetland` on all 12 copies, and archive each unique completion exactly once, including duplicate delivery.

The lab uses fixed labels, so it tests timing, storage reconciliation, and duplicate handling, not image analysis. Exact requirements are in `final_project/use_cases/use_case_3.md`.

| Required outcome | Schedule or probe | Met / not met / not demonstrated | Evidence and explanation |
| --- | --- | --- | --- |
| Normal: all 60 fresh, acknowledged, ≤15 s | Healthy baseline | **Met** | [P/00](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/00-baseline/summary.json): 60/60, p95 0.41 s, max 0.42 s (limit 15 s). |
| Failure: ≥95% fresh, acknowledged, ≤15 s; rest explicit; no pending | 16 protected schedules | **Met with protections; not met without** | 14×60/60; 2×59/60 = 98.3%, worst completed 11.2 s, each with one explicit `overloaded` at 2.5 s, `pending=0` ([P/11](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/11-network-split-then-duplicate-events-then-slow-documents/summary.json), [P/14](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/14-duplicate-events-then-network-split-then-slow-documents/summary.json)). Unprotected: 41–53/60 on schedules containing `slow-documents`; 60/60 otherwise. See §5. |
| Data: both labels on all 3 nodes × 4 photos | Baseline + every schedule | **Met** | 12/12 in all 32 runs; example [P/01](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/01-network-split/summary.json). |
| Archive: each unique completion once, including duplicates | Baseline + duplicate probe + all schedules | **Met** | 105 published → 60 archived, 45 suppressed ([probe](submission_evidence/use_case_3/run-20261203-034416-dcef14/summary.json)); archive equals completions in every schedule. |
| Essential: conflict resolution and replication under partition | `network-split` | **Met** | [P/01](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/01-network-split/summary.json): 60/60 acknowledged, 12/12 labels. |
| Essential: idempotency under duplicate delivery | `duplicate-events` + QUEUE | **Met** | `inbox on`: 60 archived; `inbox off`: 105 ([on](submission_evidence/use_case_3/run-20261203-034416-dcef14/summary.json), [off](submission_evidence/use_case_3/run-20261203-034416-e7e6c2/summary.json)). |
| Nothing pending at 60 s | All runs | **Met** | `pending_requests=0` in baseline and all 32 matrix runs. |

## 2. Storage and coordination decisions

I changed five settings one at a time — partition placement, request routing, leader replication, write completion, and conflict resolution — and ran each healthy and under `network-split`. The other five topics are discussed and left at their defaults because they do not decide label survival here. Healthy runs looked identical, which is the point: a setting that looks free when nothing is broken is what decides behavior during a fault.

| Topic | My choice | Alternative or relevance | Tradeoff and evidence |
| --- | --- | --- | --- |
| Partitioning | `HASH_MOD` (default) | `DIRECTORY` pins each photo to a node | Both produced 60/60 acknowledged and 12/12 labels, healthy and under split. No observable benefit from pinning, so I keep the default rather than concentrate records. [Healthy](submission_evidence/use_case_3/run-20261203-033129-592bae/summary.json) · [Split](submission_evidence/use_case_3/run-20261203-033205-ca1a15/summary.json) |
| Request routing | `FORWARD` (default) | `CLIENT_AWARE` contacts the owner directly | Identical results (60/60 acknowledged, 12/12 labels). No observable benefit; `FORWARD` keeps the two-department entry paths that actually exercise the conflict. [Healthy](submission_evidence/use_case_3/run-20261203-033129-54fbb5/summary.json) · [Split](submission_evidence/use_case_3/run-20261203-033205-d244d9/summary.json) |
| Leader replication | `MULTI_LEADER` (case default) | `SINGLE_LEADER` | Under split, `SINGLE_LEADER` acknowledged only 39/60 (21 write failures); `MULTI_LEADER` acknowledged 60/60. Multi-leader is what keeps both sides writable during the partition. [Healthy](submission_evidence/use_case_3/run-20261203-033129-2a3994/summary.json) · [Split](submission_evidence/use_case_3/run-20261203-033205-99b846/summary.json) |
| Replication | `STATE` (default) | `LOG`, `LOG_WITH_SNAPSHOT` | Not central to label survival here: the final value is decided by conflict resolution, not by how copies catch up. Not tested; no benefit claimed. |
| Write completion | `ACK_ONE` (case default) | `ACK_ALL`, `ACK_QUORUM` | Under split, `ACK_ALL` acknowledged only 15/60 (45 write failures); `ACK_ONE` acknowledged 60/60. Stronger confirmation costs availability exactly when the service needs it. [Healthy](submission_evidence/use_case_3/run-20261203-033129-2e3f6a/summary.json) · [Split](submission_evidence/use_case_3/run-20261203-033205-8b1a73/summary.json) |
| Conflict resolution | `OP_CRDT` | `APP_RECONCILE` (replacement), `STATE_CRDT` | The core decision. `APP_RECONCILE` lost `wetland` on all 12 copies; `OP_CRDT` kept `bird,wetland` on all 12. [Broken default](submission_evidence/use_case_3/run-20261203-033010-813f4c/summary.json) · [Fixed](submission_evidence/use_case_3/run-20261203-033033-1a56d8/summary.json) |
| Processing guarantees and resume | `AT_LEAST_ONCE` + `LOG` (defaults) | `AT_MOST_ONCE`, `EXACTLY_ONCE`; `SNAPSHOT` | Not central: the one-step storage run is separate from label merge and archive deduplication. Not tested; no benefit claimed. |
| Session models | `NO_SESSION` (default) | `READ_OWN_WRITES`, `MONOTONIC_READS` | Not central: the 56 read mismatches are expected because a merged value differs from one writer's input. Session promises do not change the merged set. |
| Leader election | `RAFT_STYLE` (default) | `BULLY`, `RING` | Runs at setup and on connectivity change, not per request. Not central here; no observable effect tested. |
| Atomic commit | `SINGLE_KEY_ONLY` (default) | `TWO_PC`, `SAGA` | Case 3 does not execute the two-record transaction. Changing this setting would not merge labels or deduplicate the archive. |

## 3. Messaging and streaming

The two messages in this design are different. A request message carries one department's submission for one photograph, and the AI worker consumes it. A completion notice carries the generated label and the event identity, and the archive consumes it. The required activity is `archive`; no metrics, memory, or usage view is required for this case. The three transports below used the same workload, storage settings, and `inbox on`.

| Configuration | Purpose and activities | Result and evidence | Benefit / cost |
| --- | --- | --- | --- |
| DIRECT events | Archive called directly after the local result | [60/60 completed, 60/60 acknowledged, 12/12 labels, p95 0.43 s](submission_evidence/use_case_3/run-20261203-033033-1a56d8/summary.json) | Simplest; caller waits for the archive; no retained history; the `duplicate-events` fault does not exercise a broker path |
| QUEUE events | Archive consumes from a queue; finished work is removed | [60/60, 60/60 acknowledged, 12/12 labels, p95 0.41 s](submission_evidence/use_case_3/run-20261203-034205-4e4874/summary.json) | Decouples the caller from the archive; supports the one required reader; exercises duplicate delivery; no replay |
| STREAM events | Archive consumes from a retained log with its own cursor | [60/60, 60/60 acknowledged, 12/12 labels, p95 0.41 s, `retained_events=60`](submission_evidence/use_case_3/run-20261203-034205-b33dcc/summary.json) | Independent readers and replay are possible; retains 60 records and adds cursor/retention state |

### Getting requests to the AI worker

I compared the same workload with requests delivered directly, through a queue, and through a stream. All three met the 15 s budget and preserved both labels.

| Request path | Result | Cost |
| --- | --- | --- |
| DIRECT | [60/60, 60/60 acknowledged, p95 0.43 s](submission_evidence/use_case_3/run-20261203-034231-c10a3a/summary.json) | No broker; the caller owns dispatch |
| QUEUE | [60/60, 60/60 acknowledged, p95 0.73 s](submission_evidence/use_case_3/run-20261203-034231-d00918/summary.json) | Extra wait for a consumer; a queue does not add worker capacity |
| STREAM | [60/60, 60/60 acknowledged, p95 0.73 s, 60 retained](submission_evidence/use_case_3/run-20261203-034231-7db685/summary.json) | Extra wait plus retained request records |

**Recommendation:** deliver requests **DIRECT** (lowest latency; queueing buys nothing at this scale) and completion notices through **QUEUE with `inbox on`**. QUEUE supports the single archive reader, removes finished work, and makes duplicate suppression demonstrable. STREAM would add retention and cursor state that case 3 does not require.

**Duplicate delivery.** With QUEUE and `inbox on`, the fault published 105 copies (60 originals + 45 duplicates) but the archive kept 60 records and suppressed 45 duplicates. With `inbox off`, the archive kept 105 records, including 45 repeated records for the same event identities. That is the difference between meeting and failing the exactly-once archive requirement. [inbox on](submission_evidence/use_case_3/run-20261203-034416-dcef14/summary.json) · [inbox off](submission_evidence/use_case_3/run-20261203-034416-e7e6c2/summary.json)

**Surge.** A `surge` starting at 5 s offered **150** submissions (60 base + 90 extra). **118 completed** with acknowledged writes and both labels survived; **32 were rejected as overloaded** by worker capacity. No request timed out and nothing was left pending. The case's 95% failure target does not apply to surge because surge is not in case 3's assessed menu, but the result shows the capacity limit: **2 AI runners × 2 concurrent = 4 computations**, and the extra demand exceeded it. [surge](submission_evidence/use_case_3/run-20261203-034258-9dfb23/summary.json)

Because the final design uses QUEUE, I performed the smaller stream comparison the project allows. The STREAM run showed two things: (1) **independent readers** — archive and metrics each had their own cursor and zero lag; and (2) **retention** — 60 records remained available, with none removed because retention was not exceeded. Replay was not required for case 3. [two-reader STREAM](submission_evidence/use_case_3/run-20261203-034450-d1ea9d/summary.json)

## 4. My three problems and predictions

| Problem | What happens and why it matters | CLI name | My prediction |
| --- | --- | --- | --- |
| A | A network partition isolates storage node `n2` from `n0`/`n1`. The two departments can write to different copies, so the copies diverge; after recovery they must merge without losing either label. | `network-split` | Final labels stay `bird,wetland` on all 12 copies because of `OP_CRDT`. Acknowledgment should stay high because `MULTI_LEADER` + `ACK_ONE` let each side write locally, but a key whose owner is unreachable could still fail. |
| B | Document preparation adds 3 seconds to 65% of tasks and holds worker capacity longer. With a 15 s budget and only 4 concurrent computations, a burst can still queue or overload. | `slow-documents` | Most requests still finish within 15 s when this runs alone. The risk is queueing and overload when it overlaps the other faults, because the workers are held longer. |
| C | Broker publication creates two copies with the same event identity. Without suppression, the archive appends a second record for one logical completion. | `duplicate-events` | With `inbox on`, the archive stays at one record per event and labels are unaffected. Without `inbox`, the archive would exceed 60 records. |

## 5. Experiments and evidence

**Commands (run from the supplied course checkout):**

```powershell
# U — unprotected (no request middleware)
python final_project/distributed_ai_lab.py matrix --use-case 3 `
  --problems network-split slow-documents duplicate-events --duration 60s `
  --requests 60 --rate 3 --event-use archive `
  --conflicts OP_CRDT --inbox on `
  --messaging-streaming QUEUE --messaging-use events

# P — protected (same settings, plus this chain)
python final_project/distributed_ai_lab.py matrix --use-case 3 `
  --problems network-split slow-documents duplicate-events --duration 60s `
  --requests 60 --rate 3 --event-use archive `
  --conflicts OP_CRDT --inbox on `
  --messaging-streaming QUEUE --messaging-use events `
  --mitigation deadline --mitigation queue --mitigation retry `
  --mitigation circuit-breaker --mitigation attempt-timeout `
  --deadline 14s --queue-limit 30 --max-attempts 3 --attempt-timeout 5s `
  --backoff exponential --jitter on --breaker-threshold 5 --breaker-cooldown 2s
```

- **U** = [matrix-20261203-034832-9fa48d](submission_evidence/use_case_3/matrix-20261203-034832-9fa48d)
- **P** = [matrix-20261203-034949-ebc227](submission_evidence/use_case_3/matrix-20261203-034949-ebc227)

Each matrix has 16 child folders named `00-baseline`, `01-network-split`, `02-slow-documents`, `03-duplicate-events`, and so on; the child `config.json` records that schedule's exact faults. Resource settings in both matrices: 2 AI runners × 2 concurrent = 4 computations, 4 application workers, 30-slot queue, 200 pending, 3 partitions, 2 consumers, 3 attempts — all inside the project budget.

| Schedule | Prediction | Without protections: outcome and evidence | With protections: outcome and evidence |
| --- | --- | --- | --- |
| No problem | Pass | 60/60 acknowledged, p95 0.41 s, 12/12 labels [U/00](submission_evidence/use_case_3/matrix-20261203-034832-9fa48d/00-baseline/summary.json) | 60/60 acknowledged, p95 0.41 s, 12/12 labels [P/00](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/00-baseline/summary.json) |
| A `network-split` | Labels merge; writes mostly succeed | 60/60 acknowledged, 12/12 labels [U/01](submission_evidence/use_case_3/matrix-20261203-034832-9fa48d/01-network-split/summary.json) | 60/60 acknowledged, 12/12 labels [P/01](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/01-network-split/summary.json) |
| B `slow-documents` | Capacity-bound; some failures | **41/60, 19 `overloaded`**, p95 3.39 s (completions only) [U/02](submission_evidence/use_case_3/matrix-20261203-034832-9fa48d/02-slow-documents/summary.json) | **60/60**, p95 10.82 s, 12/12 labels [P/02](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/02-slow-documents/summary.json) |
| C `duplicate-events` | Archive dedupes; requests unaffected | 60/60, 105 published → 60 archived [U/03](submission_evidence/use_case_3/matrix-20261203-034832-9fa48d/03-duplicate-events/summary.json) | 60/60, 105 published → 60 archived, 45 suppressed [P/03](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/03-duplicate-events/summary.json) |
| A→B | B dominates; rejections | **45/60, 15 `overloaded`** [U/04](submission_evidence/use_case_3/matrix-20261203-034832-9fa48d/04-network-split-then-slow-documents/summary.json) | **60/60**, p95 8.85 s [P/04](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/04-network-split-then-slow-documents/summary.json) |
| B→A | Same as A→B; split does not add failures | **41/60, 19 `overloaded`** [U/06](submission_evidence/use_case_3/matrix-20261203-034832-9fa48d/06-slow-documents-then-network-split/summary.json) | **60/60**, p95 10.82 s [P/06](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/06-slow-documents-then-network-split/summary.json) |
| A→C | Both are caller-invisible here | 60/60 [U/05](submission_evidence/use_case_3/matrix-20261203-034832-9fa48d/05-network-split-then-duplicate-events/summary.json) | 60/60, 91 published → 60 archived [P/05](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/05-network-split-then-duplicate-events/summary.json) |
| C→A | Both are caller-invisible here | 60/60 [U/08](submission_evidence/use_case_3/matrix-20261203-034832-9fa48d/08-duplicate-events-then-network-split/summary.json) | 60/60 [P/08](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/08-duplicate-events-then-network-split/summary.json) |
| B→C | B dominates | **41/60, 19 `overloaded`** [U/07](submission_evidence/use_case_3/matrix-20261203-034832-9fa48d/07-slow-documents-then-duplicate-events/summary.json) | **60/60** [P/07](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/07-slow-documents-then-duplicate-events/summary.json) |
| C→B | B dominates | **45/60, 15 `overloaded`** [U/09](submission_evidence/use_case_3/matrix-20261203-034832-9fa48d/09-duplicate-events-then-slow-documents/summary.json) | **60/60** [P/09](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/09-duplicate-events-then-slow-documents/summary.json) |
| A→B→C | B dominates; C invisible to caller | **45/60, 15 `overloaded`** [U/10](submission_evidence/use_case_3/matrix-20261203-034832-9fa48d/10-network-split-then-slow-documents-then-duplicate-events/summary.json) | **60/60** [P/10](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/10-network-split-then-slow-documents-then-duplicate-events/summary.json) |
| A→C→B | B starts last, so less overlap | **53/60, 7 `overloaded`** [U/11](submission_evidence/use_case_3/matrix-20261203-034832-9fa48d/11-network-split-then-duplicate-events-then-slow-documents/summary.json) | **59/60 (98.3%)**, 1 explicit `overloaded` [P/11](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/11-network-split-then-duplicate-events-then-slow-documents/summary.json) |
| B→A→C | B starts first, so full overlap | **41/60, 19 `overloaded`** [U/12](submission_evidence/use_case_3/matrix-20261203-034832-9fa48d/12-slow-documents-then-network-split-then-duplicate-events/summary.json) | **60/60** [P/12](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/12-slow-documents-then-network-split-then-duplicate-events/summary.json) |
| B→C→A | B starts first, so full overlap | **41/60, 19 `overloaded`** [U/13](submission_evidence/use_case_3/matrix-20261203-034832-9fa48d/13-slow-documents-then-duplicate-events-then-network-split/summary.json) | **60/60** [P/13](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/13-slow-documents-then-duplicate-events-then-network-split/summary.json) |
| C→A→B | B starts last, so less overlap | **53/60, 7 `overloaded`** [U/14](submission_evidence/use_case_3/matrix-20261203-034832-9fa48d/14-duplicate-events-then-network-split-then-slow-documents/summary.json) | **59/60 (98.3%)**, 1 explicit `overloaded` [P/14](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/14-duplicate-events-then-network-split-then-slow-documents/summary.json) |
| C→B→A | B starts second, partial overlap | **45/60, 15 `overloaded`** [U/15](submission_evidence/use_case_3/matrix-20261203-034832-9fa48d/15-duplicate-events-then-slow-documents-then-network-split/summary.json) | **60/60** [P/15](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/15-duplicate-events-then-slow-documents-then-network-split/summary.json) |

**How to read this table.** A schedule passes only if at least `ceil(0.95 × 60) = 57` offered requests get a fresh, acknowledged result within 15 s, every remaining request gets an explicit failure within the same limit, nothing is pending, and all 12 label copies survive.

- **Unprotected:** every schedule containing `slow-documents` fails: 41/60 (68%), 45/60 (75%), or 53/60 (88%), all below 57. The failures are immediate `overloaded` rejections from a busy AI runner (`runner_rejections` equals `overloaded` in every case), not timeouts. Schedules without `slow-documents` pass 60/60.
- **Protected:** 14 schedules pass 60/60; two pass 59/60 (98.3%), each with one explicit `overloaded` at 2.5 s and `pending=0`. The chain adds no capacity — runner collisions still occur (27 in P/02) — but `retry` inside the queue lets a rejected request keep its slot and succeed on the next attempt.
- **The p95 trap:** unprotected p95 (3.3–3.4 s) looks lower than protected p95 (4.4–10.8 s) only because it excludes the 7–19 rejected requests. Counting only completions hides the failures.
- **Order matters through overlap.** `A→B` and `B→A` differ only because `slow-documents` starts at 10 s versus 5 s (45/60 versus 41/60 unprotected); the split itself does not fail writes under `MULTI_LEADER` + `ACK_ONE`, and the §4 caveat about an unreachable owner never fired. `slow-documents` starting at 15 s loses 7; starting at 5 s loses 19. `duplicate-events` never changes caller outcomes, because QUEUE + `inbox on` absorbs it.

## 6. Protection order

The chain runs outermost first. The changed-order test at the end shows why `retry` must sit inside the queue.

**Chosen chain (first is outermost):**

```text
deadline(14s) → queue(30) → retry(3, exponential, jitter) → circuit-breaker(5, 2s) → attempt-timeout(5s) → AI worker
```

- **deadline** sees the whole operation and measures from the original arrival (engine line 282: `job.arrived + deadline - now`). It is the promise to the caller: no result after 14 s, leaving 1 s of margin under the 15 s requirement.
- **queue** bounds admission at 4 application workers with 30 waiting slots (limit 60). It limits how many requests are in flight; it does not by itself prevent a request from landing on a busy AI runner, which is why retry is needed.
- **retry** gets up to 3 attempts with exponential backoff and jitter. It is what converts a `runner_rejections` outcome ("selected runner has no free work slot") into a short wait and a later success. Retry is safe here because `OP_CRDT` merges labels idempotently and `inbox on` suppresses duplicate archive effects.
- **circuit-breaker** opens after 5 transient failures on a worker for 2 s, so the chain stops hammering a worker that is failing.
- **attempt-timeout** limits each single attempt to 5 s. It is inside retry, so each attempt gets its own 5 s rather than sharing one budget.

**Why the order is defensible.** If `deadline` were inside the queue, a request could sit in the queue and only then discover that its budget was already gone. If `attempt-timeout` were outside `retry`, one 5 s budget would cover all attempts together, so a slow first attempt would leave no room to retry. If `retry` were outside `queue`, a retry would re-enter admission instead of keeping its slot — which is the change tested below.

**Changed order (same settings, only `retry` and `queue` swapped):**

```text
deadline(14s) → retry(3, exponential, jitter) → queue(30) → circuit-breaker(5, 2s) → attempt-timeout(5s) → AI worker
```

| Schedule | Chosen order | Changed order | Difference |
| --- | --- | --- | --- |
| A→B (`network-split@5s`, `slow-documents@10s`) | 60/60, p95 8.85 s, 13 retries, 13 runner rejections [P/04](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/04-network-split-then-slow-documents/summary.json) | **56/60, 4 `overloaded`**, p95 9.25 s, 18 retries, 22 runner rejections [run](submission_evidence/use_case_3/run-20261203-035131-4d391d/summary.json) | Changed order fails: retrying outside the queue re-enters admission and amplifies contention |
| A→B→C (`network-split@5s`, `slow-documents@10s`, `duplicate-events@15s`) | 60/60, p95 8.85 s [P/10](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/10-network-split-then-slow-documents-then-duplicate-events/summary.json) | **56/60, 4 `overloaded`** [run](submission_evidence/use_case_3/run-20261203-035131-a0951b/summary.json) | Same failure as A→B; `duplicate-events` adds nothing on the caller path |
| C→A→B (`duplicate-events@5s`, `network-split@10s`, `slow-documents@15s`) | 59/60, p95 4.39 s, 4 retries [P/14](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/14-duplicate-events-then-network-split-then-slow-documents/summary.json) | 59/60, p95 4.60 s, 5 retries [run](submission_evidence/use_case_3/run-20261203-035131-0ab70b/summary.json) | Almost no change: `slow-documents` starts at 15 s, so there is little contention for retry to amplify |

**What actually changed.** In the chosen order, `retry` is *inside* `queue`: a request that is admitted keeps its queue slot across attempts, so at most four requests compete for the four AI-runner slots. In the changed order, `retry` is *outside* `queue`: a request releases its slot during backoff, another request enters, and the retrying request then re-enters admission behind it. The same four slots are shared by more contenders over time, so runner collisions increased from 13 to 22 and four requests used all three attempts and ended `overloaded`. This is retry amplification: retries add work exactly when the system is already saturated.

**Which budget expires first.** With the chosen order, a request holds its slot while it retries, so the queue wait is bounded and the 14 s `deadline` covers queueing plus retries. With the changed order, retries happen before admission and consume that same 14 s budget; a request can spend its budget cycling through the queue without ever getting a slot. In these runs the three-attempt limit expired first (four requests ended `overloaded`); with a tighter deadline, the deadline would expire first. The direction is consistent: retry belongs inside the queue.

## 7. Recovery and streaming investigation

**1. Independent readers and retention (STREAM).** With `--event-use archive --event-use metrics --messaging-streaming STREAM`, the archive and metrics readers each kept an independent cursor per partition (positions 60/57/59 on partitions 0/1/2), all with zero lag, and 60 records remained retained. QUEUE, by contrast, removes a record after processing, so it supports one reader and no replay. [two-reader STREAM](submission_evidence/use_case_3/run-20261203-034450-d1ea9d/summary.json)

**2. Delivery versus completed processing (reader loss).** I added an exploratory `consumer-loss@5s` fault with `--recover-at 25s` under STREAM, and compared `--state-recovery none` with `--state-recovery changelog`:

| Setting | Reader cursors | Archive state | Counter evidence |
| --- | --- | --- | --- |
| `--state-recovery none` | All partitions at the end, lag 0 | **46 records** (14 missing) | `archive_updates=60`, `deliveries=122`, no restoration [run](submission_evidence/use_case_3/run-20261203-035214-20957b/summary.json) |
| `--state-recovery changelog` | All partitions at the end, lag 0 | **60 records** | `archive_updates=60`, `state_restorations=1` [run](submission_evidence/use_case_3/run-20261203-035214-9bc84b/summary.json) |

This is the delivery/processing distinction in one table. In both runs the saved offsets let the reader resume and the lag reaches zero, so it *looks* caught up. Without a changelog, 14 records were consumed during the reader-loss window but never applied to the archive state. Offsets prove **delivery**; they do not prove **processing**. Retention preserves the source records, not a reader's derived view. A real service would need a changelog, a rebuild from the retained source, or an idempotent re-apply before trusting the view.

**3. Post-split recovery.** Every one of the 16 protected schedules ended with all 12 copies containing `bird,wetland`, including the `network-split` single and every pair/triple containing it. Example: [P/01 network-split](submission_evidence/use_case_3/matrix-20261203-034949-ebc227/01-network-split/summary.json) — 60/60 acknowledged and 12/12 merged copies after recovery. This is the case's required recovery check: agreement on one label would not be enough, and the check inspects every copy rather than trusting a single read.

**4. Duplicate delivery.** §3 already establishes the essential idempotency result: with QUEUE and `inbox on`, 105 published copies became 60 archive records with 45 duplicates suppressed; with `inbox off`, all 105 were archived. Every protected matrix schedule repeats this: `archive_updates` equals completions even when `published` is larger (for example 105 published → 60 archived in P/03).

**Connection to the readings.** The design uses at-least-once delivery plus an idempotent consumer (`inbox`), which is the practical route to an exactly-once *effect* when the transport itself does not provide exactly-once processing. Retention/replay is a recovery tool for the *source*, not a substitute for rebuilding *derived state*; the changelog result shows why. The final design chooses QUEUE rather than STREAM because case 3 needs one archive reader and no replay, so retention would add storage and cursor state without meeting a requirement.

## 8. Recommendation and limitations

The recommended configuration is the protected chain from §5. The limits below are the honest costs.

**Recommended command (assessed configuration):**

```powershell
python final_project/distributed_ai_lab.py run --use-case 3 --duration 60s `
  --requests 60 --rate 3 --event-use archive `
  --conflicts OP_CRDT --inbox on `
  --messaging-streaming QUEUE --messaging-use events `
  --mitigation deadline --mitigation queue --mitigation retry `
  --mitigation circuit-breaker --mitigation attempt-timeout `
  --deadline 14s --queue-limit 30 --max-attempts 3 --attempt-timeout 5s `
  --backoff exponential --jitter on --breaker-threshold 5 --breaker-cooldown 2s
```

**Why this combination.** `OP_CRDT` merges the two departments' comma-separated label sets, so `bird` and `wetland` coexist on every copy. `MULTI_LEADER` + `ACK_ONE` keep both sides writable during a split, which is what preserves the acknowledged-write promise. QUEUE events with `inbox on` decouple the archive, make duplicate delivery observable, and suppress repeated effects. The protection chain adds bounded waiting (queue) and a caller budget (deadline); `retry` inside the queue is what recovers runner-slot collisions, and the circuit breaker plus attempt-timeout are safety bounds.

**Fixed requirements — final verdict:**

| Requirement | Verdict | Basis |
| --- | --- | --- |
| Normal: 60/60 fresh, acknowledged, ≤15 s | **Met** | P/00: 60/60 acknowledged, p95 0.41 s simulated |
| Failure: ≥95% fresh, acknowledged, ≤15 s; rest explicit; nothing pending | **Met with protections** | 14 schedules 60/60; two 59/60 = 98.3%; one explicit `overloaded` at 2.5 s; `pending=0` |
| Data: all 3 nodes × 4 photos contain both labels at 60 s | **Met** | 12/12 in all 32 matrix runs |
| Archive: each unique completion once, including duplicate delivery | **Met** | 105 published → 60 archived with `inbox on`; archive equals completions in every schedule |
| Essential: conflict resolution/replication under partition | **Met** | P/01 and every split schedule: 60/60 acknowledged, 12/12 labels |
| Essential: idempotent operations under duplicate delivery | **Met** | 45 duplicates suppressed; `inbox off` would archive 105 |
| No pending work at the end | **Met** | `pending_requests=0` in all runs |

**Unresolved weaknesses and honest limits.**

- **Two schedules finished 59/60, not 60/60.** The single failure was an explicit `overloaded` at 2.5 s. That is above the 95% floor (57/60), but it is not perfect service. The binding constraint is 4 concurrent computations (2 runners × 2). Raising to 4 runners × 2 would give 8 concurrency and stay inside the budget, but it doubles the worker cost and was not needed to pass; I did not claim it as tested.
- **The 14 s deadline leaves only 1 s of margin.** It is a deliberate choice to fail explicitly before the 15 s promise, not evidence that work always finishes by 14 s. Protected p95 reached 10.8 s under `slow-documents`, so the margin is real but not generous.
- **`slow-documents` is the dominant risk, not the split.** `network-split` never reduced acknowledged writes under `MULTI_LEADER` + `ACK_ONE`; `slow-documents` did, by holding capacity. A design that only tested the split would miss the actual bottleneck.
- **Retry is not free.** The §6 changed order shows that retrying outside the queue amplified contention (13 → 22 runner rejections, 4 more failures). Retry helps only when the inner failure is transient and capacity is available.
- **The lab is a teaching simulation.** Times are simulated, not wall-clock. It does not test disk durability, real consensus, broker replication, or process crashes. `ACK_ONE` may still copy to peers; CRDT modes merge comma-separated token sets, not arbitrary documents; `inbox` protects simulated local effects, not arbitrary external actions. A real service would need per-label keys or an application-level merge if records were not token sets.
- **Read mismatches are expected, not failures.** 55–56 of 60 reads differ from the individual writer's input because the merged set legitimately contains both labels. The case file says a read-mismatch count alone is not a failure test.

**When I would choose differently.**

- **Need replay, audit history, or multiple independent readers** → STREAM. It retains records and gives each reader its own cursor; §7 shows archive + metrics working independently. Case 3 does not need that, so the retention cost is not justified.
- **Durability more important than availability during a split** → `ACK_ALL`, accepting that it acknowledged only 15/60 during the split. I did not test `ACK_QUORUM`; it would sit between `ACK_ONE` and `ACK_ALL`, so I would expect some write failures under the same split and would need to measure it before recommending it.
- **A single writer is required for correctness** → `SINGLE_LEADER`, accepting the 21 write failures seen under split.
- **Demand much higher than 60 requests** → add runners (up to the budget) or shed load with a rate limit; rate limiting would protect the system but deliberately reduce the fraction served, so it trades the 95% target for stability.

## 9. Individual contribution and sources

I set up the Python environment, ran the baseline and fixed configurations, ran the storage variants healthy and under `network-split`, compared DIRECT/QUEUE/STREAM for events and requests, ran the surge and duplicate probes, ran both 16-schedule matrices (32 assessed runs), ran the changed-order comparison on one pair and two triples, and ran the reader-loss recovery probes. I inspected `summary.json`, `observations.jsonl`, `config.json`, and the messaging counters for every claim, and wrote this report. I did not modify the supplied lab code; the only new files are this report and the saved evidence. I used an AI assistant to help run commands and draft explanations, and I verified each number against the saved evidence.

**Sources.**

- `final_project/README.md` — shared workload, fault times, resource limits, matrix rules, submission rules.
- `final_project/use_cases/use_case_3.md` — case 3 story and exact requirements.
- `final_project/LAB_REFERENCE.md` — option semantics and investigation guidance.
- `final_project/TERMINOLOGY.md` — terminology for faults and protections.
- `week06/messaging_streaming.py` — broker, inbox, retention, and reader-recovery behavior used in §3 and §7.
- `final_project/lab/engine.py` — protection chain and deadline semantics used in §6.
- `final_project/REAL_AI_SERVICES.md` — limits of the simulation for §8.
- Saved evidence: [submission_evidence/use_case_3](submission_evidence/use_case_3) — all runs and both matrices.
