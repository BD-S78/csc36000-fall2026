# Individual report: use case 2 — AI writing assistant

- Student name: Xinhang Yang
- Group: [group name]
- Repository checkout commit: 288d483 (course repository, branch `main`)
- Final exam choice: 100-question multiple-choice quiz

## 1. My use case and its required outcomes

A user pastes an email draft and asks the assistant to revise it, then asks for a second change based on the new version. The service must return each revision quickly, save it, and keep two records: the latest revision of the conversation (the **memory** view, so the next request continues from it) and the history of every revision (the **archive**, so the user can look back later).

In the lab, a request handler sends the request to a simulated AI worker. The worker returns a fixed example text, so the lab does not judge writing quality. The revision is written to three simulated storage nodes (n0, n1, n2) and read back. A completion notice then goes to the memory and archive readers. Everything runs on one machine and all times are simulated seconds.

Every run uses 60 requests at three per second and stops at 60 seconds. Faults start at 5, 10 and 15 seconds and are removed at 25 seconds. I checked each run's `observations.jsonl` (status, time, `write_acknowledged`, `read_matches_write`) and the `state` table in `state.sqlite3` (archive rows and memory versions).

Final configuration (all results below "with protections" use it):

```bash
python final_project/distributed_ai_lab.py matrix --use-case 2 --duration 60s \
  --leader-replication SINGLE_LEADER --event-use memory --event-use archive \
  --messaging-streaming STREAM --messaging-use events --outbox on \
  --problems lost-reply consumer-slow storage-loss \
  --mitigation deadline --mitigation queue --mitigation retry \
  --mitigation circuit-breaker --mitigation attempt-timeout \
  --deadline 5s --attempt-timeout 500ms --max-attempts 3 \
  --backoff exponential --jitter on --queue-limit 12
```

| Required outcome | Schedule or probe | Verdict | Evidence and explanation |
| --- | --- | --- | --- |
| All 60 submissions get a fresh revision within 2 s, with an acknowledged write and a matching immediate read | Baseline | Met | 60/60 completed, all acknowledged and matching, p95 0.33 s ([baseline](submission_evidence/use_case_2/matrix-20261215-221951-15909c/00-baseline/summary.md)) |
| All 60 submissions get a fresh revision within 6 s under the required faults | 15 fault schedules, with protections | Met | 60/60 fresh in every schedule; highest p95 0.77 s (section 5) |
| Same, without request protections | 15 fault schedules, no protections | Not met | Every schedule with A loses 15 to 45 requests as `dependency-error` (section 5) |
| A lost worker response may cause a bounded retry but not an extra logical revision | A, with protections | Met | 105 worker starts for 60 requests (at most 3 attempts), but the archive has exactly 60 rows with 60 different request ids ([A](submission_evidence/use_case_2/matrix-20261215-221951-15909c/01-lost-reply/summary.md)) |
| A slow history reader must not make the conversation wait | B | Met | p95 stays 0.33 s, the same as the baseline ([B](submission_evidence/use_case_2/matrix-20261215-221951-15909c/02-consumer-slow/summary.md)) |
| A reduced (degraded) response does not count | All schedules | Met | 0 degraded responses in every run |
| By 60 s the archive has every generated revision exactly once | All 16 schedules, with protections | Met | 60 rows, 0 duplicates, 0 missing, reader lag 0 at the stop |
| Memory holds the newest completed sequence for each conversation; an older event never replaces it | All 16 schedules, with protections | Met | For all 8 conversations the memory version equals the highest sequence in the archive |
| Essential checks: lost reply, slow history reader, unreachable storage node | Singles A, B, C | Met | Same three single runs as above ([C](submission_evidence/use_case_2/matrix-20261215-221951-15909c/03-storage-loss/summary.md)) |
| Every submission has an explained final outcome | All runs | Met | 0 pending requests in every run |
| Loss of the storage leader (n0) | Not tested | Not demonstrated | The lab's storage-loss fault always removes n2, never the leader |

## 2. Storage and coordination decisions

