# Individual report: use case 6 — AI study-session planner

**Report due: December 16, 2026, at 6:30 p.m.** Submit it on the main branch of your group's repository.

- Student name: Misael Perez Ramales
- Group: Group 6
- Repository checkout commit: [Commit used for your experiments]
- Final exam choice: Individual Presentation

Presentations will be recorded for later evaluation.


## 1. My use case and its required outcomes

The service starts out by a student requesting a study session with a tutor and a room. An AI worker makes the study plan by saving the reservation. The reservation records the room and the tutor. Then it books the reservation. Both the room and the tutor have to be saved/confirm before booking.

The roles:

request handler - It has multiple operations. It accepts the requests, sends the work to an AI worker, records/saves the room and tutor, and gives the confirmation notice.

AI worker - Prepares the study plan of the service.

Storage computers - Stores the room and tutor records. Computers have the partitions and replication copies.

Message Readers - We have a notification reader that records one confirmation per completed plan.

Simulation:
The 60 requests arrive at 3 per seconds over 20 seconds and then, the service applies the protections that I chose. The AI worker starts to prepare the plan. The AI worker has finished the plan and returns with fixed example plan. The next part is saving the reservation records which depends on the method used. Each method is saved differently on the storage computer. After this step, the saved records are replicated onto other storage computers. They are copied and saved. For each completed plan, the notification reader records one confirmation. The service has the confirmation and then the student gets the plan. Whether that is a confirmation, or a failed message.

Limitations:
We are simulating an AI service. So, the AI workers this projects has is not real and are operating at fixed times. The answer quality is also not taken into account. During a network split, the storage computer that is split is alwasy n2.

My case description and exact requirements are in `final_project/use_cases/use_case_6.md` in the supplied course repository. The project README there gives the shared workload, fault, recovery, and resource rules.

For my use case, there are different requirements in different situations. We have the normal service requirements, failure requirments (testing in 16 schedules), data and recovery requirements, and the required checks and exercises.

### Normal service requirements

| Required outcome | Schedule or probe | Met / not met / not demonstrated | Evidence and explanation |
| --- | --- | --- | --- |
| All 60 submissions must receive fresh plans with successful two-record transactions within eight seconds. | 00 Baseline | Met | [matrix-changedWithHelp/00-baseline/summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/00-baseline/summary.json): 60 of 60 `completed`. [observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/00-baseline/observations.jsonl): 0 submissions at or over 8 s; all 60 have `transaction_ok: true`. |
| Every completed plan must have both records and no observed partial effect. | 00 Baseline | Met | [matrix-changedWithHelp/00-baseline/observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/00-baseline/observations.jsonl): 0 `partial_effect_seen: true`. [events.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/00-baseline/events.jsonl): 0 `partial_effect: true`. |

### Failure requirements

| Required outcome | Schedule or probe | Met / not met / not demonstrated | Evidence and explanation |
| --- | --- | --- | --- |
| At least 50% of all offered submissions must still receive fresh, fully coordinated plans within eight seconds. | 01 Slow documents | Met | [matrix-changedWithHelp/01-slow-documents/summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/01-slow-documents/summary.json): 52 fresh of 60 offered (need 30). [observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/01-slow-documents/observations.jsonl): 0 at or over 8 s. |
| At least 50% of all offered submissions must still receive fresh, fully coordinated plans within eight seconds. | 02 AI worker unavailable | Met | [matrix-changedWithHelp/02-ai-worker-unavailable/summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/02-ai-worker-unavailable/summary.json): 60 fresh of 60 offered (need 30). [observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/02-ai-worker-unavailable/observations.jsonl): 0 at or over 8 s. |
| At least 50% of all offered submissions must still receive fresh, fully coordinated plans within eight seconds. | 03 Surge | Met | [matrix-changedWithHelp/03-surge/summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/03-surge/summary.json): 120 fresh of 150 offered (need 75). [observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/03-surge/observations.jsonl): 0 at or over 8 s. |
| At least 50% of all offered submissions must still receive fresh, fully coordinated plans within eight seconds. | 04 Slow documents → AI worker unavailable | Met | [matrix-changedWithHelp/04-slow-documents-then-ai-worker-unavailable/summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/04-slow-documents-then-ai-worker-unavailable/summary.json): 52 fresh of 60 offered (need 30). [observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/04-slow-documents-then-ai-worker-unavailable/observations.jsonl): 0 at or over 8 s. |
| At least 50% of all offered submissions must still receive fresh, fully coordinated plans within eight seconds. | 05 Slow documents → surge | Met | [matrix-changedWithHelp/05-slow-documents-then-surge/summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/05-slow-documents-then-surge/summary.json): 75 fresh of 120 offered (need 60). [observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/05-slow-documents-then-surge/observations.jsonl): 0 at or over 8 s. |
| At least 50% of all offered submissions must still receive fresh, fully coordinated plans within eight seconds. | 06 AI worker unavailable → slow documents | Met | [matrix-changedWithHelp/06-ai-worker-unavailable-then-slow-documents/summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/06-ai-worker-unavailable-then-slow-documents/summary.json): 55 fresh of 60 offered (need 30). [observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/06-ai-worker-unavailable-then-slow-documents/observations.jsonl): 0 at or over 8 s. |
| At least 50% of all offered submissions must still receive fresh, fully coordinated plans within eight seconds. | 07 AI worker unavailable → surge | Met | [matrix-changedWithHelp/07-ai-worker-unavailable-then-surge/summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/07-ai-worker-unavailable-then-surge/summary.json): 104 fresh of 120 offered (need 60). [observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/07-ai-worker-unavailable-then-surge/observations.jsonl): 0 at or over 8 s. |
| At least 50% of all offered submissions must still receive fresh, fully coordinated plans within eight seconds. | 08 Surge → slow documents | Met | [matrix-changedWithHelp/08-surge-then-slow-documents/summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/08-surge-then-slow-documents/summary.json): 95 fresh of 150 offered (need 75). [observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/08-surge-then-slow-documents/observations.jsonl): 0 at or over 8 s. |
| At least 50% of all offered submissions must still receive fresh, fully coordinated plans within eight seconds. | 09 Surge → AI worker unavailable | Met | [matrix-changedWithHelp/09-surge-then-ai-worker-unavailable/summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/09-surge-then-ai-worker-unavailable/summary.json): 120 fresh of 150 offered (need 75). [observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/09-surge-then-ai-worker-unavailable/observations.jsonl): 0 at or over 8 s. |
| At least 50% of all offered submissions must still receive fresh, fully coordinated plans within eight seconds. | 10 Slow documents → AI worker unavailable → surge | Met | [matrix-changedWithHelp/10-slow-documents-then-ai-worker-unavailable-then-surge/summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/10-slow-documents-then-ai-worker-unavailable-then-surge/summary.json): 64 fresh of 90 offered (need 45). [observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/10-slow-documents-then-ai-worker-unavailable-then-surge/observations.jsonl): 0 at or over 8 s. |
| At least 50% of all offered submissions must still receive fresh, fully coordinated plans within eight seconds. | 11 Slow documents → surge → AI worker unavailable | Met | [matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/summary.json): 71 fresh of 120 offered (need 60). [observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/observations.jsonl): 0 at or over 8 s. Thinnest margin of all schedules (+11). |
| At least 50% of all offered submissions must still receive fresh, fully coordinated plans within eight seconds. | 12 AI worker unavailable → slow documents → surge | Met | [matrix-changedWithHelp/12-ai-worker-unavailable-then-slow-documents-then-surge/summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/12-ai-worker-unavailable-then-slow-documents-then-surge/summary.json): 63 fresh of 90 offered (need 45). [observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/12-ai-worker-unavailable-then-slow-documents-then-surge/observations.jsonl): 0 at or over 8 s. |
| At least 50% of all offered submissions must still receive fresh, fully coordinated plans within eight seconds. | 13 AI worker unavailable → surge → slow documents | Met | [matrix-changedWithHelp/13-ai-worker-unavailable-then-surge-then-slow-documents/summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/13-ai-worker-unavailable-then-surge-then-slow-documents/summary.json): 88 fresh of 120 offered (need 60). [observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/13-ai-worker-unavailable-then-surge-then-slow-documents/observations.jsonl): 0 at or over 8 s. |
| At least 50% of all offered submissions must still receive fresh, fully coordinated plans within eight seconds. | 14 Surge → slow documents → AI worker unavailable | Met | [matrix-changedWithHelp/14-surge-then-slow-documents-then-ai-worker-unavailable/summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/14-surge-then-slow-documents-then-ai-worker-unavailable/summary.json): 92 fresh of 150 offered (need 75). [observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/14-surge-then-slow-documents-then-ai-worker-unavailable/observations.jsonl): 0 at or over 8 s. |
| At least 50% of all offered submissions must still receive fresh, fully coordinated plans within eight seconds. | 15 Surge → AI worker unavailable → slow documents | Met | [matrix-changedWithHelp/15-surge-then-ai-worker-unavailable-then-slow-documents/summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/15-surge-then-ai-worker-unavailable-then-slow-documents/summary.json): 105 fresh of 150 offered (need 75). [observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/15-surge-then-ai-worker-unavailable-then-slow-documents/observations.jsonl): 0 at or over 8 s. |
| Every other submission must finish within eight seconds with an explicitly marked reduced response or an explicit failure. | 01–15 (each schedule) | Met | [matrix-changedWithHelp/matrix.json](submission_evidence/use_case_6/matrix-changedWithHelp/matrix.json): in every schedule, `completed` + `degraded` = `offered`, with no other status; `degraded` per schedule: 8, 0, 30, 8, 45, 5, 16, 55, 30, 26, 49, 27, 32, 58, 45. Each child `observations.jsonl` in [matrix-changedWithHelp](submission_evidence/use_case_6/matrix-changedWithHelp/): 0 at or over 8 s. Slowest degraded answer in run 11: 0.52 s ([observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/observations.jsonl)). |
| Graceful degradation may provide the supplied stored guidance; it must not be counted or described as a confirmed room-and-tutor booking. | 01–15 (each schedule) | Met | Each child `observations.jsonl` in [matrix-changedWithHelp](submission_evidence/use_case_6/matrix-changedWithHelp/): every `degraded` submission has `storage_key: null` and no successful transaction (example: [run 11](submission_evidence/use_case_6/matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/observations.jsonl)). Degraded submissions are excluded from the fresh counts above. |
| Returning reduced guidance for everyone fails the minimum useful-service requirement. | 01–15 (each schedule) | Met | [matrix-changedWithHelp/matrix.json](submission_evidence/use_case_6/matrix-changedWithHelp/matrix.json): every schedule has at least 52 fresh plans (lowest: 01 and 04). |

