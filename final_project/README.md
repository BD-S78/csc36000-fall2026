# Final project: making decisions for a distributed AI service

You will run an instructor-provided system, change its command-line options, introduce problems, and explain what you learn. **You do not need to write application code.** The project lasts **2.5 weeks**; use the deadline announced in class.

The system is called `distributed_ai_lab.py`. It simulates seven **distributed AI service workflows**: applications whose request handling, response generation, record storage, and message processing are shared among components that can run on different computers. Those components must communicate to accept a user's request, obtain an answer, save records, and return an outcome. Each run handles **one use case**, using a finite, repeatable set of requests. The lab supplies fixed example responses, distributed storage policies, the optional messaging/streaming plugin, and failure simulations. You decide how the service should behave.

Your goal is to meet the stated outcomes and defend the configuration that you choose for your case. A configuration that works well for live captions may be a poor choice for a paid report. Turning on every option is not a good argument: each choice has a cost.

The instructor provides the complete system. Your task is to run experiments, compare configurations, and explain your decisions in your individual Markdown report. You are not required to write application code.

## Words used in this lab

- **AI service** means the whole application used by a person, such as the writing assistant. It includes ordinary request-handling code, storage, message delivery, and the component responsible for producing an answer. The case titles name these applications.
- **Distributed AI service workflow** means the sequence of steps that handles a request across those separate components. They exchange requests, results, and updates; they can become slow or unavailable independently. Accepting a request, retrying a failed call, saving a revision, and recording a charge are workflow steps. They do not require an AI model to make those decisions; your command-line settings control them in this lab.
- **AI model** means the trained AI software that would produce an answer in a real service. This lab supplies fixed example answers; it does not train or run an AI model.
- **AI worker** means the service component responsible for producing the requested caption, revision, label, summary, or plan. A real worker would run or call an AI model. The lab simulates that component with fixed responses, elapsed time, and limited capacity. The `--runners` option sets how many AI workers are available; `--runner-capacity` sets how many computations each can handle at once.
- **Application workers** provide request-handling capacity outside response generation. The `--workers` setting controls admission capacity used by protections such as queues and bulkheads; it does not set the number of AI models or AI workers.
- **Storage nodes** are the three simulated storage computers, named `n0`, `n1`, and `n2`. They hold records and exchange updates according to your placement, copying, and coordination choices. They are separate from the AI workers. A record's **key** is its identifier, such as the name of the photograph whose labels are being saved.
- **Simulation** means the lab's representation of service behavior, including delays and failures. We use this word for the experiment, rather than calling the experiment a "model."
- **Fault** means the particular problem you introduce. `ai-worker-unavailable` makes one worker refuse new attempts until recovery. `ai-worker-slow` makes computations take eight times as long. Neither fault deletes AI software or stored data, or refers to an AI training-loss measurement.
- **Session models** describe promises about what a user sees when reading data, such as seeing their own latest write. This term is separate from the meaning of AI model.

## Why the distributed plugins matter

Imagine several computers working together: some accept requests, some produce responses, some hold copies of saved records, and some process notices about completed work. A response-producing worker can be available while a storage computer is unreachable. A user can receive a response while another component is still updating the history. Two computers can temporarily hold different versions of the same record.

The distributed storage and coordination plugins control the decisions needed between those components: where a record belongs, how to reach it, who can change it, how copies are maintained, when a save is confirmed, and how competing or repeated work is handled. The messaging/streaming plugin controls how work or completion notices move between components and whether they remain available to read again. The resilience options control what the workflow does when a component or communication path has a problem.

The terminal program **simulates this distributed service on one machine**. Its AI workers, three storage nodes, and message readers represent distinct participants. You do not start a cluster of real AI servers. You investigate the effects of distributing the work and data by changing the supplied plugins and introducing failures. Distributing the service workflow does not mean training one AI model across multiple computers.

## Individual work within a group

Each member selects **one different use case**. Two people in the same group may not select the same case. Different groups may reuse a case. There are seven cases, so this allocation supports groups of up to seven members.

Record your choices in `final_project/group_choices.md` in your group's repository:

| Member | Use case | Individual report |
| --- | --- | --- |
| Your name | 1 — AI lecture captions | `final_project/use_case_1.md` |

Each student submits their own Markdown file, named for their case: `use_case_1.md`, `use_case_2.md`, and so on. Put it in `final_project/` on the **main branch of your group's repository**. A file left only on a personal branch is not the final submission. Coordinate changes so that you preserve your teammates' files.

You may help each other install the lab, discuss concepts, and compare the requirements of your different cases. Each student's commands, observations, comparisons, and final reasoning must be their own. Submit your report and the complete experiment results in the evidence folder for your use case, as described below. You are not submitting new Python code.

## What happens to a request in a distributed AI service workflow?

Think of an AI service as an office that accepts requests and coordinates the work needed to answer them:

1. **A request arrives.** The service knows which customer and conversation it belongs to. Some requests are quick; others need longer document work. Some may be repeated.
2. **The service decides how work should enter.** It can call a worker directly, put the work in a queue, or put it in a retained stream. You choose whether messaging belongs here.
3. **The service applies your protections.** It may limit arrivals, wait for a free slot, enforce a time budget, try again, isolate a kind of work, or return a reduced service. The order matters.
4. **An AI worker performs the supplied task.** The lab produces a fixed example response and simulates the time and capacity used. There is no AI model training or real inference.
5. **The service records the outcome.** It uses the supplied storage and coordination policies to place, copy, read, and sometimes coordinate changes to records. It also records the authoritative lab result in a local database. These are separate stores so you can see when the distributed storage records disagrees with the recorded result.
6. **Other interested parts of the application may act.** For example, they might notify a user, retain a history, update a knowledge view, count activity, or record a fictional credit. You decide whether these activities should run directly or receive messages.
7. **The caller receives an outcome, and the experiment continues.** Some messages or work may still be waiting. A successful publication is not proof that a reader completed its task. A caller timeout is not proof that work stopped elsewhere.

