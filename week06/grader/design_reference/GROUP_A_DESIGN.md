# Design: key/value platform

Group: Reference A (completed teaching example; fictional authors and aliases).

[Design solution index](README.md) · [Assignment](../../README.md)

## Roster

| Student name | CUNY alias | Plugin filename | Feature branch |
| --- | --- | --- | --- |
| Reference author 01 | example01 | partitioning.py | example01/partitioning |
| Reference author 02 | example02 | replication.py | example02/replication |
| Reference author 03 | example03 | write_completion.py | example03/write_completion |
| Reference author 04 | example04 | leader_replication.py | example04/leader_replication |
| Reference author 05 | example05 | conflicts.py | example05/conflicts |

## Platform reminder

Keys and values are opaque bytes. Membership is the current node list, not a fixed three-member constant. The demonstrations start with n0, n1, and n2; the common node commands, client helper, fault controls, and isolated practice setup are in [SETUP.md](SETUP.md). Each independent history starts from a fresh cluster. Mode flags are supplied per request. Expected outcomes below are design predictions, not newly recorded test results.

## Per owned plugin

### partitioning.py

**Plugin file:** `partitioning.py`.

**Modes we will implement:** `HASH_MOD`, `KEY_RANGE`, `SLOTS`, `DIRECTORY`, and `ITEM`.

**One history we will demo:** With three nodes, we write `key1=value1` through `key24=value24` and record the owners. We add `n3`, transfer values to their new owners, and compare placement under `HASH_MOD` and `SLOTS`. In a separate history, only `n0` initially holds `k=original`; we pin `k` to `n2` and show that rebalance physically transfers the bytes to `n2`.