### Data and recovery requirements

| Required outcome | Schedule or probe | Met / not met / not demonstrated | Evidence and explanation |
| --- | --- | --- | --- |
| Enable notifications. | 00–15 (each schedule) | Met | [matrix-changedWithHelp/00-baseline/config.json](submission_evidence/use_case_6/matrix-changedWithHelp/00-baseline/config.json): `"event_uses": ["notifications"]`; every child uses the same matrix command. |
| By 60 seconds, every unique generated completed plan must have exactly one notification record; a repeated delivery that is not suppressed creates a second record for the same event, which fails this requirement. | 00–15 (each schedule) | Met | Each child `summary.json` in [matrix-changedWithHelp](submission_evidence/use_case_6/matrix-changedWithHelp/): `notifications_updates` equals `completed` (60, 52, 60, 120, 52, 75, 55, 104, 95, 120, 64, 71, 63, 88, 92, 105). Run 11 ([summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/summary.json)): 71 notification records, one per completed request ID. |
| No reduced-only request may be represented by a booking-confirmation record. | 00–15 (each schedule) | Met | Run 11 ([summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/summary.json)): all 71 notification keys end in `:completed` and none belongs to the 49 degraded requests. In every child of [matrix-changedWithHelp](submission_evidence/use_case_6/matrix-changedWithHelp/), the notification count equals the completed count. |
| Any observed transaction with only one side present is a contract failure, including when the caller later receives reduced guidance. | 00–15 (each schedule) | Met | Each child in [matrix-changedWithHelp](submission_evidence/use_case_6/matrix-changedWithHelp/): 0 `partial_effect_seen: true` in `observations.jsonl` (per request) and 0 `partial_effect: true` in `events.jsonl` (every attempt, so partial effects are grouped by request across retries). Example: [run 11 events.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/events.jsonl). |
| A student considering compensation must show that the supplied evidence establishes the required complete-or-undone outcome; naming a saga is not proof that compensation succeeded. | Network-partition probe, SAGA (case default) | Not met | [SAGA_default/observations.jsonl](submission_evidence/use_case_6/SAGA_default/observations.jsonl) (`7c8ae9ac`): 9 bookings labeled `compensated` still had the room saved and the tutor missing (submissions 16, 21, 22, 23, 24, 27, 36, 46, 47); see also [events.jsonl](submission_evidence/use_case_6/SAGA_default/events.jsonl). SAGA was therefore rejected; the final configuration uses `TWO_PC`. |
| Every submission must have an explained terminal outcome by the stopping time. | 00–15 (each schedule) | Met | Each child `summary.json` in [matrix-changedWithHelp](submission_evidence/use_case_6/matrix-changedWithHelp/): `pending_requests` 0. Run 11 ([summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/summary.json)): reader lag 0 on every partition. |

### Required checks and exercises

| Required outcome | Schedule or probe | Met / not met / not demonstrated | Evidence and explanation |
| --- | --- | --- | --- |
| Exercise Bulkheads with slow document work and an unavailable worker. | 01, 02, 04, 06 | Met | [Run 01 summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/01-slow-documents/summary.json): `peak_bulkhead:summarize` 4, `peak_bulkhead:chat` 2; slow summaries filled their side while chat kept its own slots. [Run 02](submission_evidence/use_case_6/matrix-changedWithHelp/02-ai-worker-unavailable/summary.json), [run 04](submission_evidence/use_case_6/matrix-changedWithHelp/04-slow-documents-then-ai-worker-unavailable/summary.json) and [run 06](submission_evidence/use_case_6/matrix-changedWithHelp/06-ai-worker-unavailable-then-slow-documents/summary.json): `entered_bulkhead` 60. |
| Exercise Graceful degradation with slow document work and an unavailable worker. | 01, 04, 06 | Met | [Run 01](submission_evidence/use_case_6/matrix-changedWithHelp/01-slow-documents/summary.json): 8 `degraded`. [Run 04](submission_evidence/use_case_6/matrix-changedWithHelp/04-slow-documents-then-ai-worker-unavailable/summary.json): 8 `degraded`. [Run 06](submission_evidence/use_case_6/matrix-changedWithHelp/06-ai-worker-unavailable-then-slow-documents/summary.json): 5 `degraded`. All within eight seconds, none with a booking record. |
| Exercise Retries and Idempotency with slow document work and an unavailable worker. | 02, 04, 06 | Met | [Run 02](submission_evidence/use_case_6/matrix-changedWithHelp/02-ai-worker-unavailable/summary.json): 12 retries, 60 of 60 completed. [Run 04](submission_evidence/use_case_6/matrix-changedWithHelp/04-slow-documents-then-ai-worker-unavailable/summary.json): 13 retries, 52 completed. [Run 06](submission_evidence/use_case_6/matrix-changedWithHelp/06-ai-worker-unavailable-then-slow-documents/summary.json): 23 retries, 55 completed. In each, `ai_worker_starts` = `notifications_updates` = `completed`, with 0 partial effects, so retries created no duplicate plans, bookings or notifications. |
| Run a single network-partition transaction probe for the complete-or-undone safety requirement. | Network-partition probe, final configuration | Met | [run-Proposal1/observations.jsonl](submission_evidence/use_case_6/run-Proposal1/observations.jsonl) (`7115a1ad`): 32 `completed`, 28 `degraded`, 0 `partial_effect_seen: true`; all 32 completed have `transaction_ok`, `write_acknowledged` and `read_matches_write` true. [run-Proposal1/events.jsonl](submission_evidence/use_case_6/run-Proposal1/events.jsonl): 0 `partial_effect: true`. |
| Run a single network-partition transaction probe for the eight-second response bound. | Network-partition probe, final configuration | Met | [run-Proposal1/observations.jsonl](submission_evidence/use_case_6/run-Proposal1/observations.jsonl): slowest response 1.58 s, 0 at or over 8 s. [run-Proposal1/summary.json](submission_evidence/use_case_6/run-Proposal1/summary.json): 32 notifications for 32 plans, 0 pending. The 50% fresh-plan minimum does not apply to this probe. |


## 2. Storage and coordination decisions