Messaging can therefore be on the main work path, on an event path, on both, or absent. **It is not limited to background metrics, conversation memory, or usage records.**

## Get started

Keep the supplied course repository and your group's repository in separate folders. Run the commands below from the root of the **supplied course repository**, the directory containing both `week06/` and `final_project/`. The lab uses the supplied storage-node code and plugin implementations in that checkout. At submission time, copy your report and evidence into your group's repository as described below. Use Python 3.12 or later; the lab is checked with Python 3.12.

```bash
python3 -m venv .venv-ai-lab
source .venv-ai-lab/bin/activate
python -m pip install -r final_project/requirements.txt
python final_project/distributed_ai_lab.py list
python final_project/distributed_ai_lab.py describe --use-case 2
python final_project/distributed_ai_lab.py run --help
```

`list` gives a short introduction to each case. `describe --use-case 2` displays the writing-assistant story, follows a request through the service, and gives its exact requirements. Replace `2` with another case number to read that case.

On Windows, activate the environment with `.venv-ai-lab\Scripts\activate` instead. You do not need an API key, a paid AI account, Kafka, Docker, or separately running servers.

Try one baseline:

```bash
python final_project/distributed_ai_lab.py run \
  --use-case 2 --requests 60 \
  --output final_project/submission_evidence/use_case_2/writing-baseline
```

This command runs **only use case 2**, the writing assistant. `--requests 60` supplies 60 simulated base requests to that one use case; it does not run the other cases or divide 60 requests among them. Each request is one simulated submission, not a real person. With the default rate of three per simulated second, the 60 base requests arrive over about 20 simulated seconds. A request can succeed, fail, or still be pending; 60 requests does not mean 60 successful answers. A selected surge can add submissions, and use case 5 also supplies repeated submissions of some request IDs.

The lab automatically uses the same base workload when you repeat a use case with the same workload settings. This lets you compare configurations. Faults such as a surge can deliberately add submissions or change what happens.

The example paths use the folder for case 2; replace `use_case_2` with your selected case. Each output directory must be new. The lab refuses to overwrite an existing experiment. Omit `--output` to generate a new directory automatically. Simulated time advances immediately; a 40-second experiment does not require waiting 40 real seconds.

The case defaults are starting configurations, not recommended answers. The saved `config.json` lists the full configuration, including defaults you did not type.

## Choose one distributed AI service workflow

Start with the situation in each case. Picture the person using the service, follow their request, and identify what would disappoint them if something went wrong. Then read the exact requirements beneath the story.

**The outcomes in each case file are requirements set by the instructor. You choose the settings that help the service meet those requirements.** The numerical targets are assignment requirements, not numbers quoted from a study guide. The terminology for explaining problems and protections comes from the resilience study guide and the messaging and streaming outline.

The lab represents these stories with supplied requests, fixed example responses, and saved records. You run it from the terminal. Its evidence shows whether work finished on time and whether the right records survived; it does not evaluate the correctness or usefulness of generated answers. The shared experiment rules and permitted problems follow this table.

| Use case | What the user needs | Main service decision |
| --- | --- | --- |
| [1. AI lecture captions](use_cases/use_case_1.md) | View captions during a lecture and review saved records afterward. | Keep live responses timely while saving and counting completed captions. |
| [2. AI writing assistant](use_cases/use_case_2.md) | Receive revisions and find the latest version and conversation history later. | Keep the conversation moving while preserving revisions through delays and retries. |
| [3. AI wildlife labeling](use_cases/use_case_3.md) | Let two departments add animal and habitat labels to shared photographs. | Preserve both departments' additions when storage computers cannot communicate. |
| [4. AI document analysis](use_cases/use_case_4.md) | Summarize a collection of documents and account for every one. | Resume interrupted work without losing, double-counting, or silently skipping results. |
| [5. AI reports with fictional credits](use_cases/use_case_5.md) | Receive a purchased report and use exactly one credit, even after repeated clicks. | Retry uncertain work without creating duplicate purchases or charges. |
| [6. AI study-session planner](use_cases/use_case_6.md) | Receive a confirmed study plan with both a room and a tutor. | Coordinate both reservations and respond honestly when a complete booking fails. |
| [7. Department AI policy assistants](use_cases/use_case_7.md) | Serve both departments and retain policy withdrawals after recovery. | Share service capacity fairly while keeping policy records current. |

Open your case's link for its story, exact requirements, essential checks, and a step-by-step explanation of how the distributed plugins participate. Each case has different requirements; the short table above does not replace them. The lab uses supplied example responses and does not evaluate answer quality.

### Rules for evaluating every case

- Use 60 base requests at three arrivals per simulated second for the required comparisons. A surge adds real submissions to the denominator. Case 5 also includes six repeated submissions of existing request IDs.
- Start selected problems at 5, 10, and 15 seconds in the order being tested. Remove them at 25 seconds. Run case 1 for 50 seconds, case 4 for 80 seconds, and the other cases for 60 seconds. Apply each case's requirements to every required schedule, not just the best order.
- The resource budget is at most four AI workers, two active computations per AI worker, eight application workers, 60 waiting requests, 200 pending outbox records, six partitions, and six consumers per reader group. Allow at most five attempts per operation. You may use less capacity. Report the capacity you select and the cost of increasing it; unlimited capacity is not a solution.
- Time starts at the original submission, including waiting before dispatch, queueing, retries, and message delivery. A 95% target means at least `ceil(0.95 × eligible requests)` qualifying requests. Every offered request belongs in the accounting, including rejected and unfinished work.
- A fresh result means `completed` plus the required data effects. `degraded` is reduced service, not a fresh result. A timeout, rejection, missing message, missing write, and unfinished request cannot be relabeled as successful work.
- The normal-service requirements apply to the no-fault baseline. The failure-service requirements apply to the single, pair, and triple fault schedules. Data-correctness requirements apply in both. By the stopping time, every submission must have an explained terminal outcome; pending requests, undelivered required events, and unexplained records are failures.
- Choose three matrix problems from your case's permitted menu below. Also run the essential single-problem checks listed for your case; an existing single in your matrix counts. Use the same workload and resource budget. Those checks prevent a design from avoiding the problem most important to its users.
- An experiment can fail a requirement and still provide useful evidence. Label that requirement **not met**. An unknown outcome is **not demonstrated**, not a pass. A report earns reasoning/evidence credit for diagnosing a limitation; it must not claim that a noncompliant configuration satisfies the customer. Do not lower targets, remove required activities, shorten the workload, or change the denominator to make it pass.