The `storage-loss` fault makes node n2 unreachable (its data is kept). With the default settings, conversations 2 and 3 are owned by n2, so their 18 writes were not acknowledged and their reads did not match. I changed one setting at a time under this fault:

| Change (only this one) | Fresh / 60 | Evidence |
| --- | --- | --- |
| Defaults | 42 (18 writes failed) | [run](submission_evidence/use_case_2/run-20261215-222321-10c476/summary.md) |
| `--leader-replication SINGLE_LEADER` | 60 | [run](submission_evidence/use_case_2/run-20261215-221811-8d48ee/summary.md) |
| `--write-completion ACK_ALL` | 15 (45 writes failed) | [run](submission_evidence/use_case_2/run-20261215-221812-9f3634/summary.md) |
| `--request-routing DIRECTORY_TIER` | 42 (same 18 failed) | [run](submission_evidence/use_case_2/run-20261215-221813-d7401f/summary.md) |

| Topic | My choice | Alternative or relevance | Tradeoff and evidence |
| --- | --- | --- | --- |
| Partitioning | SLOTS (default) | Decides which node owns a conversation's latest revision | Not changed. It explains the failure above: conversations 2 and 3 belong to n2. |
| Request routing | FORWARD (default) | DIRECTORY_TIER tested | Same 18 failures. Better routing cannot help when the owner itself is unreachable. |
| Leader replication | SINGLE_LEADER | Default owner-based writes | All writes go to leader n0, which copies them. With n2 down, n0 and n1 still form a majority, so 60/60. Cost: the leader is a single point that must be re-elected if it fails (not tested). |
| Replication | STATE (default) | Keeps three copies | Not changed; three copies let two nodes keep working. |
| Write completion | ACK_QUORUM (default) | ACK_ALL tested | ACK_ALL needs all three nodes, so with n2 down 45 writes failed. The first 15 requests came before the fault at 5 s. Stricter acknowledgment gives stronger copies but lower availability. |
| Conflict resolution | APP_RECONCILE (default) | Not central | With one leader there are no competing writers. Old-versus-new revisions are handled by the memory reader's sequence check (section 7). |
| Processing guarantees and resume | AT_LEAST_ONCE, LOG (default) | Not central | Controls the lab's separate one-step storage run, not the AI worker retry. No uncertain storage runs appeared. |
| Session models | READ_OWN_WRITES (default) | Needed by the case | The user must continue from the revision they just received. Every completed request had `read_matches_write: true`. It does not promise that all users see the same data at the same moment. |
| Leader election | RAFT_STYLE (default) | Chooses the storage leader | n0 was leader in every run. The lab never removes n0, so a leader change is not demonstrated. |
| Atomic commit | SINGLE_KEY_ONLY (default) | Not used in case 2 | Only cases 5 and 6 run the two-key transaction. It does not tie memory and archive together. |

## 3. Messaging and streaming

Requests go **directly** to the AI worker. Completion notices go into a **retained stream** (key = conversation, 3 partitions). Two independent readers consume it: **memory** (latest revision per conversation) and **archive** (every revision). A queue cannot serve both: for QUEUE result events the lab allows at most one activity (`LAB_REFERENCE.md`). The outbox keeps notices that cannot be published yet.

| Configuration | Purpose and activities | Result and evidence | Benefit / cost |
| --- | --- | --- | --- |
| STREAM for events, slow reader (B) | Memory and archive read the stream on their own | 60/60, p95 0.33 s ([run](submission_evidence/use_case_2/matrix-20261215-221951-15909c/02-consumer-slow/summary.md)) | The user does not wait for history. The history finishes later but within 60 s. |
| DIRECT events, slow reader (B) | The caller waits for memory and archive | 15/60 fresh, 43 circuit-open; archive has 2 duplicates and 14 extra rows for revisions the caller never received; 4 conversations have the wrong memory version ([run](submission_evidence/use_case_2/run-20261215-221917-4d1c60/summary.md); [baseline](submission_evidence/use_case_2/run-20261215-221918-81365d/summary.md) passes) | Simpler, but a slow history reader blocks the conversation. |
| Broker outage, no outbox (extra probe) | Same as final, outbox off | Users get 60/60, but the archive has only 15 rows ([run](submission_evidence/use_case_2/run-20261215-221918-87ad90/summary.md)) | Notices that cannot be published are lost. |
| Broker outage, outbox on (extra probe) | Same, outbox on | 60/60 and archive 60 ([run](submission_evidence/use_case_2/run-20261215-221918-75ac21/summary.md)) | Notices wait locally and are sent after recovery. Broker outage is not one of my three assessed problems; I ran it to decide on the outbox. |

