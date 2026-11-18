# Design solution: atomic commit

Group: Reference B. This is the completed atomic-commit portion of the [model group design](GROUP_B_DESIGN.md).

## Roster

| Student name | CUNY alias | Plugin filename | Feature branch |
| --- | --- | --- | --- |
| Reference author 10 | example10 | atomic_commit.py | example10/atomic_commit |

## Platform reminder

Values are opaque bytes. We pin `a` to `n0` and `b` to `n2`, initially containing `A0` and `B0`. The coordinator is `n0`, but a participant is chosen by key ownership, not by the coordinator's identity. See [SETUP.md](SETUP.md) for the processes and client helpers.

## Per owned plugin

**Plugin file:** `atomic_commit.py`.

**Modes we will implement:** `TWO_PC`, `SAGA`, and `SINGLE_KEY_ONLY`.

**One history we will demo:** With `n2` paused, a transaction to set `a=A` and `b=B` cannot finish its prepare phase. TWO_PC leaves both old values visible. Once `n2` recovers, a new transaction can commit both. Under SAGA, `a` may become `A` before the write to `b` fails, after which compensation restores `a=A0`.

**Commands:** See [Demo](#demo).

**A mode combination that should fail, and the error Write or Read returns:** A `TWO_PC + DIRECTORY` transaction whose `b` owner is paused fails or blocks in Prepare (`prepare blocked` or a deadline), with no commit decision. `SINGLE_KEY_ONLY` returns `two-key refused` for a two-key transaction, while an ordinary one-key Write still succeeds.

## Tradeoffs

| Mode | Fault or change | What transaction/Write does | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| TWO_PC | n2 is paused or killed during prepare | Stage at both owners and refuse to commit without both successful prepares | After failed prepare/recovery, n0 returns A0 and n2 returns B0; after a successful completed transaction, they return A and B | More coordination and blocking when the decision cannot be completed |
| SAGA | Write of b fails after a succeeds | Execute a, then b; compensate a if b fails | n0 can briefly return A, but after successful compensation returns A0 | Intermediate effects are visible and compensation itself can fail |
| SINGLE_KEY_ONLY | A request contains two distinct keys | Refuse the two-key transaction; allow ordinary writes | The refusal leaves A0/B0 unchanged; a later single-key write can make a=A | No two-key update guarantee |

## Protocol notes

For TWO_PC, coordinator `n0` looks up both owners and allocates distinct participant ids `tx1:a` and `tx1:b`. Distinct ids are also necessary if both keys happen to share one owner, since the starter's prepared table is indexed by transaction id.

1. Send `Prepare(tx1:a, a, A)` to `n0` and `Prepare(tx1:b, b, B)` to `n2`. Each owner saves its old bytes/existence and staged new bytes without making the new value visible. Duplicate Prepare messages for the same operation are safe.
2. If either owner refuses or does not answer, no commit is decided. We send Abort to reachable prepared owners and retain cleanup work for an unavailable participant. An aborted-id record rejects a late Prepare, so delayed messages cannot revive the abandoned transaction. A participant killed during prepare therefore cannot cause the other key to commit alone.
3. Only two successful prepares permit a commit decision. We record that decision and send Commit to both owners. Repeated Commit calls return the recorded result. We return success only after both have acknowledged. If a Commit reply is lost, we keep completing that decision; sending Abort is not a valid way to undo an already committed participant.

The required demo injects failure **during prepare** and checks reads after the attempted transaction. It leaves both values old. General concurrent-read isolation during commit publication is a separate requirement: two sequential Commit RPCs alone cannot prevent an observer from seeing one new value briefly. This teaching design does not claim full database isolation or recovery from a lost in-memory coordinator decision.

For SAGA, the coordinator first reads `a` from its owner and records `A0`. It writes `a=A`, then writes `b=B`, using the selected normal routing/acknowledgement policies. If the second write is unsuccessful, it sends a compensating write of `a=A0` to the owner. It retries compensation after temporary failures and reports unresolved compensation until the restoration is confirmed. A timeout of the `b` write may still leave a delayed effect on `b`; SAGA does not promise the all-or-neither result of the failed-prepare example.

The undo record includes whether `a` existed. For an absent key, restoring absence requires an owner-side undo action rather than writing empty bytes; those are different states. Our demonstrated saga starts with an existing value, so its compensation is exactly the ordinary write of `A0`. The plugin's participant undo bookkeeping can retain old existence/bytes for an owner-side compensation action without adding a new protobuf field.

For SINGLE_KEY_ONLY, we compare the two requested keys before any effect. Different keys return `state=refused error='two-key refused'`. A normal Write does not enter the two-key coordinator path.

## Demo

1. Start fresh using [SETUP.md](SETUP.md). Install the same directory map everywhere and seed both keys:

   ```bash
   for demo_node in 0 1 2; do
       c "$demo_node" pin a n0 --partitioning DIRECTORY
       c "$demo_node" pin b n2 --partitioning DIRECTORY
   done
   c 0 write a A0 --partitioning DIRECTORY --request-routing FORWARD --write-completion ACK_ALL
   c 2 write b B0 --partitioning DIRECTORY --request-routing FORWARD --write-completion ACK_ALL
   ```

   Expected: both writes succeed, and the owners have `A0` and `B0`.

2. Block the owner of `b` during prepare:

   ```bash
   c 2 fault --pause on
   c 0 txn tx1 a A b B --partitioning DIRECTORY --atomic-commit TWO_PC
   c 2 fault --pause off
   c 0 read a --partitioning DIRECTORY --request-routing CLIENT_AWARE
   c 2 read b --partitioning DIRECTORY --request-routing CLIENT_AWARE
   ```

   Expected: `tx1` is unsuccessful or blocked; after recovery the reads are `A0` and `B0`. Repeating the reads after delayed RPCs complete must still show neither new value committed. A prepare that arrives late does not override the recorded abort.

3. With both participants available, use a new transaction id:

   ```bash
   c 0 txn tx2 a A b B --partitioning DIRECTORY --atomic-commit TWO_PC
   c 0 read a --partitioning DIRECTORY --request-routing CLIENT_AWARE
   c 2 read b --partitioning DIRECTORY --request-routing CLIENT_AWARE
   ```

   Expected: `state=committed` and owner reads `A` and `B`.

4. Restart and repeat the seeding in step 1, then exercise compensation:

   ```bash
   c 2 fault --pause on
   c 0 txn saga1 a A b B --partitioning DIRECTORY --request-routing FORWARD --write-completion ACK_ONE --atomic-commit SAGA
   c 2 fault --pause off
   c 0 read a --partitioning DIRECTORY --request-routing CLIENT_AWARE
   ```

   Expected: the transaction is unsuccessful; once compensation succeeds, the `a` owner returns `A0`. During execution `a` may have been `A`. If compensation has not succeeded, the transaction stays unresolved rather than claiming restoration.

5. With the directory map in place, reject a two-key request and allow a one-key write:

   ```bash
   c 0 txn refused a A b B --partitioning DIRECTORY --atomic-commit SINGLE_KEY_ONLY
   c 0 write a A --partitioning DIRECTORY --request-routing FORWARD --atomic-commit SINGLE_KEY_ONLY
   c 0 read a --partitioning DIRECTORY
   ```

   Expected: the transaction returns `two-key refused`, the ordinary write succeeds, and the final read returns `A`.

## What we are not building this week

We are not building durable coordinator recovery, full transaction isolation, MVCC, or arbitrary application compensation. The required prepare-failure history and the saga's concrete previous-value restoration are the guarantees demonstrated here.

## Git

The work is on `example10/atomic_commit`. The lead reviews and merges the plugin pull request; the group submits its combined root `DESIGN.md`.
