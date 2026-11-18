# Design solution: partitioning

Group: Reference A. This is the completed partitioning portion of the [model group design](GROUP_A_DESIGN.md).

## Roster

| Student name | CUNY alias | Plugin filename | Feature branch |
| --- | --- | --- | --- |
| Reference author 01 | example01 | partitioning.py | example01/partitioning |

## Platform reminder

Keys and values are opaque bytes. All nodes use the same ordered membership. The demos use [the shared setup](SETUP.md), including its `c` client helper and three initial nodes.

## Per owned plugin

**Plugin file:** `partitioning.py`.

**Modes we will implement:** `HASH_MOD`, `KEY_RANGE`, `SLOTS`, `DIRECTORY`, and `ITEM`.

**One history we will demo:** With three nodes, we write `key1=value1` through `key24=value24` and record the owners. We add `n3`, transfer values to their new owners, and compare placement under `HASH_MOD` and `SLOTS`. In a separate history, only `n0` initially holds `k=original`; we pin `k` to `n2` and show that rebalance physically transfers the bytes to `n2`.

**Commands:** The numbered [Demo](#demo) gives the client commands and expected results.

**A mode combination that should fail, and the error Write or Read returns:** `KEY_RANGE + CLIENT_AWARE`, writing `hex:f0` through `n0`, returns `ok=False error='not owner' owner=n2`. A pin under `ITEM` separately returns `ok=False`.

## Tradeoffs

| Mode | Fault or change | What Write does | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| HASH_MOD | Add n3 to n0/n1/n2 | Recompute hash(key) modulo 4 and forward to that owner | After transfer, the new owner of key7 returns value7 | Simple computation, but about 3/4 of uniformly hashed keys change owner |
| KEY_RANGE | Write neighboring keys aa and ab | Route both first bytes, 97, to n1 in the three-node range map | n1 returns the corresponding values for aa and ab | Nearby keys stay together, but a popular range can overload one node |
| SLOTS | Add n3 | Use stable rendezvous placement; only keys for which n3 wins move | Unchanged owners keep their values; n3 returns the original bytes for transferred keys | Less movement, but each placement compares scores for all members |
| DIRECTORY | Pin k to n2, then add n3 | Use the directory pin before the default hash rule | After rebalance, n2 returns original and remains the owner after the join | Manual placement requires sharing and retaining directory entries |
| ITEM | Attempt to pin k | Reject the pin; use computed placement for subsequent writes | The computed owner returns k's value | We give up manual reassignment |

## Protocol notes

We order node ids by `(len(id), id)`, matching the starter. Our stable hash is the first eight bytes of SHA-256, interpreted as an unsigned big-endian integer. Every node uses that same rule; Python's randomized `hash()` is not used.

- `HASH_MOD`: `key → H(key) % N → ordered_members[index]`.
- `KEY_RANGE`: node index `i` begins at byte `floor(i*256/N)`. The owner is the highest index whose boundary is at most the first key byte; an empty key uses byte 0. With three nodes, the ranges begin at 0, 85, and 170.
- `SLOTS`: we choose the rendezvous variant of consistent placement used by the implementation reference. Each key is a stable placement item; we choose the node with the lowest `H(key + node_id_bytes)`, breaking ties by node order. Adding one member leaves all old scores unchanged. A key moves only when the new member has the winning score, about `1/(N+1)` of keys. This choice needs no separately mutable slot table.
- `DIRECTORY`: a stored pin wins; otherwise we use `HASH_MOD`. Membership updates do not erase pins.
- `ITEM`: use the computed hash owner and reject pin requests.

On a join, we share the new id **and its usable host/port**, then reevaluate local keys. For each new owner we send `Replicate(key, value, kind='STATE', source=...)`, preserving conflict metadata when present. We keep the old copy if transfer fails. Rebalance retries transfer; a changed ownership count is not evidence of successful delivery. A pin is shared with the nodes doing lookups. The demo explicitly installs the same pin on all three nodes.

## Demo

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

## What we are not building this week

We are not building automatic load measurement, a durable membership service, or safe concurrent membership reconfiguration. The demonstrated join is serialized, and all nodes eventually receive the same membership and directory entries.

## Git

The work is on `example01/partitioning`. Its pull request changes the claimed plugin, and the model group's lead merges it. The group's completed `DESIGN.md` belongs at repository root.