Each case identifies the application activities it needs. Students still decide whether messaging carries requests, result events, both, or neither; whether to use DIRECT, QUEUE, or STREAM; and which additional activities are useful. Omitting a required view is a missing feature. Choosing the transport is a design decision, not permission to omit that feature. The supplied `metrics` activity is an application view; diagnostic instrumentation is always provided separately.

### Permitted problems for assessed matrices

Choose three different situations from your case's row. These menus define the failures the customer expects the design to withstand. Use the terminology/command table below to find the corresponding flags. Other problems are useful additional investigations, but do not replace assessed runs or redefine the promised failure conditions.

| Case | Choose three of these situations |
| --- | --- |
| 1 — captions | Slow AI worker; demand surge; late messages; slow message reader; unavailable broker. |
| 2 — writing | Worker response not received; slow message reader; unreachable storage node; unavailable broker; duplicate delivery; reader failure with local state loss. |
| 3 — labels | Network partition; slow document preparation; duplicate delivery; unavailable broker; reader failure with local state loss. |
| 4 — documents | Reader failure with local state loss; unavailable broker; invalid message format; duplicate delivery; late messages; slow message reader. |
| 5 — reports/credits | Worker response not received; unavailable broker; duplicate delivery; slow message reader; reader failure with local state loss; broker replica lag. |
| 6 — planner | Slow document preparation; unavailable AI worker; demand surge; worker response not received; duplicate delivery; unavailable broker. |
| 7 — departments | Slow document preparation; unavailable AI worker; demand surge; reader failure with local state loss; unavailable broker; late messages; broker replica lag. |

### Required acceptance table in each individual report

Copy every outcome or explicit condition from your case file into a checklist. For each required schedule and essential probe, report **met**, **not met**, or **not demonstrated**, with the exact command and evidence. Separate response timing, useful completion, data correctness, and recovery. Your final recommendation must identify every unmet requirement; a policy explanation does not turn a failed outcome into a passing one.

## The ten distributed storage and coordination choices along the request flow

The system uses the ten supplied storage and coordination plugins. You select their behavior through command-line options.

| When a request needs a decision | CLI option | Plain-English question |
| --- | --- | --- |
| Find the right place for a record | `--partitioning` | Which node owns this key? Does the key choice spread work or concentrate it? |
| Reach that place | `--request-routing` | Does the caller know the location, ask a directory, or let a node forward the request? |
| Decide who may accept an update | `--leader-replication` | Can one writer, several writers, or any node accept it? `OWNER` delegates to ordinary owner routing. |
| Replace a leader | `--leader-election` | How is a coordinator chosen when communication changes? |
| Maintain copies | `--replication` | Do nodes copy current values, replay changes, or also use a snapshot? |
| Decide when a write is acknowledged | `--write-completion` | How many copies must acknowledge before the caller is told it succeeded? |
| Reconcile competing updates | `--conflicts` | Should independent additions be merged, or should the application resolve a replacement? |
| Resume uncertain work | `--processing-guarantees`, `--resume` | May a step be repeated, and what information is used to resume it? |
| Read after earlier activity | `--session-models` | What does a reader expect to see after earlier reads or its own writes? |
| Coordinate two records | `--atomic-commit` | Must both changes succeed together, or can an earlier change be compensated? |

For example, these are valid overrides; they are **not a solution**:

```bash
python final_project/distributed_ai_lab.py run --use-case 2 \
  --partitioning SLOTS --request-routing CLIENT_AWARE \
  --leader-replication OWNER --replication LOG \
  --write-completion ACK_QUORUM --conflicts APP_RECONCILE \
  --processing-guarantees AT_LEAST_ONCE --resume LOG \
  --session-models READ_OWN_WRITES --leader-election RAFT_STYLE \
  --atomic-commit SINGLE_KEY_ONLY
```

Discuss all ten decisions. It is acceptable to say a topic is not central to your case, provided you identify why. For example, only cases 5 and 6 execute the two-key transaction exercise. Changing `--atomic-commit` in case 1 is not evidence of a transaction tradeoff. Change at least **three relevant storage or coordination choices**, one at a time initially, and use observations to defend your final combination.

## Choose what messaging is for

The messaging/streaming plugin is provided in `week06/messaging_streaming.py`. The request-handling code in `distributed_ai_lab.py` uses it to deliver work and events for the activities you select. Choose those activities with command-line flags.

First choose the transport:

| Option | What happens | Main question |
| --- | --- | --- |
| `--messaging-streaming DIRECT` | Call the selected activity directly; no broker history is kept. | Is the immediate dependency and potential waiting acceptable? |
| `--messaging-streaming QUEUE` | Hold work until a matching worker finishes, then remove it. Workers share the work. | Do you mainly need work distribution and buffering? |
| `--messaging-streaming STREAM` | Retain records. Each reader group has its own place in each partition. | Do independent readers or later replay justify retained history? |

Then choose where it applies:

- `--messaging-use requests`: the transport carries requests to AI workers. Selected result activities run directly.
- `--messaging-use events`: requests go directly to AI workers; the transport carries result and supplied policy events.
- `--messaging-use both`: use the transport for work and events.

