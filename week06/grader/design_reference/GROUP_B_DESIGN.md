# Design: key/value platform

Group: Reference B (completed teaching example; fictional authors and aliases).

[Design solution index](README.md) · [Assignment](../../README.md)

## Roster

| Student name | CUNY alias | Plugin filename | Feature branch |
| --- | --- | --- | --- |
| Reference author 06 | example06 | processing_guarantees.py | example06/processing_guarantees |
| Reference author 07 | example07 | request_routing.py | example07/request_routing |
| Reference author 08 | example08 | leader_election.py | example08/leader_election |
| Reference author 09 | example09 | session_models.py | example09/session_models |
| Reference author 10 | example10 | atomic_commit.py | example10/atomic_commit |

## Platform reminder

Keys and values are opaque bytes. Membership is the current node list, not a fixed three-member constant. The demonstrations start with n0, n1, and n2; the common node commands, client helper, fault controls, and isolated practice setup are in [SETUP.md](SETUP.md). Each independent history starts from a fresh cluster. Mode flags are supplied per request. Expected outcomes below are design predictions, not newly recorded test results.

## Per owned plugin

### processing_guarantees.py

**Plugin file:** `processing_guarantees.py`.

**Modes we will implement:** `AT_MOST_ONCE`, `AT_LEAST_ONCE`, `EXACTLY_ONCE`, with resume by `LOG` and `SNAPSHOT`.

**One history we will demo:** Run `demo` has step 0, `Write(k1,v1)`, and step 1, `Write(k2,v2)`. With `n2` paused and ACK_ALL selected, the first step cannot be confirmed. AT_MOST_ONCE skips the uncertain step. AT_LEAST_ONCE stops uncertain and retries after unpause. EXACTLY_ONCE reuses the step's identity so retry completes the same logical effect.