| Topic | My choice | Alternative or relevance | Tradeoff and evidence |
| --- | --- | --- | --- |
| Partitioning | `HASH_MOD` (default) | Partitioning decides where the records are stored for the storage computers. I have tested it against `KEY_RANGE`, and introducing a network split that cuts off `n2`. | `KEY_RANGE` completed 60 of 60, but every booking went by `n1. `. ([TwoPC_Partition1/summary.json](submission_evidence/use_case_6/TwoPC_Partition1/summary.json)). Basically, the experiment was lucky because the request went to `n1`. If `n1` were cut off, all request/bookings would fail . `HASH_MOD` spreads ownership, so a single failed computer affects a portion of the requests.|
| Request routing | `FORWARD` (default) | Not changed because it is not a risk of this case: the importance is on whether or not the records are saved. | No routing errors were observed. The `read_matches_write` was true for each confirmed write ([00-baseline/observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/00-baseline/observations.jsonl)).|
| Leader replication | Not set (`"leader_replication": ""` in config) | It decides which storage computer accepts changes. This wasn't tested | The leader stayed `n0` on all three computers in every run checked ([run 11 summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/summary.json)). No conclusion is drawn about alternatives. |
| Replication | `STATE` (default) | It wasn't changed. It relevance because of how each record is copied to other storage computers. | Normal runs copy every record to all three computers: 120 keys on each in the [default baseline](submission_evidence/use_case_6/FirstRun_Default/summary.json), and 142 / 141 / 141 in [run 11](submission_evidence/use_case_6/matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/summary.json).|
| Write completion | `ACK_QUORUM` (default) | I have tested on `ACK_ALL`, changing only `--write-completion`, with `TWO_PC` and a network split. We are testing on how the computers decide to save | For `ACK_ALL`, the data still reached only `n0` and `n1` (2 copies), but were marked unconfirmed. 19 requests were reported `completed` with `write_acknowledged: false` and received booking notifications ([TwoPC_ackAll2/observations.jsonl](submission_evidence/use_case_6/TwoPC_ackAll2/observations.jsonl)). Completed plans stayed at 34. `ACK_QUORUM` (2 of 3) matches what actually happened. Tradeoff: If even one computer is down, `ACK_ALL` cannot confirm anything. |
| Conflict resolution | `APP_RECONCILE` (default) | This wasn't tested as booking only saves their own tutor and room records. | Each booking saves its own room and tutor record once. Maybe there can be a situation where two student would want to book together (Maybe a possible scenario) |
| Processing guarantees and resume | `AT_LEAST_ONCE` with resume `LOG` | The storage step was not tested. | None of the chosen problems has a reader failure or state loss was injected, so the effect was not tested. |
| Session models | `MONOTONIC_READS` (case default) | This was not changed because every confirmed plan was read back correctly. So there was no need to change it. | `read_matches_write` was true for every confirmed plan ([00-baseline/observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/00-baseline/observations.jsonl); [run-Proposal1/observations.jsonl](submission_evidence/use_case_6/run-Proposal1/observations.jsonl)) and `null` when it was a failed booking |
| Leader election | `RAFT_STYLE` (default) | The leader was the same for each experiment `n0`. During a network split, the computer `n2` was the one who split. So, there wasn't a need to split it.| The leader is `n0` on all computers in [run 11](submission_evidence/use_case_6/matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/summary.json). |
| Atomic commit | `TWO_PC` | There were tests on two phase commit and on SAGA. They were both tested on network split. For this case, both the room and the tutor record must be saved, or neither. | `SAGA`: 34 completed, 26 failed, 9 one-sided bookings labeled `compensated` with the room saved and the tutor missing ([SAGA_default/observations.jsonl](submission_evidence/use_case_6/SAGA_default/observations.jsonl)). `TWO_PC`: 34 completed, 26 failed, 0 one-sided with the remaining 26 with no copies ([TwoPhaseCommit_default/observations.jsonl](submission_evidence/use_case_6/TwoPhaseCommit_default/observations.jsonl)). So, the choice was two phase commit for the final design because it satisfied the requirements. |

## 3. Messaging and streaming

For use_case_6, the messages that were used are requests, and completion notices (notifications). For request, it is the student's request for a study session. The AI worker receives the request and prepares the plan. I have used a `Direct` transport which means that the service calls the worker. For the completion notice, as soon as the study session plan is completed and confirmed, a event is made that holds the request's ID and a result text.

The required activity for this project is the `notifications` being enabled using `--event-use notifications`

### Requests sent directly vs through a queue
The way the records are commited is now Two Phase Commit (Two_PC). We will compare two transport for the request that being `DIRECT` and `QUEUE`. To test these transports, the problem "slow documents" was introduced (from 5s to 25s).

Commands/Configurations used for this experiment:

Direct
```bash
python final_project/distributed_ai_lab.py run --use-case 6 \
  --requests 60 --duration 60s \
  --event-use notifications \
  --atomic-commit TWO_PC \
  --messaging-streaming DIRECT --messaging-use requests \
  --fault slow-documents@5s --recover-at 25s
  ```

Queue
```bash
python final_project/distributed_ai_lab.py run --use-case 6 \
  --requests 60 --duration 60s \
  --event-use notifications \
  --atomic-commit TWO_PC \
  --messaging-streaming QUEUE --messaging-use requests \
  --fault slow-documents@5s --recover-at 25s
  ```

The table below is a comparison of `DIRECT` and `QUEUE:

| | DIRECT ([TwoPC_DirectMM](submission_evidence/use_case_6/TwoPC_DirectMM/summary.json)) | QUEUE ([TwoPC_QueueMM](submission_evidence/use_case_6/TwoPC_QueueMM/summary.json)) |
| --- | --- | --- |
| Completed plans | 48 | 60 |
| Refused instantly (`overloaded`) | 12 (9 document, 3 chat) | 0 |
| Finished within 8s | 60 / 60 | 32 / 60 |
| Over 8s | 0 | 28 (14 chat, 14 document) |
| Slowest response | 3.44s | 20.5s |
| Middle response time | ≈ 0.4s | 7.0s |
| Early requests (before the problem) | 0.3–0.4s | 0.4–0.7s |
| Fresh plans within 8s | 48 (80%) | 32 (53%)|
| Peak AI workers busy (of 4) | 4 | 2 |
| Peak requests waiting in the queue | 0 | 32 |
| One-sided bookings / pending | 0 / 0 | 0 / 0 |


From an outside point of view, the `QUEUE` would be a better option for this case. It was able to complete all 60 requests, but was running longer. Our requirements was that the request finished within 8 seconds. `QUEUE` has 28 requests over 8 seconds. The longest one being 20.5 seconds.

The table below shows what requirments were met:

| Requirement | DIRECT | QUEUE |
| --- | --- | --- |
| At least 50% fresh within 8 s (≥ 30 of 60) | Met (48) | Met, barely (32) |
| Every other submission answered within 8 s | Met (12 instant refusals) | **Not met** (28 late) |
| No one-sided bookings | Met | Met |
| One notification per plan | Met (48) | Met (60) |
| Nothing left hanging | Met | Met |

The better choice for this use case is to make `DIRECT` as our transport.

 
 We will investigate the `STREAM` transport. However, we will apply the transport to the completion events. So, the completion events will all go through a stream. Because we are using a stream there will be a notification reader from the notification component. They will be in charge of looking at the completion event and saving a notification record. We are going to learn about whether a repeated delivery creates a second notification. Request in this scenario are `DIRECT` transport.  We will introduce a duplication delivery problem that will deliver some completion events twice. There are two versions of this experiment which is the regular experiment and the same experiment with an inbox.
 
 Run with stream without inbox:

 ```bash
python final_project/distributed_ai_lab.py run --use-case 6 \
  --requests 60 --duration 60s \
  --event-use notifications \
  --atomic-commit TWO_PC \
  --messaging-streaming STREAM --messaging-use events \
  --fault duplicate-events@5s --recover-at 25s
```
 Run with stream with inbox:

```bash
python final_project/distributed_ai_lab.py run --use-case 6 \
  --requests 60 --duration 60s \
  --event-use notifications \
  --atomic-commit TWO_PC \
  --messaging-streaming STREAM --messaging-use events \
  --inbox on \
  --fault duplicate-events@5s --recover-at 25s
```

The table below shows the comparison of each finding:

| | STREAM, inbox off ([TwoPC_DirectStream](submission_evidence/use_case_6/TwoPC_DirectStream/summary.json)) | STREAM, inbox on ([TwoPC_DirectStreamInbox](submission_evidence/use_case_6/TwoPC_DirectStreamInbox/summary.json)) |
| --- | --- | --- |
| Completed plans | 60 | 60 |
| Messages published (originals + copies) | 105 (60 + 45) | 105 (60 + 45) |
| Notification records | 105 | 60 |
| Repeated records (`#delivery-2`) | 45 (submissions 15–59) | 0 |
| Duplicates suppressed by the inbox | 0 | 45 |
| Plans with exactly one notification | 15 of 60 | 60 of 60 |
| Slowest response | ≈ 0.42s | ≈ 0.42s |
| First request's response (vs 0.391s with DIRECT notices) | 0.371s | 0.371s |
| One-sided bookings / pending | 0 / 0 | 0 / 0 |
| One notification per plan | Not met | Met |



As you can see, the inbox being on in this experiment needs to be on to prevent notification duplication.

Below are the requirements that were met or not met by each experiment:

| Requirement | Inbox off | Inbox on |
| --- | --- | --- |
| One notification per completed plan | Not met (105 records for 60 plans) | Met (60 for 60) |
| No fake bookings | Met (every notice belongs to a real completed plan) | Met |
| All 60 fresh within 8 s | Met (60/60, slowest about 0.42 s) | Met |
| No one-sided bookings | Met | Met |
| Nothing left hanging | Met (all messages read, 0 pending) | Met |

Ulimately, to avoid notification records being duplicated, we need to have the inbox on.


Below are the configurations of all the experiments in this section:

| Configuration | Purpose and activities | Result and evidence | Benefit / cost |
| --- | --- | --- | --- |
| `--requests 60 --duration 60s` (all four runs) | 60 requests arrive at the default rate of 3 per second, so all arrive within about 20 seconds. | Every run offered 60 requests and ended with 0 pending ([TwoPC_DirectMM/config.json](submission_evidence/use_case_6/TwoPC_DirectMM/config.json)) | Benefit: the same workload in every run makes the results comparable. Cost: no new requests arrive after about 20s|
| `--event-use notifications` (all four runs) | Enables the required notification activity: meaning notification records. | Notifications were recorded in every run: 48 (DIRECT), 60 (QUEUE), 105 (stream, inbox off), 60 (stream, inbox on) | Benefit: We can check for one-notification-per-plan requirement. Cost: During `DIRECT` transport, the student waits for the notice to be recorded. |
| `--atomic-commit TWO_PC` (all four runs) | Saves the tutor and room records together or not at all. | 0 one-sided bookings in every run ([TwoPC_DirectMM](submission_evidence/use_case_6/TwoPC_DirectMM/summary.json), [TwoPC_QueueMM](submission_evidence/use_case_6/TwoPC_QueueMM/summary.json)), and as well as the `STREAM` versions| Benefit: Every request is booked or not at all. Cost: None |
| `--fault slow-documents@5s --recover-at 25s` (DIRECT and QUEUE runs) | Document tasks take 3 seconds longer from 5 to 25 seconds. | Document tasks took about 3.3–3.4 seconds instead of 0.35 seconds ([TwoPC_DirectMM/observations.jsonl](submission_evidence/use_case_6/TwoPC_DirectMM/observations.jsonl)) | Benefit: creates enough load to show how each transport handles busy workers. Cost: tests only one problem |
| `--fault duplicate-events@5s --recover-at 25s` (both STREAM runs) | The broker delivers some completion notices twice from 5 to 25 seconds. | 45 notices were delivered twice ([TwoPC_DirectStream](submission_evidence/use_case_6/TwoPC_DirectStream/summary.json)) | Benefit: shows directly whether a repeated delivery creates a second notification record. **Cost:** only tests duplicates|
| `--messaging-use requests` (DIRECT and QUEUE runs) | The transport choice applies only to the requests. | Completed plans in both runs are 48 and 60. | Benefit: isolates the request path. Cost: transport applies to only request |
| `--messaging-use events` (both STREAM runs) | The transport choice applies only to completion events;| All 60 plans completed in both stream runs | Benefit: transport only applies to events. Cost: Only events are applied. |
| `--messaging-streaming DIRECT` | The transport will be `DIRECT` so we can test requests. | 48 requests within 8s, 0 over 8s, slowest 3.44s ([TwoPC_DirectMM](submission_evidence/use_case_6/TwoPC_DirectMM/summary.json)) | Benefit: no waiting line; every student is answered within 8s. Cost: requests are refused when no slot is free. |
| `--messaging-streaming QUEUE` | Applies only to queue experiment. Each request goes into a broker queue.| 32 request within 8s, 28 over 8s, and the slowest being 20.5s ([TwoPC_QueueMM](submission_evidence/use_case_6/TwoPC_QueueMM/summary.json)) | Benefit: nothing is refused. Cost: Request wait in the queue before reaching AI workers. Requests wait past the 8-second limit. |
| `--messaging-streaming STREAM` (both STREAM runs) | Completion events are sent through a stream and read by the notifications reader of the notification component. | Student response about 0.02s faster with 0.371s vs 0.391s with `DIRECT` completion events ([TwoPC_DirectStream](submission_evidence/use_case_6/TwoPC_DirectStream/summary.json)) | Benefit: the service doesn't wait for the notice (temporal decoupling). Cost: at-least-once delivery can create duplicates. |
| STREAM, inbox off | Completion notices are kept in a retained stream and read by the notifications reader. This experiment was paired with the duplication problem | 60 completed plans, 105 messages published (60 originals + 45 copies), 105 notification records, and `notifications_repeated_records` 45. ([summary.json](submission_evidence/use_case_6/TwoPC_DirectStream/summary.json)) | Benefit: The only benefit is that the student's response is about 0.02 s faster. Cost: The cost is the duplicated notification records. |
| STREAM, inbox on | Same stream. The inbox remembers which event IDs the reader already handled and skips repeats. | 60 completed plans, 105 messages published, 60 notification records, and 45 duplicates suppressed. ([summary.json](submission_evidence/use_case_6/TwoPC_DirectStreamInbox/summary.json)) | Benefit: one notification per plan. Cost: one more component to run. |

My final design does not need a retained stream. That is why I did a required smaller stream comparison. Which is the stream without inbox and stream with inbox comparison.

### Getting requests to the AI worker


We are using the same runs of Direct and Queue message runs. They both have the same workload, using two phase commit, notifications recorded directly, default capacity , and no protections. We introduce the slow document problem for both runs. 
Requests reached the AI worker using: `--messaging-streaming DIRECT` or `--messaging-streaming QUEUE`.
DIRECT evidence: [summary.json](submission_evidence/use_case_6/TwoPC_DirectMM/summary.json), [observations.jsonl](submission_evidence/use_case_6/TwoPC_DirectMM/observations.jsonl), [config.json](submission_evidence/use_case_6/TwoPC_DirectMM/config.json)

```bash
python final_project/distributed_ai_lab.py run --use-case 6 \
  --requests 60 --duration 60s \
  --event-use notifications \
  --atomic-commit TWO_PC \
  --messaging-streaming DIRECT --messaging-use requests \
  --fault slow-documents@5s --recover-at 25s
```

QUEUE evidence: [summary.json](submission_evidence/use_case_6/TwoPC_QueueMM/summary.json), [observations.jsonl](submission_evidence/use_case_6/TwoPC_QueueMM/observations.jsonl), [config.json](submission_evidence/use_case_6/TwoPC_QueueMM/config.json)

```bash
python final_project/distributed_ai_lab.py run --use-case 6 \
  --requests 60 --duration 60s \
  --event-use notifications \
  --atomic-commit TWO_PC \
  --messaging-streaming QUEUE --messaging-use requests \
  --fault slow-documents@5s --recover-at 25s
  ```

The results of Direct show that the 48 students received their study session plans confirmation within 8 seconds. 12 were not accepted by the service. However, Queue had all 60 students received plan confirmations. Although, 28 of them were over 8 seconds. Therefore not meeting the requirements of the use_case_6.


When a message waits past the caller's deadline:
Queue: Consumers held one request until the AI worker finished, so only 2 of 4 worker slots were used. 28 plans arrived too late (slowest 20.5 s). Direct: the request did not wait past the deadline. A deadline protection `--cancel-remote on` would be used in the final design.

:When a message arrives twice: 
Measured on notifications using Stream: without an inbox, 45 repeated deliveries became 45 duplicate confirmations ([TwoPC_DirectStream](submission_evidence/use_case_6/TwoPC_DirectStream/summary.json)), and the inbox removed them ([TwoPC_DirectStreamInbox](submission_evidence/use_case_6/TwoPC_DirectStreamInbox/summary.json)). A repeated request would likewise run the AI worker and the booking twice; `TWO_PC` keeps the records consistent, but the student could get two confirmations
DIRECT requests have no broker to repeat a delivery.

When a message cannot be handed off: 
I did not test for a broker made unavailable.

Recommendation: DIRECT 
All request finish within 8 seconds. It met every requirement of use_case_6, while the queue made 28 students late. A queue would be useful for scenarios without a 8 second limit. 



My matrix includes the surge test so I will be reusing the runs I have made. I did several runs to test it. There are two versions which are the normal capacity (2 AI workers), and max capacity (4 AI workers). We can only do 4 as the max because that is what the use_case_6 allows us.

Without protections: 
([matrix-normalNoHelp](submission_evidence/use_case_6/matrix-normalNoHelp/matrix.json))

```bash
python final_project/distributed_ai_lab.py matrix --use-case 6 --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC --problems slow-documents ai-worker-unavailable surge
```

With my protection chain: 
([matrix-normalWithHelp](submission_evidence/use_case_6/matrix-normalWithHelp/matrix.json))

add this exact order `--mitigation degrade --mitigation deadline --mitigation bulkhead --mitigation retry --mitigation circuit-breaker --mitigation attempt-timeout --deadline 7s --attempt-timeout 4s --max-attempts 3 --backoff exponential --jitter on --retry-policy transient --cancel-remote on`

- Without protections
run 03 is one of the runs that is just the surge problem.
([run 03](submission_evidence/use_case_6/matrix-normalNoHelp/03-surge/summary.json)): 118 of 150 requests reached an AI worker and completed. The other 32 were refused instantly as `overloaded`, because all 4 admission slots were busy. The 50% target was met (118).
- With my protections 
([run 03](submission_evidence/use_case_6/matrix-normalWithHelp/03-surge/summary.json)): Exactly half was completed and the other 75 received labeled study guidance (`degraded`).

The protections made the surge worse. The designs did pass the requirement of at least 50% completed plans.

Now, let's see how an increase of capacity changes things.