### Getting requests to the AI worker

I compared direct requests with requests carried by the stream (`--messaging-use both`), keeping everything else the same, under the slow reader (B). Direct: 60/60 ([run](submission_evidence/use_case_2/matrix-20261215-221951-15909c/02-consumer-slow/summary.md)). Through the stream: only 19/60, 41 timed out at the 5 s deadline ([run](submission_evidence/use_case_2/run-20261215-222322-9ff788/summary.md)). When requests share the messaging system with the slow history work, they wait behind it (backpressure, head-of-line blocking): a streamed request holds a consumer until it is handled. I recommend sending requests directly and using the stream only for history.

Surge ([run](submission_evidence/use_case_2/run-20261215-221920-7c6af3/summary.md)): from 5 s to 25 s each arrival adds two extra requests, so 150 were offered. All 150 completed with fresh revisions, p95 0.33 s, at most 2 waiting. The lab has 2 AI workers with 2 computations each (4 at once). At about 0.28 s per revision that is roughly 14 per second, more than the 9 per second during the surge. More AI workers would add capacity but cost more; the default was enough here.

## 4. My three problems and predictions

| Problem | What happens and why it matters | CLI name | My prediction |
| --- | --- | --- | --- |
| A | The AI worker finishes, but its reply is lost. A retry is needed, but it must not create a second revision (retries and idempotency). | `lost-reply` | Without retry these requests fail; with retry they succeed and the archive still has one row per request. |
| B | The memory and archive readers become slow (temporal decoupling). | `consumer-slow` | With a stream the conversation is not slowed; history is saved later. |
| C | Storage node n2 cannot be reached; its data is kept (when retries are appropriate, replication). | `storage-loss` | Writes owned by n2 fail unless another node can accept them. |

## 5. Experiments and evidence

No protections: `matrix` with the final configuration but without the `--mitigation` options ([folder](submission_evidence/use_case_2/matrix-20261215-221947-7b549b)). With protections: the final command in section 1 ([folder](submission_evidence/use_case_2/matrix-20261215-221951-15909c)). "Fresh" means completed within the time limit (2 s baseline, 6 s with faults) with an acknowledged write and a matching read.

