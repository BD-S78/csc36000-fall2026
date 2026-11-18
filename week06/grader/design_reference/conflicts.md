# Design solution: conflicts

Group: Reference A. This is the completed conflict-resolution portion of the [model group design](GROUP_A_DESIGN.md).

## Roster

| Student name | CUNY alias | Plugin filename | Feature branch |
| --- | --- | --- | --- |
| Reference author 05 | example05 | conflicts.py | example05/conflicts |

## Platform reminder

Values are opaque bytes. This assignment explicitly defines comma-separated pieces for the two CRDT policies; we split byte strings on `b','` without requiring UTF-8. [SETUP.md](SETUP.md) supplies the three nodes and client helpers.

## Per owned plugin

**Plugin file:** `conflicts.py`.

**Modes we will implement:** `OP_CRDT`, `STATE_CRDT`, and `APP_RECONCILE`.

**One history we will demo:** During a split, `n0` accepts `k=a,b` and `n1` accepts `k=b,c`. Before healing their local reads differ. After healing and rebalance, both CRDT modes return `a,b,c` on both sides. APP_RECONCILE keeps one complete original value; in our ordered laptop demo the later `n1` write wins, giving `b,c`.

**Commands:** See [Demo](#demo).

**A mode combination that should fail, and the error Write or Read returns:** During the split, `LEADERLESS + OP_CRDT + ACK_ALL` returns an unsuccessful write such as `ack timeout`, or a deadline. A merge policy cannot obtain a reply from the other side of a partition.

## Tradeoffs

| Mode | Fault or change | What Write does | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| OP_CRDT | n0 and n1 add different pieces during a split | Record each add with a unique source/counter id | Before heal, n0 has a,b and n1 has b,c; afterward both have a,b,c | Preserves additions, but operation records and duplicate suppression consume space |
| STATE_CRDT | The same split | Retain a token set and per-source version counters | Both nodes converge to a,b,c after exchanging state | No replay list is needed, but full state and metadata can be larger |
| APP_RECONCILE | Two replacements during a split | Keep the complete value with the later accepted-write tag | In this demo both converge to b,c, not a,b,c | Simple replacement can discard the other writer's information |

## Protocol notes

We define `tokens(v)` as the set of nonempty byte pieces separated by commas. The CRDT result is `b','.join(sorted(tokens(left) | tokens(right)))`. Thus combining `b'a,b'` and `b'b,c'` gives `b'a,b,c'`. Union is unchanged by repetition and independent of message order. These examples are add-only sets; there is no remove operation.

For OP_CRDT, a local write creates an operation such as `{id: n0:1, add: [a,b]}`. Peers retain operations by id and ignore duplicate ids. Receiving `{id: n1:1, add: [b,c]}` adds only previously unseen information. A peer that missed an operation receives it during anti-entropy. Binary pieces are encoded losslessly in metadata, for example as hex strings.

For STATE_CRDT, the wire carries the complete set and a version vector. The two initial states are `{a,b}, {n0:1}` and `{b,c}, {n1:1}`. Their merged state is `{a,b,c}, {n0:1,n1:1}`. We take each counter's maximum and union the sets. Version metadata describes observed updates; it does not replace the value-combination rule.

For APP_RECONCILE, each accepted client write receives a `(timestamp, source_id)` tag. The pairwise rule chooses the whole value with the greater tag; ties use the source id. Copies retain the original tag, so replaying an old copy does not make it a new write. The demo issues the `n0` write before the `n1` write on one laptop clock, making `b,c` the later value. This clock-based policy is a declared lab choice, not a guarantee of real-time ordering across unsynchronized machines.

We carry these records in `ReplicateRequest.meta` and preserve them during transfer. After healing, rebalance exchanges state/operations in both directions. No node needs to read the other side during the partition to accept an ACK_ONE write.

## Demo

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

We are not implementing removes, arbitrary application-specific merging, or a globally synchronized clock. We retain enough in-memory operation/version metadata for these histories; production metadata garbage collection is outside scope.

## Git

The work is on `example05/conflicts`, merged through a lead-reviewed pull request. The group stores the combined design at root as `DESIGN.md`.