Without protections:
([matrix-changedNohelp](submission_evidence/use_case_6/matrix-changedNohelp/matrix.json))

```bash
python final_project/distributed_ai_lab.py matrix --use-case 6 --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC --runners 4 --workers 8 --problems slow-documents ai-worker-unavailable surge
```

With the protection chain:
([matrix-changedWithHelp](submission_evidence/use_case_6/matrix-changedWithHelp/matrix.json))

add this exact order `--mitigation degrade --mitigation deadline --mitigation bulkhead --mitigation retry --mitigation circuit-breaker --mitigation attempt-timeout --deadline 7s --attempt-timeout 4s --max-attempts 3 --backoff exponential --jitter on --retry-policy transient --cancel-remote on`

- Without protections 
([run 03](submission_evidence/use_case_6/matrix-changedNohelp/03-surge/summary.json)): all 150 requests reached an AI worker and completed. More AI workers and admission slots gave enough capacity for the extra demand.
- With my protections
([run 03](submission_evidence/use_case_6/matrix-changedWithHelp/03-surge/summary.json)): 120 reached an AI worker and completed. The other 30 never reached a worker: the bulkhead turned them away instantly, and degrade gave each one labeled study guidance. The 50% requirement was met with 120 requests completed.


Capacity matters for surge as the amount of AI workers and admission slots are too low. Raising the capacity took the surge from 118 to 150 completed plans.

Another thing to think about is the protections that it uses. During normal default capacity, the protections dropped from 118 to 75. During max capacity, the protections dropped from 150 to 120. The bulkhead is the tradeoff. Every request that hit the 8 second limit gets a labeled guidance instead of an error.

## 4. My three problems and predictions

| Problem | What happens and why it matters | CLI name | My prediction |
| --- | --- | --- | --- |
| A: Slow document preparation | From 5 to 25 seconds, every document (`summarize`) task takes 3 seconds longer, about 3.35 s instead of 0.35 s. It is "slow dependency" because slow work holds admission slots and AI worker slots longer. Capacity runs out and even requests can be refused or delayed before they are sent. Student still need an answer within 8 seconds. | `slow-documents` | Requests will be delayed and take longer than 8 seconds|
| B: Unavailable AI worker | From 5 to 25 seconds, one AI worker refuses every new attempt. Requests keep being sent to the dead worker. "Partial failure" happens and the rest of the service is healthy, but some calls fail. We have to retry, maintain idempotency, and follow the circuit breaker process. | `ai-worker-unavailable` | Requests will fail during the fault. That can be more than half of requests|
| C: Demand surge| From 5 to 25 seconds, each arrival brings 2 extra submissions, so 150 requests are offered instead of 60. The service is overloaded as more work arrives than the service can handle. The service must coordinate requests to serve (load shedding and graceful degradation) instead of letting everyone wait. | `surge` | For normal capacity, the run will fail. At max capacity, the run will be somewhat be alright.|


The essential single-problem checks are already included: slow documents alone is matrix run 01 and the unavailable worker alone is run 02, in both [matrix-changedNohelp](submission_evidence/use_case_6/matrix-changedNohelp/matrix.json) and [matrix-changedWithHelp](submission_evidence/use_case_6/matrix-changedWithHelp/matrix.json).

## 5. Experiments and evidence


We have concluded that we will use the max capacity for the rest of our experiments.
using this flag : `--runners 4 --workers 8`

A = slow documents, B = unavailable AI worker, C = Demand Surge

| Schedule | Prediction | Without protections: outcome and evidence | With protections: outcome and evidence |
| --- | --- | --- | --- |
| No problem | All 60 fresh within 8 s. | 60 of 60 requests are booked: Met [summary.json](submission_evidence/use_case_6/matrix-changedNohelp/00-baseline/summary.json) | 60 of 60 request are booked: Met [summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/00-baseline/summary.json) |
| A (run 01) | Requests will be slow down so they may pass 8 seconds. | 56 of 60 are booked with 4 `overloaded`: Met [summary.json](submission_evidence/use_case_6/matrix-changedNohelp/01-slow-documents/summary.json) | 52 of 60 are booked with 8 `degraded`, 2 retries: Met [summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/01-slow-documents/summary.json) |
| B (run 02) | Many requests will fail during the fault. With more than have the request not going through. | 48 of 60 are booked with 12 having `dependency-error`: Met [summary.json](submission_evidence/use_case_6/matrix-changedNohelp/02-ai-worker-unavailable/summary.json) | 60 of 60 are booked with only 12 retries: Met [summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/02-ai-worker-unavailable/summary.json) |
| C (run 03) | Surge should be fine for the max capacity. | 150 of 150 request are booked.: Met [summary.json](submission_evidence/use_case_6/matrix-changedNohelp/03-surge/summary.json) | 120 of 150 are booked with 30 `degraded`: Met [summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/03-surge/summary.json) |
| A→B (run 04) | I think there will be requests being booked over 8 seconds. Some failed bookings are well. | 49 of 60 requests are booked with 3 `overloaded` and 8 `dependency-error`: Met [summary.json](submission_evidence/use_case_6/matrix-changedNohelp/04-slow-documents-then-ai-worker-unavailable/summary.json) | 52 of 60 aer booked with 8 `degraded` and 13 retries: Met [summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/04-slow-documents-then-ai-worker-unavailable/summary.json) |
| B→A (run 06) | There will some be 2 computers handling the surge | 45 of 60 are booked with 3 `overloaded` and 12 `dependency-error`: Met [summary.json](submission_evidence/use_case_6/matrix-changedNohelp/06-ai-worker-unavailable-then-slow-documents/summary.json) | 55 of 60 are booked with 5 `degraded` and 23 retries. Met [summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/06-ai-worker-unavailable-then-slow-documents/summary.json) |
| A→C (run 05) | Request will take too long because of the surge. | 66 of 120 are booked with 54 `overloaded`: Met [summary.json](submission_evidence/use_case_6/matrix-changedNohelp/05-slow-documents-then-surge/summary.json) | 75 of 120 are booked with 45 `degraded` and 16 retries. Met [summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/05-slow-documents-then-surge/summary.json) |
| C→A (run 08) | Request will take too long because of the surge. | 98 of 150 are booked with 52 `overloaded`: Met [summary.json](submission_evidence/use_case_6/matrix-changedNohelp/08-surge-then-slow-documents/summary.json) | 95 of 150 are booked with 55 `degraded` and 5 retries: Met [summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/08-surge-then-slow-documents/summary.json) |
| B→C (run 07) | A quarter of request will fail as on computer is down. | 93 of 120 are booked with 27 `dependency-error`: Met [summary.json](submission_evidence/use_case_6/matrix-changedNohelp/07-ai-worker-unavailable-then-surge/summary.json) | 104 of 120 are booked with 16 `degraded` and 23 retries: Met [summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/07-ai-worker-unavailable-then-surge/summary.json) |
| C→B (run 09) | A quarter of request will fail as on computer is down. | 128 of 150 are booked with 22 `dependency-error`: Met [summary.json](submission_evidence/use_case_6/matrix-changedNohelp/09-surge-then-ai-worker-unavailable/summary.json) | 120 of 150 are booked with 30 `degraded` and 24 retries: Met [summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/09-surge-then-ai-worker-unavailable/summary.json) |
| A→B→C (run 10) | Being slow at the start with a sudden unavailable worker plus the surge. I think most of the request will fail. | 58 of 90 are booked with 17 `overloaded` and 15 `dependency-error`: Met [summary.json](submission_evidence/use_case_6/matrix-changedNohelp/10-slow-documents-then-ai-worker-unavailable-then-surge/summary.json) | 64 of 90 are booked with 26 `degraded` and 27 retries: Met [summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/10-slow-documents-then-ai-worker-unavailable-then-surge/summary.json) |
| A→C→B (run 11) | Being slow at the start with a sudden unavailable worker plus the surge. I think most of the request will fail. | 61 of 120 are booked with 47 `overloaded` and 12 `dependency-error`: Met  [summary.json](submission_evidence/use_case_6/matrix-changedNohelp/11-slow-documents-then-surge-then-ai-worker-unavailable/summary.json) | 71 of 120 are booked with 49 `degraded` and 30 retries: Met [summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/summary.json) |
| B→A→C (run 12) | An unavailable worker at the start with slow documents and surge added. I think this should meet minimum requirements. | 51 of 90 are booked with 20 `overloaded` and 19 `dependency-error`. Met [summary.json](submission_evidence/use_case_6/matrix-changedNohelp/12-ai-worker-unavailable-then-slow-documents-then-surge/summary.json) | 63 of 90 are booked with 27 `degraded` and 35 retries: Met [summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/12-ai-worker-unavailable-then-slow-documents-then-surge/summary.json) |
| B→C→A (run 13) | An unavailable worker at the start with slow documents and surge added. I think this should meet minimum requirements. | 74 of 120 are booked with 19 `overloaded` and 27 `dependency-error`: Met [summary.json](submission_evidence/use_case_6/matrix-changedNohelp/13-ai-worker-unavailable-then-surge-then-slow-documents/summary.json) | 88 of 120 are booked with 32 `degraded` and 29 retries: Met [summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/13-ai-worker-unavailable-then-surge-then-slow-documents/summary.json) |
| C→A→B (run 14) | The surge comes first with slow documents plus a sudden unavailable worker. It should meet the requirement| 93 of 150 are booked with 46 `overloaded` and 11 `dependency-error`: Met [summary.json](submission_evidence/use_case_6/matrix-changedNohelp/14-surge-then-slow-documents-then-ai-worker-unavailable/summary.json) | 92 of 150 are booked with 58 `degraded` and 22 retries: Met  [summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/14-surge-then-slow-documents-then-ai-worker-unavailable/summary.json) |
| C→B→A (run 15) | The surge comes first with slow documents plus a sudden unavailable worker. It should meet the requirement. | 110 of 150 are booked with 18 `overloaded` and 22 `dependency-error`: Met [summary.json](submission_evidence/use_case_6/matrix-changedNohelp/15-surge-then-ai-worker-unavailable-then-slow-documents/summary.json) | 105 of 150 are booked with 45 `degraded` and 32 retries: Met [summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/15-surge-then-ai-worker-unavailable-then-slow-documents/summary.json) |