| Schedule | Without protections | With protections |
| --- | --- | --- |
| No problem | met: 60/60 fresh (completed 60); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221947-7b549b/00-baseline/summary.md)) | met: 60/60 fresh (completed 60); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221951-15909c/00-baseline/summary.md)) |
| A | not met: 15/60 fresh (completed 15, dependency-error 45); archive 15, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221947-7b549b/01-lost-reply/summary.md)) | met: 60/60 fresh (completed 60; 105 worker starts); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221951-15909c/01-lost-reply/summary.md)) |
| B | met: 60/60 fresh (completed 60); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221947-7b549b/02-consumer-slow/summary.md)) | met: 60/60 fresh (completed 60); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221951-15909c/02-consumer-slow/summary.md)) |
| C | met: 60/60 fresh (completed 60); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221947-7b549b/03-storage-loss/summary.md)) | met: 60/60 fresh (completed 60); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221951-15909c/03-storage-loss/summary.md)) |
| A→B | not met: 15/60 fresh (completed 15, dependency-error 45); archive 15, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221947-7b549b/04-lost-reply-then-consumer-slow/summary.md)) | met: 60/60 fresh (completed 60; 105 worker starts); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221951-15909c/04-lost-reply-then-consumer-slow/summary.md)) |
| A→C | not met: 15/60 fresh (completed 15, dependency-error 45); archive 15, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221947-7b549b/05-lost-reply-then-storage-loss/summary.md)) | met: 60/60 fresh (completed 60; 105 worker starts); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221951-15909c/05-lost-reply-then-storage-loss/summary.md)) |
| B→A | not met: 30/60 fresh (completed 30, dependency-error 30); archive 30, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221947-7b549b/06-consumer-slow-then-lost-reply/summary.md)) | met: 60/60 fresh (completed 60; 90 worker starts); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221951-15909c/06-consumer-slow-then-lost-reply/summary.md)) |
| B→C | met: 60/60 fresh (completed 60); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221947-7b549b/07-consumer-slow-then-storage-loss/summary.md)) | met: 60/60 fresh (completed 60); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221951-15909c/07-consumer-slow-then-storage-loss/summary.md)) |
| C→A | not met: 30/60 fresh (completed 30, dependency-error 30); archive 30, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221947-7b549b/08-storage-loss-then-lost-reply/summary.md)) | met: 60/60 fresh (completed 60; 90 worker starts); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221951-15909c/08-storage-loss-then-lost-reply/summary.md)) |
| C→B | met: 60/60 fresh (completed 60); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221947-7b549b/09-storage-loss-then-consumer-slow/summary.md)) | met: 60/60 fresh (completed 60); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221951-15909c/09-storage-loss-then-consumer-slow/summary.md)) |
| A→B→C | not met: 15/60 fresh (completed 15, dependency-error 45); archive 15, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221947-7b549b/10-lost-reply-then-consumer-slow-then-storage-loss/summary.md)) | met: 60/60 fresh (completed 60; 105 worker starts); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221951-15909c/10-lost-reply-then-consumer-slow-then-storage-loss/summary.md)) |
| A→C→B | not met: 15/60 fresh (completed 15, dependency-error 45); archive 15, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221947-7b549b/11-lost-reply-then-storage-loss-then-consumer-slow/summary.md)) | met: 60/60 fresh (completed 60; 105 worker starts); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221951-15909c/11-lost-reply-then-storage-loss-then-consumer-slow/summary.md)) |
| B→A→C | not met: 30/60 fresh (completed 30, dependency-error 30); archive 30, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221947-7b549b/12-consumer-slow-then-lost-reply-then-storage-loss/summary.md)) | met: 60/60 fresh (completed 60; 90 worker starts); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221951-15909c/12-consumer-slow-then-lost-reply-then-storage-loss/summary.md)) |
| B→C→A | not met: 45/60 fresh (completed 45, dependency-error 15); archive 45, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221947-7b549b/13-consumer-slow-then-storage-loss-then-lost-reply/summary.md)) | met: 60/60 fresh (completed 60; 75 worker starts); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221951-15909c/13-consumer-slow-then-storage-loss-then-lost-reply/summary.md)) |
| C→A→B | not met: 30/60 fresh (completed 30, dependency-error 30); archive 30, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221947-7b549b/14-storage-loss-then-lost-reply-then-consumer-slow/summary.md)) | met: 60/60 fresh (completed 60; 90 worker starts); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221951-15909c/14-storage-loss-then-lost-reply-then-consumer-slow/summary.md)) |
| C→B→A | not met: 45/60 fresh (completed 45, dependency-error 15); archive 45, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221947-7b549b/15-storage-loss-then-consumer-slow-then-lost-reply/summary.md)) | met: 60/60 fresh (completed 60; 75 worker starts); archive 60, 0 duplicates ([run](submission_evidence/use_case_2/matrix-20261215-221951-15909c/15-storage-loss-then-consumer-slow-then-lost-reply/summary.md)) |

What the results show:

- **Every schedule with A fails without protections.** The lost reply becomes a `dependency-error`. A retry fixes it. The first attempt's result is lost before the lab commits it, and the archive key is the request id (`case-2-0015-0:completed`), not the attempt, so the retry does not create a second revision (idempotency).
- **B alone never hurts the conversation**, because history is updated from the stream.
- **C passes in both matrices** because of SINGLE_LEADER (section 2).
- A retried request takes about 0.77 s (p95), still well inside the 6 s limit.

## 6. Protection order