**Commands:** See [Demo](#demo).

**A mode combination that should fail, and the error Write or Read returns:** `AT_LEAST_ONCE + ACK_ALL` while `n2` is paused makes the inner Write unsuccessful (`ack timeout` or deadline). The run retains `state=uncertain`; it does not claim both steps completed.

### request_routing.py

**Plugin file:** `request_routing.py`.

**Modes we will implement:** `FORWARD`, `DIRECTORY_TIER`, and `CLIENT_AWARE`.

**One history we will demo:** Send `hex:f0=forwarded` through non-owner `n0` and read it on owner `n2`. Reject a different non-owner write under CLIENT_AWARE and show the owner has no value from that call. For DIRECTORY_TIER, cache `r → n1`, move its directory pin to `n2`, make the cached destination unreachable, and show one fresh lookup delivers `r=after` to `n2`.

**Commands:** See [Demo](#demo).

**A mode combination that should fail, and the error Write or Read returns:** `KEY_RANGE + CLIENT_AWARE` writing `hex:f1` through `n0` returns `ok=False error='not owner' owner=n2`. The call does not install the rejected value on `n2`.

### leader_election.py

**Plugin file:** `leader_election.py`.

**Modes we will implement:** `BULLY`, `RING`, and `RAFT_STYLE`.

**One history we will demo:** Bully elects the highest remaining reachable id after the current highest-id leader fails. Ring elects the reachable successor of failed initial leader `n0`, namely `n1`. In a split between `n0` and `n1/n2`, Bully can elect on both sides, while Raft-style denies the one-member side and permits the two-member side.

**Commands:** See [Demo](#demo).

**A mode combination that should fail, and the error Write or Read returns:** After the split, `RAFT_STYLE + SINGLE_LEADER + ACK_ONE` on minority node `n0` cannot authorize `alpha=minority`. Write returns an unsuccessful response such as `not leader`; one available acknowledgement does not replace a majority election.

### session_models.py

**Plugin file:** `session_models.py`.

**Modes we will implement:** `READ_OWN_WRITES`, `MONOTONIC_READS`, and `NO_SESSION`.

**One history we will demo:** All nodes initially hold `alpha=old`. Owner `n1` accepts `alpha=one` for session `s1` while its outgoing replication paths are blocked. The same session reads through stale nodes `n0` and `n2`; successful strict-session reads return `one`. When a reader cannot contact the session's authority, it fails instead of returning `old` as a successful strict-session read.

**Commands:** See [Demo](#demo).

**A mode combination that should fail, and the error Write or Read returns:** `READ_OWN_WRITES + session_id=s1` on isolated stale `n0` fails with `stale read` or an authority-unavailable error/deadline. `CLIENT_AWARE` routing does not override the session guarantee and permit a stale success.

### atomic_commit.py

**Plugin file:** `atomic_commit.py`.

**Modes we will implement:** `TWO_PC`, `SAGA`, and `SINGLE_KEY_ONLY`.

**One history we will demo:** With `n2` paused, a transaction to set `a=A` and `b=B` cannot finish its prepare phase. TWO_PC leaves both old values visible. Once `n2` recovers, a new transaction can commit both. Under SAGA, `a` may become `A` before the write to `b` fails, after which compensation restores `a=A0`.

**Commands:** See [Demo](#demo).

**A mode combination that should fail, and the error Write or Read returns:** A `TWO_PC + DIRECTORY` transaction whose `b` owner is paused fails or blocks in Prepare (`prepare blocked` or a deadline), with no commit decision. `SINGLE_KEY_ONLY` returns `two-key refused` for a two-key transaction, while an ordinary one-key Write still succeeds.

## Tradeoffs

### processing_guarantees.py

| Mode | Fault or change | What Write/run does | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| AT_MOST_ONCE | Step 0 is uncertain | Record it as attempted and skipped; do not execute it again on resume | n1 may already have v1, or k1 may be missing if no effect occurred; k1 need not be in the confirmed applied list | Avoids repeated attempts, but may lose work |
| AT_LEAST_ONCE | Step 0 is uncertain | Stop, then retry step 0 after recovery before continuing to step 1 | After successful resume, n1 returns v1 for k1 and v2 for k2 | Makes progress after recovery, but retries can repeat effects |
| EXACTLY_ONCE | An installed effect lacks a successful reply | Reuse demo:0 and finish its outstanding work instead of installing a second logical effect | n1 returns v1 and v2, with one logical effect for each step | Requires step identity and effect bookkeeping as well as retries |
| resume LOG | The attempt log is newer than the checkpoint | Rebuild outcomes; retry the uncertain step or continue after a confirmed step | Confirmed values remain; unfinished work is completed according to the selected processing policy | Retains and scans detailed records |
| resume SNAPSHOT | Work happened after the saved checkpoint | Restore its saved next-step position and replay/reconcile later work according to the processing policy | Previously completed work is not invented or applied twice under EXACTLY_ONCE | Saves recovery state less often, but can revisit more steps |

### request_routing.py

| Mode | Fault or change | What Write does | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| FORWARD | Client contacts n0 for n2's key | Forward with hop increased by one | n2 returns forwarded for hex:f0 | A simple client costs an extra network hop and needs loop protection |
| DIRECTORY_TIER | Cached r→n1 becomes stale after pinning r to n2 | Try the cached route, discard it on failure, refresh once, then send to n2 | n2 returns after for r | Directory availability and cache management add cost |
| CLIENT_AWARE | Client contacts n0 for n2's new key | Reject with not owner and the current owner id | n2 reports found=False for rejected hex:f1 | The client must select or retry the correct destination |

### leader_election.py

| Mode | Fault or change | What election and Write do | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| BULLY | Highest leader n2 fails | Highest remaining reachable id n1 takes over; each side of a split can also elect | Seeded alpha=seed remains seed; after split writes, n0 can have L while n1 has R | Simple priority, but separate components can have different leaders |
| RING | Initial leader n0 fails | Select the next reachable id after n0, which is n1; authorized writes use it | Election alone leaves alpha=seed unchanged on surviving nodes | Requires a shared ring order and failure detection; it does not enforce majority agreement |
| RAFT_STYLE | Split n0 from n1/n2 | n0 cannot elect or accept new leader-authorized writes; n1/n2 can elect with two votes | n0 may read old seed, but cannot claim a successful new minority value | Minority write availability is sacrificed for a majority requirement |

### session_models.py

| Mode | Fault or change | What Write does | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| READ_OWN_WRITES | s1 moves from writer n1 to stale reader n0 | Record the confirmed per-key write version for s1 | A successful read through n0 returns one or a later version; inability to verify it causes failure | We may wait or fail even when a stale local copy exists |
| MONOTONIC_READS | s1 first sees one, then reads through stale n2 | Writes establish ordered versions; reads retain the highest version s1 has seen | The second successful read cannot return old; it returns one or later | Session history must remain authoritative when clients change nodes |
| NO_SESSION | Client reads a disconnected old replica | Add no session constraint | n0 may return old; ordinary repair can also produce a newer value when possible | No read-own-writes or monotonic-read guarantee |

### atomic_commit.py

| Mode | Fault or change | What transaction/Write does | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| TWO_PC | n2 is paused or killed during prepare | Stage at both owners and refuse to commit without both successful prepares | After failed prepare/recovery, n0 returns A0 and n2 returns B0; after a successful completed transaction, they return A and B | More coordination and blocking when the decision cannot be completed |
| SAGA | Write of b fails after a succeeds | Execute a, then b; compensate a if b fails | n0 can briefly return A, but after successful compensation returns A0 | Intermediate effects are visible and compensation itself can fail |
| SINGLE_KEY_ONLY | A request contains two distinct keys | Refuse the two-key transaction; allow ordinary writes | The refusal leaves A0/B0 unchanged; a later single-key write can make a=A | No two-key update guarantee |

## Protocol notes

### processing_guarantees.py

We store `run_id`, the exact ordered step list, selected modes, `next_step`, confirmed step ids, attempted/skipped ids, an uncertain-step marker, an attempt log, and a snapshot in `node.runs`. `RunGet` reads this record. A missing record returns `unknown run`, not a fabricated completed run.

We use zero-based operation identities: `demo:0` is always the write of `k1=v1`, and `demo:1` is always the write of `k2=v2`. EXACTLY_ONCE passes that identity as the Write idempotency key. A new identity for every retry would defeat duplicate suppression.

For this model's local-owner run, we distinguish **effect installed** from **required acknowledgements received**. The installed version and its step identity are recorded together under the operation's lock. An uncertain retry with an installed identity resends/repairs that version to the remaining replicas; it does not append a second local effect. If the effect was never installed, the same identity is used when applying it. Confirmation is recorded only after the requested acknowledgement condition is satisfied. This is the design requirement behind EXACTLY_ONCE; the starter's successful-response idempotency cache alone is insufficient for an effect whose reply was lost.

Our initial snapshot has `next_step=0`. We save a new checkpoint after every two confirmed steps. For example, suppose step 0 is confirmed in the log, step 1 is uncertain, and the snapshot still points to 0. LOG recovery starts at step 1. SNAPSHOT recovery starts at 0 and consults recorded identities: EXACTLY_ONCE reuses the existing step-0 effect, then finishes step 1. AT_MOST_ONCE retains its attempted/skipped set so an old checkpoint never causes another attempt; AT_LEAST_ONCE may repeat work. Reaching position 2 is justified only by recorded outcomes, never by the existence of a checkpoint file or a timeout.

The model preserves these records across pause/unpause in the same process. It does not claim the bookkeeping survives killing and restarting an in-memory node.

### request_routing.py

FORWARD uses the partitioning plugin's current owner. We copy the complete request, preserving key/value bytes, modes, session id, and idempotency key; only `hop` increases. Before forwarding again, `hop > 8` returns `hop limit`. A failed send returns `forward failed`, not a fabricated success.

DIRECTORY_TIER keeps a per-key owner cache. In this model the first two ordered members are directory contacts. A local directory contact can query the partitioning policy directly; a remote one supplies its existing key ownership through `Status.owners`, whose keys are hex encoded. For a new key without a directory entry we use the agreed partitioning rule. Failed or stale cached destinations are removed, a fresh lookup is made, and at most one retry is sent. The retry does not reset the hop count. An unavailable old destination therefore cannot trap a request in an unlimited loop.

CLIENT_AWARE returns the current owner in the Write response and makes no local installation on a non-owner. Existing local replicas can still serve ordinary reads according to the supporting read/repair policies; the rejection guarantee is about the rejected write's effect.

### leader_election.py

We use one deterministic node ordering and probe candidates with bounded peer RPCs. `node.reachable()` excludes configured drops but does not by itself prove a process is alive. A paused or stopped candidate that fails to answer the probe is not counted as an active winner.

For BULLY, the initiator contacts higher ids. A responding higher candidate takes over; if none responds, the initiator announces itself to reachable members. With `n2` stopped, `n1` wins. With a network split, highest ids can win independently in each component.

For RING, we implement the assignment's successor rule: walk the ordered membership starting immediately after the failed leader, wrapping around and skipping members that do not answer. With initial leader `n0` unavailable and `n1/n2` alive, `n1` wins. We announce that winner around the reachable ring. This is not a highest-id election under another name.

For RAFT_STYLE, a candidate raises its term, votes for itself, and sends `Elect(candidate=id, term=t, modes=...)`. A voter stores its term and its vote for that term; it grants at most one candidate per term, allowing repeat requests from that same candidate. Older-term requests are refused. A candidate becomes leader only with `N//2+1` distinct votes from current membership. A higher term invalidates an older cached leader. The minority records no usable leader, and the SINGLE_LEADER admission policy must refuse a write when there is no current authorization; falling back to an old/default leader would violate the design.

Elections select authority; they do not copy or commit a log. A seeded value stays unchanged simply because an election occurred. Replication and write completion remain responsible for moving bytes and acknowledgements.

### session_models.py

We choose a conservative design: the key's owner is the session authority for that key, and strict-session reads are served through that owner. All writes in this history follow normal owner-based routing; membership/ownership stays fixed during the session. This gives one version sequence per key instead of trying to compare unrelated counters from different writers.

At the owner, we retain the installed value's sequence, the latest confirmed write sequence for each `(session_id, key)`, and the highest sequence returned to that session. READ_OWN_WRITES requires a returned sequence at least as large as the session's last confirmed write. MONOTONIC_READS requires a sequence at least as large as its previous successful read. The owner reads the value and its sequence together and updates the session's read floor before returning.

A request arriving at another node is forwarded to the authority with the same session id, modes, and an incremented hop. The authority enforces the rule even on a forwarded request. The proxy returns that response; it does not label an unverified local value as current. Because every strict read for that key visits the same authority, its recorded read floor follows the session across client entry nodes. The fixed Read response does not need an added version field for this chosen design: the authority performs the comparison before sending the bytes.

If the authority cannot be reached, we return a failure. We do not fall back to stale local data under a strict session mode. NO_SESSION bypasses this extra constraint and leaves ordinary read/repair behavior in charge. If the value changes from `zebra` at sequence 1 to `apple` at sequence 2, `apple` is newer; the bytes are never used as a version comparison.

This choice sacrifices availability and does not support arbitrary leaderless writes outside the authority or changing key ownership without transferring session state. Those would require a shared version/session protocol beyond this fixed-owner demonstration.

### atomic_commit.py

For TWO_PC, coordinator `n0` looks up both owners and allocates distinct participant ids `tx1:a` and `tx1:b`. Distinct ids are also necessary if both keys happen to share one owner, since the starter's prepared table is indexed by transaction id.

1. Send `Prepare(tx1:a, a, A)` to `n0` and `Prepare(tx1:b, b, B)` to `n2`. Each owner saves its old bytes/existence and staged new bytes without making the new value visible. Duplicate Prepare messages for the same operation are safe.
2. If either owner refuses or does not answer, no commit is decided. We send Abort to reachable prepared owners and retain cleanup work for an unavailable participant. An aborted-id record rejects a late Prepare, so delayed messages cannot revive the abandoned transaction. A participant killed during prepare therefore cannot cause the other key to commit alone.
3. Only two successful prepares permit a commit decision. We record that decision and send Commit to both owners. Repeated Commit calls return the recorded result. We return success only after both have acknowledged. If a Commit reply is lost, we keep completing that decision; sending Abort is not a valid way to undo an already committed participant.

The required demo injects failure **during prepare** and checks reads after the attempted transaction. It leaves both values old. General concurrent-read isolation during commit publication is a separate requirement: two sequential Commit RPCs alone cannot prevent an observer from seeing one new value briefly. This teaching design does not claim full database isolation or recovery from a lost in-memory coordinator decision.

For SAGA, the coordinator first reads `a` from its owner and records `A0`. It writes `a=A`, then writes `b=B`, using the selected normal routing/acknowledgement policies. If the second write is unsuccessful, it sends a compensating write of `a=A0` to the owner. It retries compensation after temporary failures and reports unresolved compensation until the restoration is confirmed. A timeout of the `b` write may still leave a delayed effect on `b`; SAGA does not promise the all-or-neither result of the failed-prepare example.

The undo record includes whether `a` existed. For an absent key, restoring absence requires an owner-side undo action rather than writing empty bytes; those are different states. Our demonstrated saga starts with an existing value, so its compensation is exactly the ordinary write of `A0`. The plugin's participant undo bookkeeping can retain old existence/bytes for an owner-side compensation action without adding a new protobuf field.

For SINGLE_KEY_ONLY, we compare the two requested keys before any effect. Different keys return `state=refused error='two-key refused'`. A normal Write does not enter the two-key coordinator path.

## Demo

### processing_guarantees.py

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

### request_routing.py

1. Start fresh using [SETUP.md](SETUP.md). Demonstrate forwarding and rejection:

   ```bash
   c 0 write hex:f0 forwarded --partitioning KEY_RANGE --request-routing FORWARD --write-completion ACK_ONE
   c 2 read hex:f0 --partitioning KEY_RANGE --request-routing CLIENT_AWARE
   c 0 write hex:f1 rejected --partitioning KEY_RANGE --request-routing CLIENT_AWARE --write-completion ACK_ONE
   c 2 read hex:f1 --partitioning KEY_RANGE --request-routing CLIENT_AWARE
   ```

   Expected: the first write succeeds and `n2` returns `forwarded`. The second write fails with `not owner`, naming `n2`; its subsequent owner read reports `found=False`.

2. On a fresh cluster, establish and then invalidate a cached directory destination:

   ```bash
   for demo_node in 0 1 2; do
       c "$demo_node" pin r n1 --partitioning DIRECTORY
   done
   c 0 write r before --partitioning DIRECTORY --request-routing DIRECTORY_TIER --write-completion ACK_ONE
   for demo_node in 0 1 2; do
       c "$demo_node" pin r n2 --partitioning DIRECTORY
   done
   c 0 fault --drop-to n1
   c 0 write r after --partitioning DIRECTORY --request-routing DIRECTORY_TIER --write-completion ACK_ONE
   c 2 read r --partitioning DIRECTORY --request-routing CLIENT_AWARE
   heal
   ```

   Expected: the first write fills `n0`'s cache with `n1`. After the pin changes, the attempt to the retained cached destination fails. One new lookup gives `n2`, the retry succeeds, and `n2` returns `after`. The pin update changes the authoritative map; in this model it does not directly clear the routing cache, so this history exercises refresh on failure.

3. For loop protection, the protocol's boundary case is an incoming Write with `hop=9`: it returns `hop limit` before forwarding. The provided CLI does not expose a hop field. The supplied `test_forward_stops_at_hop_limit` constructs that request directly; it supplements the reproducible client history above without inventing a nonexistent client flag.

### leader_election.py

1. Start fresh using [SETUP.md](SETUP.md), seed the replicas, elect the highest id, then simulate its failure:

   ```bash
   c 1 write alpha seed --partitioning KEY_RANGE --write-completion ACK_ALL
   c 0 elect --leader-election BULLY
   c 2 fault --pause on
   c 0 elect --leader-election BULLY
   c 1 read alpha --partitioning KEY_RANGE
   c 2 fault --pause off
   ```

   Expected: the first election names `n2`, the second names `n1`, and the read returns `seed`. A bounded RPC timeout during election is a failed probe, not evidence that the unavailable highest id won.

2. Restart to restore initial leader `n0`, then demonstrate Ring:

   ```bash
   c 0 status
   c 0 fault --pause on
   c 1 elect --leader-election RING
   c 0 fault --pause off
   ```

   Expected: Status initially names `n0`; the Ring election names `n1`, its reachable successor.

3. Restart and split the membership:

   ```bash
   c 1 write alpha seed --partitioning KEY_RANGE --write-completion ACK_ALL
   split_n0
   c 0 elect --leader-election BULLY
   c 1 elect --leader-election BULLY
   c 0 elect --leader-election RAFT_STYLE
   c 1 elect --leader-election RAFT_STYLE
   c 0 write alpha minority --partitioning KEY_RANGE --leader-election RAFT_STYLE --leader-replication SINGLE_LEADER --write-completion ACK_ONE
   c 0 read alpha --partitioning KEY_RANGE --request-routing CLIENT_AWARE
   heal
   ```

   Expected: Bully names `n0` on the single-node side and `n2` on the pair's side. Raft-style gives `granted=False` and no usable leader on `n0`; a candidate on the pair can obtain two votes. The final write fails, and the isolated read on `n0` still returns `seed`, not `minority`.

### session_models.py

1. Start fresh using [SETUP.md](SETUP.md). Create an old replica and a newer owner value:

   ```bash
   SESSION_MODE=READ_OWN_WRITES
   c 1 write alpha old --partitioning KEY_RANGE --write-completion ACK_ALL
   c 1 fault --drop-to n0,n2
   c 1 write alpha one --partitioning KEY_RANGE --write-completion ACK_ONE --session-models "$SESSION_MODE" --session-id s1
   ```

   Expected: both writes succeed. `n1` has `one`; `n0/n2` still have `old`. The drop is intentionally one-way: those nodes can still send a read to `n1`, which can answer that RPC locally.

2. Read in the same session through different entry nodes:

   ```bash
   c 1 read alpha --partitioning KEY_RANGE --session-models "$SESSION_MODE" --session-id s1
   c 0 read alpha --partitioning KEY_RANGE --session-models "$SESSION_MODE" --session-id s1
   c 2 read alpha --partitioning KEY_RANGE --session-models "$SESSION_MODE" --session-id s1
   ```

   Expected: all three successful responses return `one`. In this forwarding solution, `served_by` identifies `n1`, the authority. Session state is not lost just because the client contacted a different process.

3. Prevent one reader from consulting the authority:

   ```bash
   c 0 fault --isolate on
   c 0 read alpha --partitioning KEY_RANGE --request-routing CLIENT_AWARE --session-models "$SESSION_MODE" --session-id s1
   c 0 read alpha --partitioning KEY_RANGE --request-routing CLIENT_AWARE --session-models NO_SESSION --session-id s1
   heal
   ```

   Expected: the strict-session read fails; it must not return `old` with `ok=True`. NO_SESSION is allowed to return the existing local `old` copy. If another mechanism had already repaired that copy, returning `one` would also be permitted under NO_SESSION.

4. Restart and repeat steps 1–3 with `SESSION_MODE=MONOTONIC_READS`. The first read in step 2 establishes that `s1` has seen `one`. Later successful reads through `n0/n2` must not go back to `old`. In the disconnected case the correct conservative result is failure, not an older successful value.

### atomic_commit.py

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

### processing_guarantees.py

We are not implementing disk recovery, external payment/email side effects, or distributed exactly-once execution across independently restarted owners. This solution's effect/identity bookkeeping covers the local-owner, in-memory pause and retry history; a broader failure model needs corresponding durable coordination.

### request_routing.py

We are not building a separate directory server, a smart client library, or general automatic discovery. The existing membership, partitioning policy, Status RPC, and bounded retry supply this exercise's routing information.

### leader_election.py

We are not building full Raft log replication, durable vote recovery, or automatic membership-change consensus. Terms and votes are in memory for the stated pause/split histories. The design still requires minority write refusal; an election response alone is not enough.

### session_models.py

We are not building a global version order, migrating session authorities, or session recovery after process restart. The fixed-owner approach gives a complete rule for the assignment's cross-node pause/staleness history while keeping the provided RPC schema unchanged.

### atomic_commit.py

We are not building durable coordinator recovery, full transaction isolation, MVCC, or arbitrary application compensation. The required prepare-failure history and the saga's concrete previous-value restoration are the guarantees demonstrated here.

## Git

Reference author 06 is the model group lead. Each author works on the feature branch listed in the roster, implements only the claimed plugin, and opens a pull request. The lead reviews and merges the changes. This completed shared document is submitted as `DESIGN.md` at the root of the group repository; implementation files stay under `week06/platform/plugins/`. The provided node, client, protocol, generated stubs, base classes, and other protected files are unchanged.