All were within 8 seconds, 0 one-sided bookings, 0 pending, and notifications records are completed plans.

Commands used:
**Baseline** 
([FirstRun_Default](submission_evidence/use_case_6/FirstRun_Default/summary.json)): 60 of 60 completed with the case defaults.

```bash
python final_project/distributed_ai_lab.py run --use-case 6 --requests 60 --duration 60s --event-use notifications
```

**Matrix without protections** 
([matrix-changedNohelp](submission_evidence/use_case_6/matrix-changedNohelp/matrix.json), settings in [config.json](submission_evidence/use_case_6/matrix-changedNohelp/00-baseline/config.json)):

```bash
python final_project/distributed_ai_lab.py matrix --use-case 6 \
  --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC \
  --runners 4 --workers 8 \
  --problems slow-documents ai-worker-unavailable surge
```

**Matrix with protections** 
([matrix-changedWithHelp](submission_evidence/use_case_6/matrix-changedWithHelp/matrix.json), settings in [config.json](submission_evidence/use_case_6/matrix-changedWithHelp/00-baseline/config.json)):

```bash
python final_project/distributed_ai_lab.py matrix --use-case 6 \
  --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC \
  --runners 4 --workers 8 \
  --problems slow-documents ai-worker-unavailable surge \
  --mitigation degrade --mitigation deadline --mitigation bulkhead \
  --mitigation retry --mitigation circuit-breaker --mitigation attempt-timeout \
  --deadline 7s --attempt-timeout 4s --max-attempts 3 \
  --backoff exponential --jitter on --retry-policy transient --cancel-remote on
```



Additional probes:
- Earlier matrices at default capacity (2 AI workers, 4 application workers), without protections ([matrix-normalNoHelp](submission_evidence/use_case_6/matrix-normalNoHelp/matrix.json)) and with them ([matrix-normalWithHelp](submission_evidence/use_case_6/matrix-normalWithHelp/matrix.json)): the 50% target was met in only 5 and 6 of 15 schedules, which is why I raised capacity.
- Changed protection order ([matrix-changedOrderChange](submission_evidence/use_case_6/matrix-changedOrderChange/matrix.json)).
- Network-partition probe with the final design ([run-Proposal1](submission_evidence/use_case_6/run-Proposal1/summary.json)) and without the circuit breaker ([run-Proposal2](submission_evidence/use_case_6/run-Proposal2/summary.json)).
- Storage experiments ([SAGA_default](submission_evidence/use_case_6/SAGA_default/summary.json), [TwoPhaseCommit_default](submission_evidence/use_case_6/TwoPhaseCommit_default/summary.json), [TwoPC_Partition1](submission_evidence/use_case_6/TwoPC_Partition1/summary.json), [TwoPC_ackAll2](submission_evidence/use_case_6/TwoPC_ackAll2/summary.json)).
- Messaging experiments ([TwoPC_DirectMM](submission_evidence/use_case_6/TwoPC_DirectMM/summary.json), [TwoPC_QueueMM](submission_evidence/use_case_6/TwoPC_QueueMM/summary.json), [TwoPC_DirectStream](submission_evidence/use_case_6/TwoPC_DirectStream/summary.json), [TwoPC_DirectStreamInbox](submission_evidence/use_case_6/TwoPC_DirectStreamInbox/summary.json)).

Essential single-problem checks are inside both matrices: slow documents alone is run 01 and the unavailable AI worker alone is run 02 ([matrix-changedNohelp](submission_evidence/use_case_6/matrix-changedNohelp/matrix.json), [matrix-changedWithHelp](submission_evidence/use_case_6/matrix-changedWithHelp/matrix.json)).


Failure:

The matrix without protection had 15 runs that met the required 50% completed plans. The students who missed a plan got an error.
The errors were "dependency-error" and "overloaded.
For "dependency-error", the requests were sent to a dead AI worker.
For "overloaded", every admission slot was busy so the requests were refused.

The matrix with protections had no errors given to the students. Students who missed a plan got labeled study guidance (`degrade`)

For all four experiments, there was no pending work.


**Unexpected results.**
- My prediction for A was wrong: no request passed 8 seconds. 
- My prediction for B was right for the default capacity. But with 4 AI workers, a dead worker got about a quarter of requests. Meaning only a quarter of the request failed.
- The protections reduced the completed plans when the surge problem comes first. Comparison between without protection vs. with protections: C (150 → 120), C→A (98 → 95), C→B (128 → 120), C→A→B (93 → 92) and C→B→A (110 → 105). The bulkhead made 4 admission slots for chats and 4 for documents. The surge bursts sent 3 request at once so they filled up a part of the bulkhead even while other AI workers were free. The protections turned every error into guidance.

## 6. Protection order

Here is the protection order I have chosen:
```bash
--mitigation degrade --mitigation deadline --mitigation bulkhead \
--mitigation retry --mitigation circuit-breaker --mitigation attempt-timeout \
--deadline 7s --attempt-timeout 4s --max-attempts 3 \
--backoff exponential --jitter on --retry-policy transient --cancel-remote on
```

1. "degrade" surrounds everything below it. So if anything fails inside, the error gets labeled as study guidance instead. 
2. "deadline" surrounds the bulkhead and everything below. It gives requests 7 seconds (including waits and retries).
3. "bulkhead" surrounds the retries and circuit breaker. Request are only accepted by the admission slots if they are free.
4. "retry" surrounds the circuit breaker and everything below. Basically allows 3 attempts before deciding to stop and put failure
5. "attempt-timeout" is the last one. One call has a 4 second timeout to a AI worker. If they don't response, it gives up.


The changed order moved "degrade" from first to the third spot. So "deadline" is first, "bulkhead" second, and "degrade" is third.

```bash
python final_project/distributed_ai_lab.py matrix --use-case 6 \
  --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC \
  --runners 4 --workers 8 \
  --problems slow-documents ai-worker-unavailable surge \
  --mitigation deadline --mitigation bulkhead --mitigation degrade \
  --mitigation retry --mitigation circuit-breaker --mitigation attempt-timeout \
  --deadline 7s --attempt-timeout 4s --max-attempts 3 \
  --backoff exponential --jitter on --retry-policy transient --cancel-remote on
```

Evidence: [matrix-changedOrderChange](submission_evidence/use_case_6/matrix-changedOrderChange/matrix.json), settings in [config.json](submission_evidence/use_case_6/matrix-changedOrderChange/00-baseline/config.json). The original order is [matrix-changedWithHelp](submission_evidence/use_case_6/matrix-changedWithHelp/matrix.json).

| Schedule | Order | Completed | Guidance (`degraded`) | Bare refusal (`overloaded`) | Entered `degrade` | Retries | AI worker starts |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A→C, pair ([original](submission_evidence/use_case_6/matrix-changedWithHelp/05-slow-documents-then-surge/summary.json), [changed](submission_evidence/use_case_6/matrix-changedOrderChange/05-slow-documents-then-surge/summary.json)) | Original | 75 | 45 | 0 | 120 of 120 | 16 | 75 |
| | Changed | 75 | 0 | **45** | 75 of 120 | 16 | 75 |
| A→C→B, triple ([original](submission_evidence/use_case_6/matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/summary.json), [changed](submission_evidence/use_case_6/matrix-changedOrderChange/11-slow-documents-then-surge-then-ai-worker-unavailable/summary.json)) | Original | 71 | 49 | 0 | 120 of 120 | 30 | 71 |
| | Changed | 71 | 3 | **46** | 74 of 120 | 30 | 71 |
| C→A→B, triple ([original](submission_evidence/use_case_6/matrix-changedWithHelp/14-surge-then-slow-documents-then-ai-worker-unavailable/summary.json), [changed](submission_evidence/use_case_6/matrix-changedOrderChange/14-surge-then-slow-documents-then-ai-worker-unavailable/summary.json)) | Original | 92 | 58 | 0 | 150 of 150 | 22 | 92 |
| | Changed | 92 | 4 | **54** | 96 of 150 | 22 | 92 |