**Commands:** The numbered [Demo](#demo) gives the client commands and expected results.

**A mode combination that should fail, and the error Write or Read returns:** `KEY_RANGE + CLIENT_AWARE`, writing `hex:f0` through `n0`, returns `ok=False error='not owner' owner=n2`. A pin under `ITEM` separately returns `ok=False`.

### replication.py

**Plugin file:** `replication.py`.

**Modes we will implement:** `STATE`, `LOG`, and `LOG_WITH_SNAPSHOT`.

**One history we will demo:** Pause non-owner `n2`. On owner `n1`, write `alpha=one` and then `alpha=two` with `ACK_ONE`. After unpause and catch-up, an isolated read on `n2` returns `two`. A longer history finishes at `alpha=four` and exercises snapshot catch-up.

**Commands:** See the numbered [Demo](#demo).

**A mode combination that should fail, and the error Write or Read returns:** With `n2` paused, `LOG + ACK_ALL` cannot get three acknowledgements. Write returns an unsuccessful response such as `ack timeout`, or a deadline. Choosing log replication does not make an unavailable member acknowledge.

### write_completion.py

**Plugin file:** `write_completion.py`.

**Modes we will implement:** `ACK_ONE`, `ACK_QUORUM`, and `ACK_ALL`.

**One history we will demo:** Initially all nodes store `alpha=seed`. We pause `n2`, write `alpha=later` on owner `n1` using ACK_ONE, then recover and repair `n2`. Its final local read returns `later`, even though it already had an older value. We also compare ALL and QUORUM with one unavailable member.

**Commands:** See [Demo](#demo).

**A mode combination that should fail, and the error Write or Read returns:** `STATE + ACK_ALL` with `n2` paused returns `ok=False error='ack timeout'`, or a deadline. `ACK_QUORUM` also fails if only one of the three members can acknowledge.

### leader_replication.py

**Plugin file:** `leader_replication.py`.

**Modes we will implement:** `SINGLE_LEADER`, `LEADERLESS`, and `MULTI_LEADER`.

**One history we will demo:** First a follower sends `alpha=before` to leader `n0`. We split `n0` from `n1/n2`. A SINGLE_LEADER write on `n1` then fails. Under LEADERLESS or MULTI_LEADER, `n0` accepts `alpha=L` and `n1` accepts `alpha=R`. Local reads return `L` on `n0` and `R` on `n1`; multileader copying also delivers `R` to reachable `n2`.

**Commands:** See [Demo](#demo).

**A mode combination that should fail, and the error Write or Read returns:** `SINGLE_LEADER + ACK_ONE` on follower `n1` after the split returns `ok=False error='not leader'`. Needing only one acknowledgement does not authorize the follower to become leader.

### conflicts.py

**Plugin file:** `conflicts.py`.

**Modes we will implement:** `OP_CRDT`, `STATE_CRDT`, and `APP_RECONCILE`.

**One history we will demo:** During a split, `n0` accepts `k=a,b` and `n1` accepts `k=b,c`. Before healing their local reads differ. After healing and rebalance, both CRDT modes return `a,b,c` on both sides. APP_RECONCILE keeps one complete original value; in our ordered laptop demo the later `n1` write wins, giving `b,c`.

**Commands:** See [Demo](#demo).

**A mode combination that should fail, and the error Write or Read returns:** During the split, `LEADERLESS + OP_CRDT + ACK_ALL` returns an unsuccessful write such as `ack timeout`, or a deadline. A merge policy cannot obtain a reply from the other side of a partition.

## Tradeoffs

### partitioning.py

| Mode | Fault or change | What Write does | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| HASH_MOD | Add n3 to n0/n1/n2 | Recompute hash(key) modulo 4 and forward to that owner | After transfer, the new owner of key7 returns value7 | Simple computation, but about 3/4 of uniformly hashed keys change owner |
| KEY_RANGE | Write neighboring keys aa and ab | Route both first bytes, 97, to n1 in the three-node range map | n1 returns the corresponding values for aa and ab | Nearby keys stay together, but a popular range can overload one node |
| SLOTS | Add n3 | Use stable rendezvous placement; only keys for which n3 wins move | Unchanged owners keep their values; n3 returns the original bytes for transferred keys | Less movement, but each placement compares scores for all members |
| DIRECTORY | Pin k to n2, then add n3 | Use the directory pin before the default hash rule | After rebalance, n2 returns original and remains the owner after the join | Manual placement requires sharing and retaining directory entries |
| ITEM | Attempt to pin k | Reject the pin; use computed placement for subsequent writes | The computed owner returns k's value | We give up manual reassignment |

### replication.py

| Mode | Fault or change | What Write does | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| STATE | n2 misses one and two | Send the latest key bytes with version information; ACK_ONE can finish locally | After repair, n2 returns two | Simple transfer, but a large value may be sent repeatedly and operation history is lost |
| LOG | n2 misses entries 0 and 1 | Retain ordered operations and send the missing suffix | After applying 0 then 1, n2 returns two | Extra log storage, gap handling, and duplicate handling |
| LOG_WITH_SNAPSHOT | n2 misses many entries | Send a state snapshot through index S, then entries greater than S | After repair, n2 returns four in the longer history | Shorter catch-up for a long backlog, but snapshots need a consistent boundary |

### write_completion.py

| Mode | Fault or change | What Write does | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| ACK_ONE | n2 is paused while alpha changes from seed to later | Succeed after one distinct member accepts later | n1 returns later; n2 can retain seed until repair, then returns later | Fast completion, but copies can lag |
| ACK_QUORUM | One of three members is paused | Require 2 acknowledgements; n0/n1 are sufficient | n0/n1 have later; n2 may be stale until repair | More waiting than ONE; fewer than a majority cannot make progress |
| ACK_ALL | n2 is paused | Require all 3 acknowledgements and fail or time out without n2 | n1 may already return later despite the failure; after repair n2 returns later | Stronger successful completion condition, but one unavailable member prevents success |

### leader_replication.py

| Mode | Fault or change | What Write does | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| SINGLE_LEADER | n1 loses contact with leader n0 | Forward while connected; reject when the leader cannot be reached | The rejected request does not change alpha to rejected on n1; existing before remains until another accepted update | One place orders writes, but isolated followers cannot keep writing |
| LEADERLESS | n0 and n1/n2 split | Accept L on n0 and R on n1 using ACK_ONE | During the split, n0 returns L and n1 returns R | More availability, but there is no single order for these concurrent values |
| MULTI_LEADER | The same split | Accept on either side and copy to other reachable eligible leaders | n0 returns L; n1 and, after delivery, n2 return R | Local progress requires extra copying and later conflict resolution |

### conflicts.py

| Mode | Fault or change | What Write does | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| OP_CRDT | n0 and n1 add different pieces during a split | Record each add with a unique source/counter id | Before heal, n0 has a,b and n1 has b,c; afterward both have a,b,c | Preserves additions, but operation records and duplicate suppression consume space |
| STATE_CRDT | The same split | Retain a token set and per-source version counters | Both nodes converge to a,b,c after exchanging state | No replay list is needed, but full state and metadata can be larger |
| APP_RECONCILE | Two replacements during a split | Keep the complete value with the later accepted-write tag | In this demo both converge to b,c, not a,b,c | Simple replacement can discard the other writer's information |

## Protocol notes

### partitioning.py

We order node ids by `(len(id), id)`, matching the starter. Our stable hash is the first eight bytes of SHA-256, interpreted as an unsigned big-endian integer. Every node uses that same rule; Python's randomized `hash()` is not used.

- `HASH_MOD`: `key → H(key) % N → ordered_members[index]`.
- `KEY_RANGE`: node index `i` begins at byte `floor(i*256/N)`. The owner is the highest index whose boundary is at most the first key byte; an empty key uses byte 0. With three nodes, the ranges begin at 0, 85, and 170.
- `SLOTS`: we choose the rendezvous variant of consistent placement used by the implementation reference. Each key is a stable placement item; we choose the node with the lowest `H(key + node_id_bytes)`, breaking ties by node order. Adding one member leaves all old scores unchanged. A key moves only when the new member has the winning score, about `1/(N+1)` of keys. This choice needs no separately mutable slot table.
- `DIRECTORY`: a stored pin wins; otherwise we use `HASH_MOD`. Membership updates do not erase pins.
- `ITEM`: use the computed hash owner and reject pin requests.

On a join, we share the new id **and its usable host/port**, then reevaluate local keys. For each new owner we send `Replicate(key, value, kind='STATE', source=...)`, preserving conflict metadata when present. We keep the old copy if transfer fails. Rebalance retries transfer; a changed ownership count is not evidence of successful delivery. A pin is shared with the nodes doing lookups. The demo explicitly installs the same pin on all three nodes.

### replication.py

We assign increasing indexes at the owner. For the two-write history, entry 0 is `(alpha, one)` and entry 1 is `(alpha, two)`. Each peer has a confirmed applied position. Failed sends do not advance that position.

| Mode | Messages for these two writes |
| --- | --- |
| STATE | `Replicate(kind='STATE', key=alpha, value=two, index=1, source=n1)` is sufficient to transfer the current value; replaying one is unnecessary |
| LOG | Send `Replicate(kind='LOG', key=alpha, value=one, index=0, source=n1)`, then the matching request for two at index 1 |
| LOG_WITH_SNAPSHOT | Send `Replicate(kind='SNAPSHOT', snapshot_blob={alpha: two}, index=1, source=n1)` when the peer is far behind, then any entries after 1 |

The actual snapshot blob uses the starter's byte-safe store encoder. In this model, a backlog of at least four entries triggers a snapshot; smaller backlogs use the log. We capture the snapshot and its index together under the node lock. If a write of `three` at index 2 occurs after a snapshot through index 1, entry 2 is sent afterward. The receiver never treats that older snapshot as permission to erase the newer acknowledged write.

For LOG, the receiver remembers the next expected index, buffers gaps, and ignores already applied entries. For STATE, it refuses an older version over a newer version from the same writer. Snapshot installation establishes the included index, then buffered newer entries are applied. The response's `applied_index` acknowledges completed application, not merely receipt. This design's ordered stream has one writer; conflict handling for concurrent writers belongs to `conflicts.py`.

### write_completion.py

We compute `W=1`, `W=N//2+1`, or `W=N`. In a five-node cluster QUORUM needs three acknowledgements; two reachable nodes are not a majority of five. We count each member once, including the local installation.

We ask the replication policy to install the local version, then send that version to peers. Unsuccessful deliveries are kept as pending work. ONE may finish before all deliveries; QUORUM and ALL finish successfully only after reaching their threshold. Exhausting the request's wait budget returns failure with the acknowledgements actually received.

Repair sends pending versions after recovery. Read repair compares versions, not just whether a key is present: `seed` must be replaced by `later`. For the demo, one owner orders a key's writes. Pending work retains the newest needed state, or the required ordered suffix for a log policy. We do not discard a log dependency merely because a later value exists.

A failed Write may have installed data locally or on a subset of replicas. We retain that data and repair it; we do not pretend an acknowledgement failure rolled back the operation. A successful quorum write alone also does not make every single-replica read current.

### leader_replication.py

For SINGLE_LEADER, we consult `node.leader` and the current election term before installing a value. A follower forwards the unchanged request to that leader, with `hop` increased by one. If the leader is unknown, unreachable, or no longer authorized, the follower returns `not leader`. Forwarding stops after 8 hops. The default when no leader mode is selected is normal owner-based routing, not an implicit SINGLE_LEADER policy.

For this model's MULTI_LEADER mode, every current member is eligible to accept a write. After accepting it, the node sends a `Replicate` message with the original bytes/version and any conflict metadata to every other reachable leader. We do not send another ordinary Write, which could start a forwarding or replication loop. Failed destinations remain eligible for later repair. LEADERLESS permits admission locally; replication and acknowledgement rules remain separate supporting policies.

Both split writes use ACK_ONE. With ACK_ALL, even an eligible leader cannot succeed without all members. After healing, the selected conflict policy decides whether `L` or `R` wins or whether values merge. Admission alone does not promise convergence.

### conflicts.py

We define `tokens(v)` as the set of nonempty byte pieces separated by commas. The CRDT result is `b','.join(sorted(tokens(left) | tokens(right)))`. Thus combining `b'a,b'` and `b'b,c'` gives `b'a,b,c'`. Union is unchanged by repetition and independent of message order. These examples are add-only sets; there is no remove operation.

For OP_CRDT, a local write creates an operation such as `{id: n0:1, add: [a,b]}`. Peers retain operations by id and ignore duplicate ids. Receiving `{id: n1:1, add: [b,c]}` adds only previously unseen information. A peer that missed an operation receives it during anti-entropy. Binary pieces are encoded losslessly in metadata, for example as hex strings.

For STATE_CRDT, the wire carries the complete set and a version vector. The two initial states are `{a,b}, {n0:1}` and `{b,c}, {n1:1}`. Their merged state is `{a,b,c}, {n0:1,n1:1}`. We take each counter's maximum and union the sets. Version metadata describes observed updates; it does not replace the value-combination rule.

For APP_RECONCILE, each accepted client write receives a `(timestamp, source_id)` tag. The pairwise rule chooses the whole value with the greater tag; ties use the source id. Copies retain the original tag, so replaying an old copy does not make it a new write. The demo issues the `n0` write before the `n1` write on one laptop clock, making `b,c` the later value. This clock-based policy is a declared lab choice, not a guarantee of real-time ordering across unsynchronized machines.

We carry these records in `ReplicateRequest.meta` and preserve them during transfer. After healing, rebalance exchanges state/operations in both directions. No node needs to read the other side during the partition to accept an ACK_ONE write.

## Demo

### partitioning.py

1. Start a fresh three-node cluster as described in [SETUP.md](SETUP.md). In the client terminal, write 24 keys and record each response's `owner`:

   ```bash
   PLACE_MODE=HASH_MOD
   for demo_key in $(seq 1 24); do
       c 0 write "key$demo_key" "value$demo_key" --partitioning "$PLACE_MODE" --request-routing FORWARD --write-completion ACK_ONE
   done
   ```

   Expected: all writes succeed, and the owners include more than one node.

2. Start a fourth process in a new terminal with the same environment and directory:

   ```bash
   python -m platform.node --node-id n3 --port 9603 --peers n0=127.0.0.1:9600,n1=127.0.0.1:9601,n2=127.0.0.1:9602,n3=127.0.0.1:9603
   ```

   In the client terminal, announce it and repair:

   ```bash
   c 0 add-node n3 127.0.0.1 9603 --partitioning "$PLACE_MODE"
   for demo_node in 0 1 2 3; do
       c "$demo_node" rebalance --partitioning "$PLACE_MODE"
   done
   for demo_key in $(seq 1 24); do
       c 0 read "key$demo_key" --partitioning "$PLACE_MODE" --request-routing FORWARD
   done
   ```

   Expected: each read returns its corresponding `value1` through `value24`. Repeating step 1 now prints the new owners. That second write loop measures placement; step 5 below independently demonstrates movement without rewriting the value.

3. Stop all four processes and restart only the original three. Repeat steps 1–2 with `PLACE_MODE=SLOTS`. For a large uniform sample, `HASH_MOD` moves about 75% and `SLOTS` about 25% when adding a fourth node. Twenty-four keys need not give those exact percentages; the supplied role tests provide an additional placement check.

4. On another fresh three-node cluster, check neighboring ranges and the rejected non-owner write:

   ```bash
   c 0 write aa first --partitioning KEY_RANGE --request-routing FORWARD
   c 0 write ab second --partitioning KEY_RANGE --request-routing FORWARD
   c 1 read aa --partitioning KEY_RANGE
   c 1 read ab --partitioning KEY_RANGE
   c 0 write hex:f0 rejected --partitioning KEY_RANGE --request-routing CLIENT_AWARE
   ```

   Expected: both successful writes name `n1`; its reads return `first` and `second`. The final write fails with `not owner`, naming `n2`.

5. On a fresh cluster, first prevent copying, then change the pin and repair:

   ```bash
   for demo_node in 0 1 2; do
       c "$demo_node" fault --isolate on
       c "$demo_node" pin k n0 --partitioning DIRECTORY
   done
   c 0 write k original --partitioning DIRECTORY --request-routing FORWARD --write-completion ACK_ONE
   for demo_node in 0 1 2; do
       c "$demo_node" pin k n2 --partitioning DIRECTORY
   done
   c 2 read k --partitioning DIRECTORY --request-routing CLIENT_AWARE
   heal
   c 0 rebalance --partitioning DIRECTORY
   c 2 fault --isolate on
   c 2 read k --partitioning DIRECTORY --request-routing CLIENT_AWARE
   heal
   c 0 pin k n1 --partitioning ITEM
   ```

   Expected: the first read on `n2` has `found=False`; the later isolated read has `found=True value=original`. The ITEM pin returns `ok=False`. Repeating the join from step 2 with `PLACE_MODE=DIRECTORY` leaves the pin on `n2`; a subsequent DIRECTORY write of `k` still names `n2` as owner.

### replication.py

1. Start a fresh three-node cluster using [SETUP.md](SETUP.md). Run the following for STATE, and repeat on a fresh cluster for LOG:

   ```bash
   REPL_MODE=STATE
   c 2 fault --pause on
   c 1 write alpha one --partitioning KEY_RANGE --replication "$REPL_MODE" --write-completion ACK_ONE
   c 1 write alpha two --partitioning KEY_RANGE --replication "$REPL_MODE" --write-completion ACK_ONE
   c 2 fault --pause off
   c 1 rebalance --partitioning KEY_RANGE --replication "$REPL_MODE"
   c 2 fault --isolate on
   c 2 read alpha --partitioning KEY_RANGE --replication "$REPL_MODE" --request-routing CLIENT_AWARE
   heal
   ```

   Expected: both writes succeed. The final read on `n2` returns `two`. Blocking its outgoing calls makes this a check of its local copy. In the LOG run, the protocol applies one before two; the final read alone cannot show that order, so the message/apply path is part of the design evidence.

2. On a fresh cluster, make a longer backlog:

   ```bash
   c 2 fault --pause on
   for demo_value in one two three four; do
       c 1 write alpha "$demo_value" --partitioning KEY_RANGE --replication LOG_WITH_SNAPSHOT --write-completion ACK_ONE
   done
   c 2 fault --pause off
   c 1 rebalance --partitioning KEY_RANGE --replication LOG_WITH_SNAPSHOT
   c 2 fault --isolate on
   c 2 read alpha --partitioning KEY_RANGE --replication LOG_WITH_SNAPSHOT --request-routing CLIENT_AWARE
   heal
   ```

   Expected: all writes succeed and `n2` returns `four`, the value in the final snapshot. A snapshot through the second write would instead require replay of the third and fourth writes. Neither path may end at `two` after `four` has been acknowledged.

3. With `n2` paused again, demonstrate the failure combination:

   ```bash
   c 2 fault --pause on
   c 1 write alpha blocked --partitioning KEY_RANGE --replication LOG --write-completion ACK_ALL
   c 2 fault --pause off
   ```

   Expected: the write does not return success while the required acknowledgement is missing. A timeout can still leave `blocked` installed on some nodes; it is not a rollback.

### write_completion.py

1. Start fresh using [SETUP.md](SETUP.md), seed all copies, and update with ONE:

   ```bash
   c 1 write alpha seed --partitioning KEY_RANGE --replication STATE --write-completion ACK_ALL
   c 2 fault --pause on
   c 1 write alpha later --partitioning KEY_RANGE --replication STATE --write-completion ACK_ONE
   c 2 fault --pause off
   c 1 rebalance --partitioning KEY_RANGE --replication STATE
   c 2 fault --isolate on
   c 2 read alpha --partitioning KEY_RANGE --request-routing CLIENT_AWARE
   heal
   ```

   Expected: both writes succeed, and the isolated final read returns `later`, not `seed`.

2. Compare the completion thresholds:

   ```bash
   c 2 fault --pause on
   c 1 write beta all-value --partitioning KEY_RANGE --replication STATE --write-completion ACK_ALL
   c 1 write gamma quorum-value --partitioning KEY_RANGE --replication STATE --write-completion ACK_QUORUM
   c 2 fault --pause off
   c 1 rebalance --partitioning KEY_RANGE --replication STATE
   c 2 fault --isolate on
   c 2 read beta --partitioning KEY_RANGE --request-routing CLIENT_AWARE
   c 2 read gamma --partitioning KEY_RANGE --request-routing CLIENT_AWARE
   heal
   ```

   Expected: the ALL write fails or times out; QUORUM succeeds with n0/n1. After repair, `n2` returns `all-value` and `quorum-value`. The first value demonstrates that failed acknowledgement is not rollback.

3. Block both outgoing replication paths from owner `n1` and request QUORUM:

   ```bash
   c 1 fault --drop-to n0,n2
   c 1 write alpha insufficient --partitioning KEY_RANGE --replication STATE --write-completion ACK_QUORUM
   heal
   ```

   Expected: only the local node can acknowledge, so Write is unsuccessful. The threshold stays at two. With five configured members the corresponding threshold is three, as checked by the supplied membership test.

### leader_replication.py

1. Start fresh using [SETUP.md](SETUP.md). Check the initial leader and write through a follower:

   ```bash
   c 0 status
   c 1 write alpha before --partitioning KEY_RANGE --leader-replication SINGLE_LEADER --write-completion ACK_ONE
   ```

   Expected in this chosen forwarding design: Status names `n0`; the write succeeds after reaching it. The assignment also allows a follower to return `not leader`, but our solution chooses forwarding when possible.

2. Split the network and show the failing combination:

   ```bash
   split_n0
   c 1 write alpha rejected --partitioning KEY_RANGE --leader-replication SINGLE_LEADER --write-completion ACK_ONE
   ```

   Expected: `ok=False error='not leader'`. The rejected value is not installed by this request.

3. While the split remains, allow leaderless writes:

   ```bash
   c 0 write alpha L --partitioning KEY_RANGE --leader-replication LEADERLESS --write-completion ACK_ONE
   c 1 write alpha R --partitioning KEY_RANGE --leader-replication LEADERLESS --write-completion ACK_ONE
   c 0 read alpha --partitioning KEY_RANGE --request-routing CLIENT_AWARE
   c 1 read alpha --partitioning KEY_RANGE --request-routing CLIENT_AWARE
   heal
   ```

   Expected: both writes succeed, and the reads return `L` on `n0` and `R` on `n1`.

4. Restart the cluster and show multileader acceptance and copying:

   ```bash
   split_n0
   c 0 write alpha L --partitioning KEY_RANGE --leader-replication MULTI_LEADER --write-completion ACK_ONE
   c 1 write alpha R --partitioning KEY_RANGE --leader-replication MULTI_LEADER --write-completion ACK_ONE
   c 2 fault --isolate on
   c 2 read alpha --partitioning KEY_RANGE --request-routing CLIENT_AWARE
   c 0 read alpha --partitioning KEY_RANGE --request-routing CLIENT_AWARE
   heal
   ```

   Expected: `n2` returns its received copy `R` without fetching from `n1`; `n0` still returns `L`. The protocol's multileader copy path is also reviewed because a supporting replication policy can copy the same value.

### conflicts.py

1. Start fresh using [SETUP.md](SETUP.md), select a merge mode, and create the split values:

   ```bash
   MERGE_MODE=OP_CRDT
   split_n0
   c 0 write k a,b --partitioning KEY_RANGE --leader-replication LEADERLESS --write-completion ACK_ONE --conflicts "$MERGE_MODE"
   c 1 write k b,c --partitioning KEY_RANGE --leader-replication LEADERLESS --write-completion ACK_ONE --conflicts "$MERGE_MODE"
   c 0 read k --partitioning KEY_RANGE --request-routing CLIENT_AWARE
   c 1 read k --partitioning KEY_RANGE --request-routing CLIENT_AWARE
   ```

   Expected: both writes succeed; the reads return `a,b` on `n0` and `b,c` on `n1`.

2. Heal, exchange updates from every member, and check local copies:

   ```bash
   heal
   for demo_node in 0 1 2; do
       c "$demo_node" rebalance --partitioning KEY_RANGE --conflicts "$MERGE_MODE"
   done
   for demo_node in 0 1; do
       c "$demo_node" fault --isolate on
       c "$demo_node" read k --partitioning KEY_RANGE --request-routing CLIENT_AWARE
   done
   heal
   ```

   Expected: both local reads return `a,b,c`. Another rebalance does not add duplicates or change that value.

3. Restart and repeat steps 1–2 with `MERGE_MODE=STATE_CRDT`; the final bytes are again `a,b,c`. Restart and repeat with `MERGE_MODE=APP_RECONCILE`; in the stated write order and clock assumption, the final bytes are `b,c`. The solution does not union replacements in APP_RECONCILE.

4. On a fresh split, show the failing combination using a separate key:

   ```bash
   split_n0
   c 0 write blocked a --partitioning KEY_RANGE --leader-replication LEADERLESS --conflicts OP_CRDT --write-completion ACK_ALL
   heal
   ```

   Expected: the write fails or times out without all acknowledgements. Its local effect may still exist; this does not change the successful split-history expectations above.

## What we are not building this week

### partitioning.py

We are not building automatic load measurement, a durable membership service, or safe concurrent membership reconfiguration. The demonstrated join is serialized, and all nodes eventually receive the same membership and directory entries.

### replication.py

We are not implementing disk-backed logs, unbounded history retention, or a global order across concurrent leaders. State survives a pause; a restarted empty process needs a new catch-up, not a claim that memory was durable.

### write_completion.py

We are not promising linearizable reads from any arbitrary replica, disk durability, or automatic rollback of failed writes. This policy determines the acknowledgement condition and repair obligations.

### leader_replication.py

We are not implementing full consensus or defining the conflict winner in this plugin. Leader election establishes authorization, and conflict resolution/repair handles divergent values after a split.

### conflicts.py

We are not implementing removes, arbitrary application-specific merging, or a globally synchronized clock. We retain enough in-memory operation/version metadata for these histories; production metadata garbage collection is outside scope.

## Git

Reference author 01 is the model group lead. Each author works on the feature branch listed in the roster, implements only the claimed plugin, and opens a pull request. The lead reviews and merges the changes. This completed shared document is submitted as `DESIGN.md` at the root of the group repository; implementation files stay under `week06/platform/plugins/`. The provided node, client, protocol, generated stubs, base classes, and other protected files are unchanged.