Final order: `deadline → queue → retry → circuit-breaker → attempt-timeout → worker`. The deadline (5 s) covers waiting, every attempt and the backoff. The queue slot stays occupied while retry waits. Retry repeats everything inside it, so each attempt gets its own 500 ms timeout, and the breaker counts the failures of single attempts.

Changed order (only the order changed, full matrix): `deadline → queue → attempt-timeout → retry → circuit-breaker` ([folder](submission_evidence/use_case_2/matrix-20261215-222002-1b2bdf)). Now the 500 ms timeout surrounds all attempts together. The first attempt uses most of it, and a retried request needs about 0.77 s, so it cannot fit. Timeouts then open the circuit breaker, which rejects later requests.

| Schedule | Final order | Changed order |
| --- | --- | --- |
| No problem | met: 60/60, p95 0.33 s | met: 60/60 (completed 60) ([run](submission_evidence/use_case_2/matrix-20261215-222002-1b2bdf/00-baseline/summary.md)) |
| A | met: 60/60, p95 0.77 s | not met: 15/60 (circuit-open 22, completed 15, dependency-error 2, timed-out 21) ([run](submission_evidence/use_case_2/matrix-20261215-222002-1b2bdf/01-lost-reply/summary.md)) |
| B | met: 60/60, p95 0.33 s | met: 60/60 (completed 60) ([run](submission_evidence/use_case_2/matrix-20261215-222002-1b2bdf/02-consumer-slow/summary.md)) |
| C | met: 60/60, p95 0.33 s | met: 60/60 (completed 60) ([run](submission_evidence/use_case_2/matrix-20261215-222002-1b2bdf/03-storage-loss/summary.md)) |
| A→B | met: 60/60, p95 0.77 s | not met: 15/60 (circuit-open 22, completed 15, dependency-error 2, timed-out 21) ([run](submission_evidence/use_case_2/matrix-20261215-222002-1b2bdf/04-lost-reply-then-consumer-slow/summary.md)) |
| A→C | met: 60/60, p95 0.77 s | not met: 15/60 (circuit-open 22, completed 15, dependency-error 2, timed-out 21) ([run](submission_evidence/use_case_2/matrix-20261215-222002-1b2bdf/05-lost-reply-then-storage-loss/summary.md)) |
| B→A | met: 60/60, p95 0.75 s | not met: 30/60 (circuit-open 18, completed 30, timed-out 12) ([run](submission_evidence/use_case_2/matrix-20261215-222002-1b2bdf/06-consumer-slow-then-lost-reply/summary.md)) |
| B→C | met: 60/60, p95 0.33 s | met: 60/60 (completed 60) ([run](submission_evidence/use_case_2/matrix-20261215-222002-1b2bdf/07-consumer-slow-then-storage-loss/summary.md)) |
| C→A | met: 60/60, p95 0.75 s | not met: 30/60 (circuit-open 18, completed 30, timed-out 12) ([run](submission_evidence/use_case_2/matrix-20261215-222002-1b2bdf/08-storage-loss-then-lost-reply/summary.md)) |
| C→B | met: 60/60, p95 0.33 s | met: 60/60 (completed 60) ([run](submission_evidence/use_case_2/matrix-20261215-222002-1b2bdf/09-storage-loss-then-consumer-slow/summary.md)) |
| A→B→C | met: 60/60, p95 0.77 s | not met: 15/60 (circuit-open 22, completed 15, dependency-error 2, timed-out 21) ([run](submission_evidence/use_case_2/matrix-20261215-222002-1b2bdf/10-lost-reply-then-consumer-slow-then-storage-loss/summary.md)) |
| A→C→B | met: 60/60, p95 0.77 s | not met: 15/60 (circuit-open 22, completed 15, dependency-error 2, timed-out 21) ([run](submission_evidence/use_case_2/matrix-20261215-222002-1b2bdf/11-lost-reply-then-storage-loss-then-consumer-slow/summary.md)) |
| B→A→C | met: 60/60, p95 0.75 s | not met: 30/60 (circuit-open 18, completed 30, timed-out 12) ([run](submission_evidence/use_case_2/matrix-20261215-222002-1b2bdf/12-consumer-slow-then-lost-reply-then-storage-loss/summary.md)) |
| B→C→A | met: 60/60, p95 0.70 s | not met: 45/60 (circuit-open 8, completed 45, timed-out 7) ([run](submission_evidence/use_case_2/matrix-20261215-222002-1b2bdf/13-consumer-slow-then-storage-loss-then-lost-reply/summary.md)) |
| C→A→B | met: 60/60, p95 0.75 s | not met: 30/60 (circuit-open 18, completed 30, timed-out 12) ([run](submission_evidence/use_case_2/matrix-20261215-222002-1b2bdf/14-storage-loss-then-lost-reply-then-consumer-slow/summary.md)) |
| C→B→A | met: 60/60, p95 0.70 s | not met: 45/60 (circuit-open 8, completed 45, timed-out 7) ([run](submission_evidence/use_case_2/matrix-20261215-222002-1b2bdf/15-storage-loss-then-consumer-slow-then-lost-reply/summary.md)) |