Both orders completed the same number of requests, made the same number of retries, and reached the same bulkhead peaks. There were no wait times.

What changed?: In the original protection order, every student who didn't get a plan got labeled as study guidance. With the changed protection order, most of those plans got labeled as overloaded. The reason for this is because the "bulkhead" was placed before "degrade". So as the bulkhead turns away requests, the request don't go through degrade mitigation.

Why protection order matters?: A request goes through a protection one at a time. So it is very important to decide on which protection goes first.When "degrade" is first, it was able to catch every problem. For the problems that were unable to be solved, they were labeled "study guidance". The changed protection order has bulkhead before degradation, which means we have 4 chat slots and 4 documents slots. We have two sides chats and documents. When one of those sides are full, the students get labeled as overloaded and not degrade (study guidance). So, the student receives "overloaded".

## 7. Recovery and streaming investigation


Every completed plan must have one notification record. But guidance only and failed requests cannot have one. Another thing is that every submission must have an outcome. For recovery checks, we need to check whether the service leaves anything undone, duplicated, or half-done (one-sided bookings)

I have four experiments. Some being pervious experiments that were discussed earlier.

### 1. Duplicate deliveries:
I have introduced the duplication problem through "STREAM". One with inbox on and the other off.
```bash
python final_project/distributed_ai_lab.py run --use-case 6 \
  --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC \
  --messaging-streaming STREAM --messaging-use events \
  --fault duplicate-events@5s --recover-at 25s
```

```bash
python final_project/distributed_ai_lab.py run --use-case 6 \
  --requests 60 --duration 60s \
  --event-use notifications \
  --atomic-commit TWO_PC \
  --messaging-streaming STREAM --messaging-use events \
  --inbox on \
  --fault duplicate-events@5s --recover-at 25s
```

| | Inbox off ([TwoPC_DirectStream](submission_evidence/use_case_6/TwoPC_DirectStream/summary.json)) | Inbox on ([TwoPC_DirectStreamInbox](submission_evidence/use_case_6/TwoPC_DirectStreamInbox/summary.json)) |
| --- | --- | --- |
| Completed plans | 60 | 60 |
| Messages delivered | 105 (60 + 45 copies) | 105 (60 + 45 copies) |
| Notification records | 105 | 60 |
| Unread at 60 s (reader lag) | 0 | 0 |
| One notification per plan | Not met | Met |

For both runs, every request was a completed plan. But for the inbox off version, the notifications were duplicated.


### 2. Queued requests:
I did a Queued test.
```bash
python final_project/distributed_ai_lab.py run --use-case 6 \
  --requests 60 --duration 60s \
  --event-use notifications \
  --atomic-commit TWO_PC \
  --messaging-streaming QUEUE --messaging-use requests \
  --fault slow-documents@5s --recover-at 25s
```

The request were sent through a queue during slow documents. ([TwoPC_QueueMM](submission_evidence/use_case_6/TwoPC_QueueMM/summary.json)) was the experiment where all 60 request were delivered but 28 students got their completed plan after 8 seconds. Therefore not meeting the requirement of use_case_6

### 3. Storage after a network split:
I have investigated different storage using a network split to analyze it. The network split being `n2` being cut off from the rest/
- With SAGA 
([SAGA_default](submission_evidence/use_case_6/SAGA_default/observations.jsonl)), 9 bookings were labeled `compensated`, but were recorded with the room saved and tutor missing. The attempt to undo the step did not remove the room. 
- With TWO_PC 
([TwoPhaseCommit_default](submission_evidence/use_case_6/TwoPhaseCommit_default/observations.jsonl)), the 26 bookings that couldn't reach the split `n2` has no records saved. The other 34 completed has exactly one notification.
- With ACK_ALL
([TwoPC_ackAll2](submission_evidence/use_case_6/TwoPC_ackAll2/observations.jsonl)), 19 requests were reported `completed`, but their save was marked unconfirmed (`write_acknowledged: false`). 

### 4. Recovery in matrices
For all 5 experiments of matrices, there were no unfinished requests so `pending_request = 0`. They all has completed plans with exactly one notification, no one-sided booking, and no request longer than 8 seconds.

Things to note:
- All requests sent to dead AI workers failed (23 at default capacity, 12 at max; run 02 of [matrix-normalNoHelp](submission_evidence/use_case_6/matrix-normalNoHelp/02-ai-worker-unavailable/summary.json) and [matrix-changedNohelp](submission_evidence/use_case_6/matrix-changedNohelp/02-ai-worker-unavailable/summary.json)).
- With my protection order experiments, the protection order matters.
- Retry and circuit breaker had all 60 completed plans (run 02 of [matrix-normalWithHelp](submission_evidence/use_case_6/matrix-normalWithHelp/02-ai-worker-unavailable/summary.json) and [matrix-changedWithHelp](submission_evidence/use_case_6/matrix-changedWithHelp/02-ai-worker-unavailable/summary.json)). The failed requests were given to a working worker. The breaker stopped sending work to the dead one.


## 8. Recommendation and limitations


### Final command

This is the final conclusion of my experiments:

```bash
python final_project/distributed_ai_lab.py run --use-case 6 \
  --requests 60 --duration 60s --event-use notifications \
  --atomic-commit TWO_PC \
  --runners 4 --workers 8 \
  --mitigation degrade --mitigation deadline --mitigation bulkhead \
  --mitigation retry --mitigation circuit-breaker --mitigation attempt-timeout \
  --deadline 7s --attempt-timeout 4s --max-attempts 3 \
  --backoff exponential --jitter on --retry-policy transient --cancel-remote on
```

The final configurations of my command:

|  |  |
| --- | --- |
| Storage | `TWO_PC`, with defaults `HASH_MOD`, `ACK_QUORUM`|
| Messaging | `DIRECT` for requests and for notifications |
| Capacity | 4 AI workers × 2 computations each, 8 application workers |
| Protections (outermost first) | degrade → deadline (7s) → bulkhead → retry (max 3, exponential with jitter, transient errors only) → circuit breaker → attempt timeout (4s), with remote cancellation on |


This command was a result of ([matrix-changedWithHelp](submission_evidence/use_case_6/matrix-changedWithHelp/matrix.json)) experiment.

The required network-partition probe test was used for this command: ([run-Proposal1](submission_evidence/use_case_6/run-Proposal1/summary.json))

| Fixed requirement | Folder | Verdict | Evidence |
| --- | --- | --- | --- |
| All 60 fresh plans within 8 seconds in normal service, both records saved | `matrix-changedWithHelp` (run 00) | Met | 60 of 60 are booked slowest about 0.44 seconds. Evidence: [summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/00-baseline/summary.json), [observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/00-baseline/observations.jsonl) |
| At least 50% fresh plans within 8 seconds during failures | `matrix-changedWithHelp` (runs 01–15) | Met in all 15 schedules | Evidence: [matrix.json](submission_evidence/use_case_6/matrix-changedWithHelp/matrix.json), [run 11 summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/summary.json) |
| Every other request answered within 8 seconds with guidance or an explicit failure | `matrix-changedWithHelp` (runs 01–15) | Met | 0 requests at or over 8 seconds in any run: every unbooked request was labeled `degraded`. Evidence: [matrix.json](submission_evidence/use_case_6/matrix-changedWithHelp/matrix.json), [run 11 observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/observations.jsonl) |
| Guidance never counted or shown as a booking | `matrix-changedWithHelp` (runs 01–15) | Met | `degraded` requests have no booking record and no notification. Evidence: [run 11 observations.jsonl](submission_evidence/use_case_6/matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/observations.jsonl), [run 11 summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/summary.json) |
| No one-sided booking | `matrix-changedWithHelp` (runs 00–15), `run-Proposal1` | Met | 0 partial effects in all 16 runs and in the partition probe. [matrix-changedWithHelp](submission_evidence/use_case_6/matrix-changedWithHelp/), [run-Proposal1 observations.jsonl](submission_evidence/use_case_6/run-Proposal1/observations.jsonl), [run-Proposal1 events.jsonl](submission_evidence/use_case_6/run-Proposal1/events.jsonl) |
| Exactly one notification per completed plan by the end of the 60 seconds duration | `matrix-changedWithHelp` (runs 00–15) | Met | Evidence: [matrix-changedWithHelp](submission_evidence/use_case_6/matrix-changedWithHelp/), [run 11 summary.json](submission_evidence/use_case_6/matrix-changedWithHelp/11-slow-documents-then-surge-then-ai-worker-unavailable/summary.json) |
| Every request has a final outcome by 60 seconds| `matrix-changedWithHelp` (runs 00–15) | Met | 0 pending in `pending_request`. Evidence: [matrix.json](submission_evidence/use_case_6/matrix-changedWithHelp/matrix.json) |