Select any supported result activities with repeated `--event-use` options:

| Activity | Supplied behavior |
| --- | --- |
| `archive` | Keep the full event envelope for later inspection. |
| `notifications` | Record a simulated notification. It never sends email or messages to real people. |
| `knowledge` | Maintain a latest-value view and respect versioned withdrawals. |
| `metrics` | Count activity in the selected time windows. |
| `memory` | Maintain the latest conversation value, ignoring older versions. |
| `usage` | Record one fictional credit effect per answer delivery, unless duplication is prevented. |
| `none` | Disable all supplied result activities. Use this option by itself. |

If you omit `--event-use`, the starting activities are metrics, memory, and usage. These are examples, not required purposes. For QUEUE result events, choose at most one activity: a queue distributes work rather than keeping an independent history for each reader. STREAM supports multiple activities. Work delivery and result activity are distinct logical destinations even when both use the selected transport.

For example, use a queue only to distribute document jobs:

```bash
python final_project/distributed_ai_lab.py run --use-case 4 \
  --messaging-streaming QUEUE --messaging-use requests --event-use none \
  --outbox on --inbox on
```

Or use a retained stream for a history and notifications:

```bash
python final_project/distributed_ai_lab.py run --use-case 5 \
  --messaging-streaming STREAM --messaging-use events \
  --event-use archive --event-use notifications --outbox on --inbox on
```

Explain your purpose before choosing the transport. You can describe a further application purpose in your report, but clearly separate a proposed extension from a supplied behavior you actually measured.

### Getting requests to an AI worker

A user cannot receive an answer until their request reaches a worker and the worker finishes. Think about that trip separately from sending the later completion notice to an archive or another reader.

| What can happen on the way to the worker? | What to consider |
| --- | --- |
| **The message service is unavailable.** | With a queue or stream, the service may be unable to hand off a request. An outbox can save the intention to send it later, but waiting until recovery can still exceed the user's deadline. A direct request does not use the broker for this trip. |
| **A message is lost before the worker receives it.** | A sender may believe a request was handed off even though it was not stored. In the lab, this can happen during a broker outage when no acknowledgment is requested. Check whether the worker actually started, not just whether sending appeared to succeed. |
| **Too many requests arrive at once.** | Workers have limited capacity. Requests may wait, be refused, or time out. A queue can absorb a short burst, but it does not make the worker faster, and an excessive backlog can make answers too late to be useful. |
| **A message is delivered more than once.** | The same piece of work may reach a worker repeatedly. The service must consider duplicate work and any repeated effects. A repeated click by a user is a separate submission, even if it refers to the same logical purchase. |
| **The worker's reply does not arrive.** | The worker may have finished even though the service did not receive its response. Trying again can increase the number of worker attempts. This is different from a message that never reached the worker. |
| **The caller stops waiting.** | A queued request may reach the worker after the caller's deadline. A timed-out caller also does not necessarily mean work already started elsewhere has stopped. Check the saved outcomes and capacity use. |

For your case, **compare direct request delivery with a queue or stream carrying requests**. Keep the same use case, workload, protections, result activities, and fault schedule so the comparison is meaningful. You may use runs already required for another part of the project. If your case needs independent result readers, one useful comparison is STREAM with `--messaging-use events` versus the same STREAM settings with `--messaging-use both`; this changes whether requests go through the stream while keeping the result readers on it. If you compare DIRECT with QUEUE using `--messaging-use requests`, the selected result activities run directly in both. Explain the effect on request waiting, completion, and any work still pending; the final design may use direct requests if it meets the requirements.

Also examine an **unusual surge in requests**. The `surge` fault adds two submissions at each scheduled arrival while it is active; it increases demand offered to the service, not necessarily the number of requests that reach a worker. Compare a normal run with a surge run and examine how your chosen capacity and protections affect waiting, refusals, timeouts, and worker attempts. Retries can create additional worker attempts on top of the incoming demand. If your selected matrix already includes `surge`, reuse its baseline and single-surge runs. Otherwise run one additional single-surge experiment with the same base workload and resource budget. For a case whose assessed problem menu does not include surge, treat this extra run as an exploration; it does not change that menu or its failure-service requirements.

To start that surge at five simulated seconds and remove it at 25 seconds, add `--fault surge@5s --recover-at 25s` to a `run` command. Use the observation period required for your case and a new output folder. Keep the other settings the same as the normal run you compare it with.

For example, these two writing-assistant runs change only how requests reach the worker. Both use the same temporary broker outage and the same direct memory and archive activities. They illustrate a comparison, not a guaranteed passing configuration:

```bash
python final_project/distributed_ai_lab.py run --use-case 2 --duration 60s \
  --messaging-streaming DIRECT --messaging-use requests \
  --event-use memory --event-use archive \
  --fault broker-outage@5s --recover-at 25s \
  --mitigation deadline --deadline 6s \
  --output final_project/submission_evidence/use_case_2/worker-direct

python final_project/distributed_ai_lab.py run --use-case 2 --duration 60s \
  --messaging-streaming QUEUE --messaging-use requests \
  --event-use memory --event-use archive \
  --fault broker-outage@5s --recover-at 25s \
  --mitigation deadline --deadline 6s \
  --output final_project/submission_evidence/use_case_2/worker-queue
```

The outage affects the queue handoff in the second run; it does not affect the direct request path in the first. You can compare the queue run with another queue run using `--outbox on` and a new output folder to investigate saved handoff intentions. In this lab, the ordered request-retry protection starts **after** a queued or streamed request is delivered to the work handler; selecting retry alone does not retry a failed broker handoff. A queue acknowledges a work message after the handler finishes, even if the handler returns a failure. Do not assume it will automatically redeliver failed worker calls.