The changed order fails every schedule that contains A (15 to 45 of 60 fresh) and still passes every schedule without A. Lesson: the same protections in a different order give different results. The per-attempt timeout belongs inside the retry, and the overall deadline belongs outside.

## 7. Recovery and streaming investigation

**Retention and replay** (with B, replay on): with 120 s retention the archive has all 60 rows ([run](submission_evidence/use_case_2/run-20261215-221921-37c4f9/summary.md)). With only 10 s retention it has 44 rows, so 16 revisions are missing ([run](submission_evidence/use_case_2/run-20261215-221921-cb699d/summary.md)). The slow reader had not reached those notices before they expired. A stream only helps if retention is longer than the reader's delay plus recovery time; the cost is more storage.

**Keys and partitions** (with B): changing `--event-key conversation` to `request` still passed ([run](submission_evidence/use_case_2/run-20261215-221922-61f911/summary.md)). With the conversation key, all revisions of one conversation stay in one partition and arrive in order (V1→V2→V3). With the request key they can arrive as V1→V3→V2, and only the memory reader's sequence check stops V2 from replacing V3. I keep the conversation key and the sequence check as two layers of protection. The cost is that a very busy conversation could make one partition hot.

Delivery is not the same as processing: in every final run I checked that reader lag was 0 at 60 s and that the archive and memory contents were correct, not only that notices were published.

## 8. Recommendation and limitations

I recommend the final command in section 1: direct requests, a retained stream for memory and archive, SINGLE_LEADER storage with quorum writes, the outbox, and the protection order `deadline → queue → retry → circuit-breaker → attempt-timeout`. Every fixed requirement in section 1 is met in all 16 schedules with protections. Without protections, every schedule with A is not met.

Limitations:

- The leader n0 is never removed, so recovery from leader loss is not demonstrated.
- All times are simulated, and the AI text is fixed, so revision quality is not tested.
- The storage and broker are teaching simulations. An acknowledgment or a mode name is not a production guarantee.
- The broker outage, DIRECT, request-stream and partition-key runs are single runs, not full matrices.

When I would choose differently: if one conversation became very busy, the conversation key could make one partition hot. Then I would consider the request key and rely on the memory reader's sequence check to keep the newest revision.

## 9. Individual contribution and sources

I chose use case 2 for our group. I ran the final configuration matrix myself from the course checkout at commit 288d483 ([folder](submission_evidence/use_case_2/matrix-20261215-231234-934028)). All 16 schedules completed 60/60 with fresh revisions, and the archive, memory, timing and retry counts were the same as in the protected matrix in section 5, so the result is reproducible. The explanations in sections 2 to 8 are my reasoning about the saved results: retries and idempotency, why the slow history reader does not block the user, the majority write with SINGLE_LEADER, the ACK_ALL tradeoff, the protection order, sending requests directly, the outbox, retention, the event key and READ_OWN_WRITES.

Sources: the course `final_project/README.md`, `use_cases/use_case_2.md`, and `LAB_REFERENCE.md`, including its resilience study guide (timeouts, retries and idempotency, circuit breakers) and its messaging and streaming section (retention, replay, keys and partitions). All evidence is in `submission_evidence/use_case_2/`.