|  |  |  |  |
| --- | --- | --- | --- |
| Partition probe: Every booking is complete or not at all and within 8 seconds | `run-Proposal1` | Met | `run-Proposal1`: 32 completed, 28 `degraded`, 0 one-sided, slowest 1.58 seconds. [summary.json](submission_evidence/use_case_6/run-Proposal1/summary.json), [observations.jsonl](submission_evidence/use_case_6/run-Proposal1/observations.jsonl) |


### Tradeoffs

- We used the maximum capacity for AI workers and application workers. In normal operations, only 2 AI workers were ever busy. The rest were not being used.
- The bulkhead during surge first runs reduced completed plans. The surge can fill up a side of the bulkhead while other parts how room for more.
- Having two phase commit will only save a booking on one computer (SAGA saves on more than one). If that computer were to split or fail, the booking would be gone.
- When the circuit breaker finds a retry that keeps failing, it was stop trying completely (This would save time and work).

### Other Information

Unresolved Problems:

- The experiments had computer `n2` as the one being split from the network. So the leader (`n0`) is always the same. There wasn't a situation where the leader is cut off.  That is untested for use case 6.
- The bulkhead turns away requests during surge first runs.
- For my command, the retry starts from the beginning rather than the step that failed.


There are situations where other configurations are most preferable.
For example, when the capacity is limited or expensive, you would use the default capacity with protection.
Another example is when you need a history of the booking history. You would prefer the notification to be in a STREAM rather than DIRECT.

## 9. Individual contribution and sources

[Explain what you personally ran, observed, and analyzed. Cite readings and link the evidence in your case's `submission_evidence/use_case_6/` folder. Commit your report and complete evidence folder to your group repository's main branch.]

I ran all 16 experiments, which includes the SAGA experiment, all Two Phase Commit experiments, matrix experiments, and proposal experiments.

The three major problems I chose are the slow documents, an available AI worker, and a demand surge.

To observe and analysis the experiments I have looked at the `summary.json`, `observations.jsonl`, `events.jsonl`, and the `config.json`. I have looked at the respone times, notification counts, pending works, and one-sided bookings. For the matrix, I have looked at the `matrix.json`.

 Folder | Experiment |
| --- | --- |
| [FirstRun_Default](submission_evidence/use_case_6/FirstRun_Default/summary.json) | Baseline with case defaults |
| [SAGA_default](submission_evidence/use_case_6/SAGA_default/summary.json) | SAGA during a network split |
| [TwoPhaseCommit_default](submission_evidence/use_case_6/TwoPhaseCommit_default/summary.json) | TWO_PC during a network split |
| [TwoPC_Partition1](submission_evidence/use_case_6/TwoPC_Partition1/summary.json) | KEY_RANGE during a network split |
| [TwoPC_ackAll2](submission_evidence/use_case_6/TwoPC_ackAll2/summary.json) | ACK_ALL during a network split |
| [TwoPC_DirectMM](submission_evidence/use_case_6/TwoPC_DirectMM/summary.json) | Requests DIRECT, slow documents |
| [TwoPC_QueueMM](submission_evidence/use_case_6/TwoPC_QueueMM/summary.json) | Requests through a QUEUE, slow documents |
| [TwoPC_DirectStream](submission_evidence/use_case_6/TwoPC_DirectStream/summary.json) | Notifications through a stream, inbox off |
| [TwoPC_DirectStreamInbox](submission_evidence/use_case_6/TwoPC_DirectStreamInbox/summary.json) | Notifications through a stream, inbox on |
| [matrix-normalNoHelp](submission_evidence/use_case_6/matrix-normalNoHelp/matrix.json) | Default capacity, no protections |
| [matrix-normalWithHelp](submission_evidence/use_case_6/matrix-normalWithHelp/matrix.json) | Default capacity, protections |
| [matrix-changedNohelp](submission_evidence/use_case_6/matrix-changedNohelp/matrix.json) | Maximum capacity, no protections (required matrix) |
| [matrix-changedWithHelp](submission_evidence/use_case_6/matrix-changedWithHelp/matrix.json) | Final design, all 16 schedules (required matrix) |
| [matrix-changedOrderChange](submission_evidence/use_case_6/matrix-changedOrderChange/matrix.json) | Changed protection order |
| [run-Proposal1](submission_evidence/use_case_6/run-Proposal1/summary.json) | Final design, network-partition probe |
| [run-Proposal2](submission_evidence/use_case_6/run-Proposal2/summary.json) | Final design without the circuit breaker, network split |


Here are the commands for each one:

**FirstRun_Default**
```bash
python final_project/distributed_ai_lab.py run --use-case 6 --requests 60 --duration 60s --event-use notifications
```

**SAGA_default**
```bash
python final_project/distributed_ai_lab.py run --use-case 6 --requests 60 --duration 60s --event-use notifications --fault network-split@5s --recover-at 25s
```

**TwoPhaseCommit_default**
```bash
python final_project/distributed_ai_lab.py run --use-case 6 --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC --fault network-split@5s --recover-at 25s
```

**TwoPC_Partition1**
```bash
python final_project/distributed_ai_lab.py run --use-case 6 --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC --partitioning KEY_RANGE --fault network-split@5s --recover-at 25s
```

**TwoPC_ackAll2**
```bash
python final_project/distributed_ai_lab.py run --use-case 6 --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC --write-completion ACK_ALL --fault network-split@5s --recover-at 25s
```

**TwoPC_DirectMM**
```bash
python final_project/distributed_ai_lab.py run --use-case 6 --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC --messaging-streaming DIRECT --messaging-use requests --fault slow-documents@5s --recover-at 25s
```

**TwoPC_QueueMM**
```bash
python final_project/distributed_ai_lab.py run --use-case 6 --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC --messaging-streaming QUEUE --messaging-use requests --fault slow-documents@5s --recover-at 25s
```

**TwoPC_DirectStream**
```bash
python final_project/distributed_ai_lab.py run --use-case 6 --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC --messaging-streaming STREAM --messaging-use events --fault duplicate-events@5s --recover-at 25s
```

**TwoPC_DirectStreamInbox**
```bash
python final_project/distributed_ai_lab.py run --use-case 6 --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC --messaging-streaming STREAM --messaging-use events --inbox on --fault duplicate-events@5s --recover-at 25s
```

**matrix-normalNoHelp**
```bash
python final_project/distributed_ai_lab.py matrix --use-case 6 --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC --problems slow-documents ai-worker-unavailable surge
```

**matrix-normalWithHelp**
```bash
python final_project/distributed_ai_lab.py matrix --use-case 6 --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC --problems slow-documents ai-worker-unavailable surge --mitigation degrade --mitigation deadline --mitigation bulkhead --mitigation retry --mitigation circuit-breaker --mitigation attempt-timeout --deadline 7s --attempt-timeout 4s --max-attempts 3 --backoff exponential --jitter on --retry-policy transient --cancel-remote on
```

**matrix-changedNohelp**
```bash
python final_project/distributed_ai_lab.py matrix --use-case 6 --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC --runners 4 --workers 8 --problems slow-documents ai-worker-unavailable surge
```

**matrix-changedWithHelp**
```bash
python final_project/distributed_ai_lab.py matrix --use-case 6 --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC --runners 4 --workers 8 --problems slow-documents ai-worker-unavailable surge --mitigation degrade --mitigation deadline --mitigation bulkhead --mitigation retry --mitigation circuit-breaker --mitigation attempt-timeout --deadline 7s --attempt-timeout 4s --max-attempts 3 --backoff exponential --jitter on --retry-policy transient --cancel-remote on
```

**matrix-changedOrderChange**
```bash
python final_project/distributed_ai_lab.py matrix --use-case 6 --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC --runners 4 --workers 8 --problems slow-documents ai-worker-unavailable surge --mitigation deadline --mitigation bulkhead --mitigation degrade --mitigation retry --mitigation circuit-breaker --mitigation attempt-timeout --deadline 7s --attempt-timeout 4s --max-attempts 3 --backoff exponential --jitter on --retry-policy transient --cancel-remote on
```

**run-Proposal1**
```bash
python final_project/distributed_ai_lab.py run --use-case 6 --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC --runners 4 --workers 8 --mitigation degrade --mitigation deadline --mitigation bulkhead --mitigation retry --mitigation circuit-breaker --mitigation attempt-timeout --deadline 7s --attempt-timeout 4s --max-attempts 3 --backoff exponential --jitter on --retry-policy transient --cancel-remote on --fault network-split@5s --recover-at 25s
```

**run-Proposal2**
```bash
python final_project/distributed_ai_lab.py run --use-case 6 --requests 60 --duration 60s --event-use notifications --atomic-commit TWO_PC --runners 4 --workers 8 --mitigation degrade --mitigation deadline --mitigation bulkhead --mitigation retry --mitigation attempt-timeout --deadline 7s --attempt-timeout 4s --max-attempts 3 --backoff exponential --jitter on --retry-policy transient --cancel-remote on --fault network-split@5s --recover-at 25s
```