The lab simulates these activities and delays on one machine. Its outbox is local to the lab; it does not establish the behavior of a real broker after a machine crash. A broker accepting a message, a worker starting it, and a user receiving a completed answer are separate outcomes.

## Introduce three problems

Select three distinct problems from your case's permitted menu. Also cover its essential single-problem checks; matching matrix runs count. Explain how each problem affects your chosen path using the reading's terminology. If an option does not affect that path, demonstrate that and use a relevant comparison; it does not waive any required outcome.

Use [Study-guide terminology and the simulator](TERMINOLOGY.md) for the exact reading sections, explanations, and protection names. The first column names the concept from the readings; the last column gives the lab's command identifier. These identifiers are not names taken from the study guide.

| Study-guide connection | What happens in plain English | Problem flag |
| --- | --- | --- |
| **Timeouts** | AI worker computation takes eight times as long. | `ai-worker-slow` |
| **Timeouts / Progressive Collapse** | Document preparation takes three additional seconds and holds capacity longer. | `slow-documents` |
| **When retries are appropriate / Circuit breakers** | The last configured AI worker refuses new attempts until recovery. Computations already in progress are not stopped by this fault. Other workers remain available; no AI software or stored data is deleted. | `ai-worker-unavailable` |
| **Five ways to handle too much work / Thundering Herds** | Each scheduled arrival produces two extra submissions. This simulates increased demand, not every herd mechanism. | `surge` |
| **Retries and Idempotency — Is Retrying Safe?** | The first worker response is not received after computation, before the application result is committed. | `lost-reply` |
| **Temporal decoupling / Transactional outbox** | The broker cannot accept or deliver messages. | `broker-outage` |
| **Temporal decoupling / Delivery vs processing** | A reader takes two seconds instead of 0.02 seconds to handle a message. | `consumer-slow` |
| **Delivery vs processing / Message replay** | Readers stop and their local views are lost; saved positions and the journal remain. | `consumer-loss` |
| **Delivery guarantees / Idempotent operations** | An event appears twice with the same identity. | `duplicate-events` |
| **Time Windows; Out-of-Sequence Events** | Every third message arrives eight seconds late, with its original occurrence time. | `late-events` |
| **Dead letter queue** | A completion message has an unsupported format. | `poison-event` |
| **When retries are appropriate**, with storage replication and request routing | Storage node n2 is temporarily unreachable. Stored data is not deleted. | `storage-loss` |
| Storage replication and conflict resolution | A network partition separates n2 from n0/n1. | `network-split` |
| **Message-broker Replication / Produce Requests; Fetch Requests** | Only the broker leader is in sync, affecting acknowledgment conditions. | `replica-lag` |

Start a problem at a chosen simulated time:

For example, `--fault ai-worker-unavailable@5s --recover-at 25s` makes one AI worker unavailable for new attempts from 5 to 25 simulated seconds. This exercises **When retries are appropriate** and **Circuit breakers**. To simulate slow service instead, use `--fault ai-worker-slow@5s`, which exercises **Timeouts**.

To combine three problems in the writing-assistant case:

```bash
python final_project/distributed_ai_lab.py run --use-case 2 \
  --fault lost-reply@5s --fault consumer-slow@10s --fault storage-loss@15s \
  --recover-at 25s --duration 60s
```

Problems **overlap**: the first remains active when the next begins. All selected problems are removed at `--recover-at`. Recovering components may still need time to catch up. Changing the order changes the history of the system. `--fault` does not activate a mitigation automatically.

## Apply protections in an order you can explain

Repeat `--mitigation` in the order you want the request to enter the protections. The **first is outermost**: it surrounds everything that follows. Results return through the protections in reverse order.

For example:

```text
deadline → queue → retry → circuit-breaker → attempt-timeout → worker
```

Here the total deadline includes waiting in the queue, retries, and attempts. The queue slot remains held while retry waits. The circuit breaker sees each attempted call. A retry outside the queue would release its queue slot between attempts. If the attempt timeout surrounds retry instead, it limits the whole inner retry sequence.

| Protection | Behavior and associated settings |
| --- | --- |
| **Timeout propagation across service calls** (`deadline`) | Use the request's original arrival time plus `--deadline`, such as `5s`. The caller also stops waiting for broker-dispatched work when this budget expires; expired queued jobs are discarded when later read. |
| **Pattern: Timeout** (`attempt-timeout`) | Allow `--attempt-timeout`, such as `500ms`, for the inner operation each time this wrapper is entered. |
| **Retry limits / Exponential backoff / Jitter** (`retry`) | Try inner work up to `--max-attempts` total attempts. Choose `--backoff fixed\|exponential`, `--jitter on\|off`, and `--retry-policy transient\|all`. Retries rotate runners. |
| **Load shedding / Leaky bucket and token bucket** (`rate-limit`) | Limit each tenant with `--rate-limit` and `--rate-policy token-bucket\|leaky-bucket`. Excess work is rejected. |
| **Five ways to handle too much work — queuing** (`queue`) | Bound active operations with `--workers`, and waiting operations with `--queue-limit`. A full queue sheds new work. This is distinct from a broker work queue. |
| **Back pressure** (`backpressure`) | Observe inner overload/circuit refusals and make later requests from that tenant wait before submitting again. It must surround the protection whose feedback it should see. |
| **Circuit breakers** (`circuit-breaker`) | Stop calling a repeatedly failing runner. Set `--breaker-threshold` and `--breaker-cooldown`; later allow one trial call. Capacity rejections alone do not open it. |
| **Bulkheads** (`bulkhead`) | Give quick and document tasks separate admission allowances, each half of `--workers` with a minimum of one. No waiting queue is added. |
| **Graceful degradation** (`degrade`) | Return a clearly marked reduced response when inner work fails: stored guidance is available, but no fresh grounded answer was produced. |
| **Idempotent operations** (`idempotency`) | Join repeated in-flight request IDs and reuse their recorded outcome within this run. This is separate from deduplicating event delivery. |

