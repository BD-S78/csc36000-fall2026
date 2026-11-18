# Design solution: processing guarantees

Group: Reference B. This is the completed processing-guarantees portion of the [model group design](GROUP_B_DESIGN.md).

## Roster

| Student name | CUNY alias | Plugin filename | Feature branch |
| --- | --- | --- | --- |
| Reference author 06 | example06 | processing_guarantees.py | example06/processing_guarantees |

## Platform reminder

Values are opaque bytes. The run executes on `n1`, which owns both example keys under KEY_RANGE. A paused process retains its in-memory run record. [SETUP.md](SETUP.md) defines the processes and client helpers.

## Per owned plugin

**Plugin file:** `processing_guarantees.py`.

**Modes we will implement:** `AT_MOST_ONCE`, `AT_LEAST_ONCE`, `EXACTLY_ONCE`, with resume by `LOG` and `SNAPSHOT`.

**One history we will demo:** Run `demo` has step 0, `Write(k1,v1)`, and step 1, `Write(k2,v2)`. With `n2` paused and ACK_ALL selected, the first step cannot be confirmed. AT_MOST_ONCE skips the uncertain step. AT_LEAST_ONCE stops uncertain and retries after unpause. EXACTLY_ONCE reuses the step's identity so retry completes the same logical effect.

**Commands:** See [Demo](#demo).

**A mode combination that should fail, and the error Write or Read returns:** `AT_LEAST_ONCE + ACK_ALL` while `n2` is paused makes the inner Write unsuccessful (`ack timeout` or deadline). The run retains `state=uncertain`; it does not claim both steps completed.

## Tradeoffs

| Mode | Fault or change | What Write/run does | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| AT_MOST_ONCE | Step 0 is uncertain | Record it as attempted and skipped; do not execute it again on resume | n1 may already have v1, or k1 may be missing if no effect occurred; k1 need not be in the confirmed applied list | Avoids repeated attempts, but may lose work |
| AT_LEAST_ONCE | Step 0 is uncertain | Stop, then retry step 0 after recovery before continuing to step 1 | After successful resume, n1 returns v1 for k1 and v2 for k2 | Makes progress after recovery, but retries can repeat effects |
| EXACTLY_ONCE | An installed effect lacks a successful reply | Reuse demo:0 and finish its outstanding work instead of installing a second logical effect | n1 returns v1 and v2, with one logical effect for each step | Requires step identity and effect bookkeeping as well as retries |
| resume LOG | The attempt log is newer than the checkpoint | Rebuild outcomes; retry the uncertain step or continue after a confirmed step | Confirmed values remain; unfinished work is completed according to the selected processing policy | Retains and scans detailed records |
| resume SNAPSHOT | Work happened after the saved checkpoint | Restore its saved next-step position and replay/reconcile later work according to the processing policy | Previously completed work is not invented or applied twice under EXACTLY_ONCE | Saves recovery state less often, but can revisit more steps |

## Protocol notes

We store `run_id`, the exact ordered step list, selected modes, `next_step`, confirmed step ids, attempted/skipped ids, an uncertain-step marker, an attempt log, and a snapshot in `node.runs`. `RunGet` reads this record. A missing record returns `unknown run`, not a fabricated completed run.

We use zero-based operation identities: `demo:0` is always the write of `k1=v1`, and `demo:1` is always the write of `k2=v2`. EXACTLY_ONCE passes that identity as the Write idempotency key. A new identity for every retry would defeat duplicate suppression.

For this model's local-owner run, we distinguish **effect installed** from **required acknowledgements received**. The installed version and its step identity are recorded together under the operation's lock. An uncertain retry with an installed identity resends/repairs that version to the remaining replicas; it does not append a second local effect. If the effect was never installed, the same identity is used when applying it. Confirmation is recorded only after the requested acknowledgement condition is satisfied. This is the design requirement behind EXACTLY_ONCE; the starter's successful-response idempotency cache alone is insufficient for an effect whose reply was lost.

Our initial snapshot has `next_step=0`. We save a new checkpoint after every two confirmed steps. For example, suppose step 0 is confirmed in the log, step 1 is uncertain, and the snapshot still points to 0. LOG recovery starts at step 1. SNAPSHOT recovery starts at 0 and consults recorded identities: EXACTLY_ONCE reuses the existing step-0 effect, then finishes step 1. AT_MOST_ONCE retains its attempted/skipped set so an old checkpoint never causes another attempt; AT_LEAST_ONCE may repeat work. Reaching position 2 is justified only by recorded outcomes, never by the existence of a checkpoint file or a timeout.

The model preserves these records across pause/unpause in the same process. It does not claim the bookkeeping survives killing and restarting an in-memory node.

## Demo

1. Start fresh using [SETUP.md](SETUP.md), then create an uncertain run:

   ```bash
   PROCESS_MODE=AT_LEAST_ONCE
   RESUME_MODE=LOG
   c 2 fault --pause on
   c 1 run-start demo k1=v1 k2=v2 --partitioning KEY_RANGE --write-completion ACK_ALL --processing-guarantees "$PROCESS_MODE" --resume "$RESUME_MODE"
   c 1 run-get demo
   ```

   Expected: step 0 cannot get all acknowledgements. The run stops `uncertain`, with the next unfinished step still 0. If the client deadline arrives first, `run-get` obtains the server's record; a client timeout does not cancel or erase it.

2. Recover and continue the same run:

   ```bash
   c 2 fault --pause off
   c 1 run-resume demo --partitioning KEY_RANGE --write-completion ACK_ALL --processing-guarantees "$PROCESS_MODE" --resume "$RESUME_MODE"
   c 1 run-get demo
   c 1 read k1 --partitioning KEY_RANGE
   c 1 read k2 --partitioning KEY_RANGE
   ```

   Expected for AT_LEAST_ONCE: `state=completed`, `next_step=2`, and reads `v1` and `v2`. The confirmed applied list includes both keys; the reference client represents these byte keys as hex entries `6b31` and `6b32` in that list.

3. Restart and repeat with `PROCESS_MODE=AT_MOST_ONCE`. While a required member is paused, steps may be skipped and the run may reach its end without confirming either. A stored `v1` does not contradict a skipped confirmation: the initial attempt may already have installed it. Resume does not execute a previously attempted step again.

4. Restart and repeat with `PROCESS_MODE=EXACTLY_ONCE`. After recovery the reads are `v1` and `v2`; every retry uses `demo:0` or `demo:1`. The operation records must show one logical installation per identity. Reading identical bytes twice is not, by itself, evidence that the effect ran only once.

5. Repeat each history on fresh processes with `RESUME_MODE=SNAPSHOT`. The first-step timeout in this history leaves both recovery positions at 0. The protocol example above explains the additional case where the log has confirmed step 0 but the checkpoint is older. Pausing and resuming the coordinator preserves its run record; restarting it does not.

## What we are not building this week

We are not implementing disk recovery, external payment/email side effects, or distributed exactly-once execution across independently restarted owners. This solution's effect/identity bookkeeping covers the local-owner, in-memory pause and retry history; a broader failure model needs corresponding durable coordination.

## Git

The work is on `example06/processing_guarantees`. The model group's lead merges the reviewed pull request. The combined group design is root `DESIGN.md`.