Other options protect specific boundaries and are **not rearrangeable middleware**:

- `--cancel-remote on` lets cancellation release simulated AI worker capacity. With it off, a timed-out caller can leave remote work running.
- `--outbox on` saves publication intent before sending. For result events it shares a local transaction with saving the result. For work messages it saves the work envelope before handing it to the broker.
- `--pending-limit` bounds admission when the outbox is enabled; an extended outage cannot imply unlimited accepted pending work.
- `--inbox on` or `--idempotent-consumers on` deduplicates event effects. Supplied local views update the effect, receipt, and cursor in one transaction. External worker execution is a separate boundary and also needs application idempotency.
- `--dead-letter on` quarantines an invalid completion event after `--max-attempts` deliveries so later records can proceed. Quarantine is not successful processing.
- `--runners` and `--runner-capacity` change supplied capacity. They represent provisioned resources, not an automatic cloud scaling service.

Moving options such as `--outbox` earlier in the command does not move a transaction boundary. Moving repeated `--mitigation` options **does** change the request chain.

## Required experiments: the matrix of singles, pairs, and triples

A **matrix** is a batch of experiments. In this lab, the `matrix` command runs **16 experiments for one use case with one configuration**. You choose three problems and the system tries each problem alone, every pair in both orders, and all three in every order. It also runs a healthy baseline for comparison. One command saves you from typing 16 separate `run` commands.

For example, `--problems lost-reply consumer-slow storage-loss` selects these problems:

- **A: a worker's first reply is not received** (`lost-reply`, related to retries and idempotency).
- **B: a message reader processes messages slowly** (`consumer-slow`, related to temporal decoupling and delivery versus processing).
- **C: a storage node is unreachable** (`storage-loss`, related to replication and deciding when to retry; the node's data is not deleted).

A, B, and C are just shorthand for your three selected problems. The batch contains:

- One run with no problems.
- Three single-problem runs: A, B, C.
- Six ordered pairs: A→B, B→A, A→C, C→A, B→C, C→B.
- Six ordered triples: A→B→C, A→C→B, B→A→C, B→C→A, C→A→B, C→B→A.

That is **1 + 3 + 6 + 6 = 16 schedules per configuration**.

The arrow means **“starts first, then,” not “finishes, then.”** With the default `--fault-spacing 5s` and `--recover-at 25s`, A→B means:

1. At 5 simulated seconds, worker replies start being lost.
2. At 10 seconds, the message reader also becomes slow. Both problems are now active.
3. At 25 seconds, both injected conditions are removed. Work that accumulated may still need to finish; recovery does not undo earlier losses or duplicate effects.

B→A reverses which problem starts first. A→B→C adds the unreachable storage node at 15 seconds, so all three problems overlap from 15 to 25 seconds. The matrix runs every listed schedule automatically.

**Within a matrix, your use case, configuration, mitigation order, and base workload stay the same; only the fault schedule changes.** Surges intentionally add requests. The command does not choose settings or mitigations for you. Running one matrix without request protections and another with your chosen protections produces **32 experiments: 16 for each configuration**. Compare matching schedules to see what your choices changed.

For assessed runs, starts are at 5, 10, and 15 seconds as needed and recovery is at 25 seconds. Set `--duration` to the observation period required by your case; the CLI default of 40 seconds is only a quick-start setting. These are simulated times, so a 60-second experiment does not require waiting a real minute.

First measure a configuration without request protections:

```bash
python final_project/distributed_ai_lab.py matrix --use-case 2 \
  --messaging-streaming STREAM --messaging-use events \
  --event-use memory --event-use archive \
  --problems lost-reply consumer-slow storage-loss --duration 60s \
  --output final_project/submission_evidence/use_case_2/writing-unprotected
```

Then repeat the same schedules with a candidate protection chain:

```bash
python final_project/distributed_ai_lab.py matrix --use-case 2 \
  --messaging-streaming STREAM --messaging-use events \
  --event-use memory --event-use archive \
  --problems lost-reply consumer-slow storage-loss --duration 60s \
  --mitigation deadline --mitigation queue --mitigation retry \
  --mitigation circuit-breaker --mitigation attempt-timeout \
  --deadline 5s --attempt-timeout 500ms --max-attempts 3 \
  --backoff exponential --jitter on --queue-limit 12 \
  --output final_project/submission_evidence/use_case_2/writing-protected
```

These commands illustrate the method, not the best design. “Unprotected” means no selected request middleware; the case's storage settings and finite capacity still apply. If your experiment concerns broker protection, compare the relevant inbox/outbox settings explicitly as well.

Then change **at least one mitigation order**, keeping all other settings the same. Run the changed order on at least one ordered pair and two different ordered triples. Explain what the first protection sees, what resources remain held while retry waits, and which budget can expire first. You may use another complete matrix if that makes comparison easier.

Use the fixed workload, fault times, recovery time, observation period, and resource limits in the case requirements for assessed runs. The 60 base requests at three per second continue arriving until about 20 seconds. You may run additional exploratory workloads, but they do not replace these comparisons or change the acceptance criteria.

## Messaging and streaming investigation

Every student must make a messaging decision supported by a comparison. A final DIRECT design is acceptable only if it meets every requirement of your case. First compare it with a meaningful QUEUE or STREAM configuration. Identify what the messages represent and who consumes them.

If you select a retained stream, choose at least two of these investigations. If your case can meet its required outcomes without a retained stream, perform a smaller stream comparison and explain the decision. A case that requires a replayable source cannot omit that capability merely because DIRECT is cheaper.

| Investigation | Flags and evidence |
| --- | --- |
| Work distribution versus independent readers | Compare QUEUE and STREAM; select activities with `--event-use`. A queue removes finished work; a stream retains it for other readers. |
| Keys, partitions, and parallelism | Change `--event-key conversation\|request`, `--partitions`, and `--consumers`. A worker can own multiple partitions; extra workers beyond the partition count remain idle. Ordering is within a partition, not global. |
| Time and windows | Compare `--time-basis event\|append\|processing` under `late-events`. Use equal `--window-size` and `--window-advance` for tumbling windows; a smaller advance creates hopping windows. |
| Late data | Compare `--late-policy drop\|revise` and `--allowed-lateness`. Check window revisions and dropped updates. The teaching watermark is the greatest timestamp seen by a reader, not a production distributed watermark algorithm. |
| State and recovery | Compare `--state-location local\|external` and `--state-recovery none\|changelog` under `consumer-loss`. A saved cursor is not the running total or current view. |
| Retention and replay | Change `--retention` and enable `--replay on`. The new reader rebuilds a memory view from retained non-work events; it does not ask AI workers to generate new reports or replay charges. |
| Compaction and deletion | With STREAM result events, compare `--compaction on\|off`. It retains the latest appended record per key, including withdrawals. Examine what a rebuild can and cannot recover. Compaction is disallowed for delivery of requests to AI workers. |
| Producer acknowledgments | Compare `--producer-acks 0\|1\|all` and `--min-in-sync` under broker outage/replica lag. Broker “all” means the eligible in-sync set; it is not the storage-write quorum setting. |

A suggested knowledge/history exploration is:

```bash
python final_project/distributed_ai_lab.py run --use-case 7 --duration 60s \
  --messaging-streaming STREAM --messaging-use events \
  --event-use knowledge --event-use archive --event-key conversation \
  --outbox on --inbox on --compaction on --retention 120s --replay on
```

Explain why compaction can fit a latest-value view yet undermine a complete audit history. Similarly, overlapping windows may count the same event several times; adding all window totals is not a valid count of unique completed requests.

Relate your observations to the messaging and streaming outline. Explain where a real system would need broker metadata, partition leaders, in-sync replicas, storage segments/indexes, change-data capture, stream/table enrichment, repartitioning, or joins. This lab provides a smaller simulation of these ideas, not a complete Kafka or stream-processing engine. For example, policy events resemble a change feed, but there is no database CDC connector; reference enrichment uses a supplied table, not a full join operator.

## Connect your results to the resilience study guide

Use the study guide to explain causes, not just name patterns:

| Study guide topic | What to examine |
| --- | --- |
| Timeouts and propagation | Whole-request versus per-attempt budgets; time spent waiting; late remote completion. Explain why a real connection timeout would be separate. |
| Retries and idempotency | Error classification, bounded attempts, exponential backoff, jitter, duplicate work and effects. Explain why malformed input should not be retried like a temporary outage. |
| Too much work | Compare rejecting, queuing, backpressure, provisioned capacity, and reduced service. Account for requests that never complete. |
| Thundering herds | Compare a surge with retry-generated demand; combine runner loss and surge. Explain how sending work to remaining capacity can make overload spread. |
| Progressive collapse | Explain how one slow component occupies slots and delays other work; compare limits, bulkheads, and degradation. |
| Message brokers and recovery | Separate producer acceptance, delivery, processing, outbox recovery, inbox deduplication, replay, and dead-letter handling. |

Discuss a cell-based architecture or critical standby as an advanced alternative where useful. Those are design arguments here: the lab does not deploy independent cells, a standby site, a cache herd, separate network connection setup, or automatic provisioning. Distinguish measured results from predictions about those extensions.

## Save and submit evidence for your use case

Each use case has its own evidence folder in the group repository. Put your experiments for your selected case in its folder:

```text
final_project/
  use_case_2.md                              # Your individual report
  submission_evidence/
    use_case_2/                              # Evidence for the writing assistant
      writing-baseline/                      # One run and all its files
      writing-unprotected/                   # Matrix and its 16 run folders
      writing-protected/                     # Matrix and its 16 run folders
      your-other-comparisons/                # Your other runs and probes
```

This example is for use case 2. Replace `use_case_2` with your own selected case number. Because group members select different cases, each member uses a different case folder. Use a new, descriptive output folder for every run or matrix. The simulator creates the folder and refuses to overwrite one that already exists.

**Save the complete output of every run you use in your report**, including both required matrices, essential checks, changed-order tests, request-delivery comparisons, the surge investigation, and other experiments supporting your conclusions. Use `--output final_project/submission_evidence/use_case_2/UNIQUE_NAME` with your own case number and a different name each time. In an example command that has no `--output`, add that option before running it. If you already ran an experiment elsewhere, copy its entire output folder into your use case evidence folder without changing its contents.

Each run contains a `config.json` file with the command that was run, its settings, and the commit of the checkout that ran it, plus `summary.md`, `summary.json`, and the other generated results and data files. The recorded commit does not capture uncommitted code changes; run from a clean supplied checkout and record any changes separately. Keep the complete run folders, including the `.sqlite3` files, as well as each matrix's `matrix.json` and all 16 child folders. These files can be large; do not include virtual environments, unrelated files, or temporary database files.

In your report, give the command you ran, the result you observed, and a **relative link** to the relevant evidence folder or file for every important claim. For example, a report saved in `final_project/use_case_2.md` can link to `[the baseline](submission_evidence/use_case_2/writing-baseline/summary.json)` for case 2. For a matrix, each child `config.json` records the matrix command and that child's particular fault schedule. A successful command alone does not establish that a requirement was met; link to the results that support your conclusion, and mark an outcome **not demonstrated** when the saved evidence does not establish it. The files support review and reproduction, but cannot by themselves prove who ran a command.

The example commands above save your report and evidence in the supplied course checkout. Before committing, copy them into the **separate group repository**. For example, while in the supplied course repository, replace `/absolute/path/to/group-repository` with the actual path to your group's checkout and replace `2` with your case number:

```bash
mkdir -p /absolute/path/to/group-repository/final_project/submission_evidence
cp final_project/use_case_2.md /absolute/path/to/group-repository/final_project/
cp -R final_project/submission_evidence/use_case_2 \
  /absolute/path/to/group-repository/final_project/submission_evidence/
```

You may use your file manager instead. Coordinate with your group before copying so you do not overwrite anyone's work. If you already ran the supplied lab from a complete copy in your group checkout, the files are already there; do not copy over your group's earlier project files.

Then work from the **group repository** and follow your group's Git workflow. For example, replace the case number with yours:

```bash
cd /absolute/path/to/group-repository
git add final_project/use_case_2.md
git add -f final_project/submission_evidence/use_case_2/
git status
git commit -m "Submit my use case 2 report and evidence"
git push origin main
```

The `-f` on the evidence folder includes generated data files even if the group repository ignores them. Check `git status` before committing to confirm the report and complete case folder are present, without a virtual environment or unrelated files. Confirm that your work is on your group's **main branch** and that your evidence links open there. The push command assumes you are on the group's `main` branch and `origin` names its remote; follow your group's workflow if it differs. Do not push your submission to the supplied course repository.

### What to look at in the saved results

Start with `config.json`, `summary.md`, and `summary.json`: they show your settings, command, and recorded outcomes. `requests.jsonl` records finished submissions; `observations.jsonl` also includes submissions still pending. Other saved files preserve detailed events and application state for checking the case's data and recovery requirements. Compare matched schedules from your two matrices. Explain completed, failed, reduced, and unfinished work; a fast failure is not a successful answer.

The lab also provides optional diagnostic tools, but **observability is not taught or graded in this project**. You do not need to learn tracing, monitoring terminology, or special diagnostic commands. The case requirements still apply: use the supplied result files as evidence for response timing, correct records, and recovery. The `metrics` activity required by some cases is part of the simulated application, not an observability assignment.

## Write your individual report

Use the [individual report template](REPORT_TEMPLATE.md) as a guide. Generate a copy for your chosen case:

```bash
python final_project/distributed_ai_lab.py report-template \
  --use-case 2 --output final_project/use_case_2.md
```

The command fills in the case name and description path and refuses to overwrite an existing report. You may instead copy the template and replace its placeholders yourself. Edit your individual copy, then copy it to your group repository as described above; the case descriptions in `use_cases/` are supplied reading, not your submission. Include:

1. Your name, group, case, and the commit of the checkout used to run the experiments.
2. The fixed case requirements, including an acceptance checklist with a verdict and evidence for every required outcome.
3. A decision table covering the ten storage and coordination topics, with alternatives and costs. Include experiments changing at least three relevant choices.
4. Your messaging purpose, transport decision, selected activities, and comparison with an alternative, including how requests reach the AI worker and what happens during a surge.
5. Why your three problems are relevant; predictions and observations for all 16 schedules in both initial and protected configurations.
6. The exact ordered mitigation chain, a changed-order comparison, and an explanation of why order affects behavior.
7. Your streaming/recovery investigation and connections to the messaging and streaming outline and the resilience study guide.
8. A final recommended command/configuration, unresolved weaknesses, and a situation in which you would choose differently.
9. Your individual contribution and sources. Link each conclusion to the saved evidence for your use case.

A table can summarize the 32 main runs. Spend the most explanation on surprising results, important tradeoffs, and causal evidence. An unsuccessful configuration can be excellent evidence if you explain what failed and why.

## Suggested schedule and assessment

| Time | Work |
| --- | --- |
| First 3 days | Allocate unique cases, install, run a baseline, copy the fixed acceptance criteria and state predictions. |
| Rest of week 1 | Compare relevant storage and coordination choices and decide where messaging might help. |
| Week 2 | Run the two fault matrices, investigate mitigation ordering, and examine recovery/streaming. |
| Final half week | Check reproducibility, compare conclusions within the group, finish individual reports on main. |

The assessment considers both the fixed requirements and the evidence used to explain the design. A well-supported diagnosis can earn investigation credit while its unmet service requirement remains recorded as a failure.

| Assessment | Weight |
| --- | --- |
| Understanding the use case and sound storage and coordination tradeoffs | 25% |
| Complete fault schedules and reproducible experiment evidence | 25% |
| Resilience reasoning and mitigation ordering | 25% |
| Messaging/streaming purpose and recovery reasoning | 15% |
| Clear individual explanation and honest limitations | 10% |

## What the simulator does and does not establish

The lab is a deterministic, single-machine teaching simulation. It uses the supplied storage-node implementation and instructor reference policies in an isolated interpreter, using in-process links to simulate communication. SQLite supplies real local transactions for the lab's result/event/view store. Simulated times, capacities, and faults are not production benchmarks or process-crash tests.

The storage and coordination policies are teaching implementations. Their in-memory logs, session metadata, duplicate tracking, election behavior, and prepared transactions do not establish production durability or consensus. Some modes interact imperfectly; failed writes, mismatches, and partial effects are evidence to report. `ACK_ONE` may still attempt copying to peers, and choosing log/snapshot modes does not make this adapter a disk-recovery benchmark. CRDT modes merge comma-separated token sets, not arbitrary JSON documents. The `APP_RECONCILE` reference uses timestamp-based replacement. Do not infer a guarantee from a mode's name.

The broker's replicas/in-sync acknowledgments are simulated; it is not running three broker processes. Reader loss erases selected local state while preserving the lab's journal/offset store. Application idempotency is in memory for the duration of a run. Outbox and inbox boundaries protect the simulated local operations; they do not make arbitrary external actions exactly once.

The fixed responses do not assess generated-answer quality, authorization, prompt safety, real token streaming, or private data handling. “Streaming” here means a retained sequence of application records. The LLM-serving reading explains the surrounding service work; AI model training and inference internals are outside this project.
