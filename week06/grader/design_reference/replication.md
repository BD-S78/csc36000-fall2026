# Design solution: replication

Group: Reference A. This is the completed replication portion of the [model group design](GROUP_A_DESIGN.md).

## Roster

| Student name | CUNY alias | Plugin filename | Feature branch |
| --- | --- | --- | --- |
| Reference author 02 | example02 | replication.py | example02/replication |

## Platform reminder

Values are opaque bytes. Our demo uses one ordered writer, `n1`, for `alpha`; copies go to `n0` and `n2`. [SETUP.md](SETUP.md) supplies the processes and the `c` client helper.

## Per owned plugin

**Plugin file:** `replication.py`.

**Modes we will implement:** `STATE`, `LOG`, and `LOG_WITH_SNAPSHOT`.

**One history we will demo:** Pause non-owner `n2`. On owner `n1`, write `alpha=one` and then `alpha=two` with `ACK_ONE`. After unpause and catch-up, an isolated read on `n2` returns `two`. A longer history finishes at `alpha=four` and exercises snapshot catch-up.

**Commands:** See the numbered [Demo](#demo).

**A mode combination that should fail, and the error Write or Read returns:** With `n2` paused, `LOG + ACK_ALL` cannot get three acknowledgements. Write returns an unsuccessful response such as `ack timeout`, or a deadline. Choosing log replication does not make an unavailable member acknowledge.

## Tradeoffs

| Mode | Fault or change | What Write does | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| STATE | n2 misses one and two | Send the latest key bytes with version information; ACK_ONE can finish locally | After repair, n2 returns two | Simple transfer, but a large value may be sent repeatedly and operation history is lost |
| LOG | n2 misses entries 0 and 1 | Retain ordered operations and send the missing suffix | After applying 0 then 1, n2 returns two | Extra log storage, gap handling, and duplicate handling |
| LOG_WITH_SNAPSHOT | n2 misses many entries | Send a state snapshot through index S, then entries greater than S | After repair, n2 returns four in the longer history | Shorter catch-up for a long backlog, but snapshots need a consistent boundary |

## Protocol notes

We assign increasing indexes at the owner. For the two-write history, entry 0 is `(alpha, one)` and entry 1 is `(alpha, two)`. Each peer has a confirmed applied position. Failed sends do not advance that position.

| Mode | Messages for these two writes |
| --- | --- |
| STATE | `Replicate(kind='STATE', key=alpha, value=two, index=1, source=n1)` is sufficient to transfer the current value; replaying one is unnecessary |
| LOG | Send `Replicate(kind='LOG', key=alpha, value=one, index=0, source=n1)`, then the matching request for two at index 1 |
| LOG_WITH_SNAPSHOT | Send `Replicate(kind='SNAPSHOT', snapshot_blob={alpha: two}, index=1, source=n1)` when the peer is far behind, then any entries after 1 |

The actual snapshot blob uses the starter's byte-safe store encoder. In this model, a backlog of at least four entries triggers a snapshot; smaller backlogs use the log. We capture the snapshot and its index together under the node lock. If a write of `three` at index 2 occurs after a snapshot through index 1, entry 2 is sent afterward. The receiver never treats that older snapshot as permission to erase the newer acknowledged write.

For LOG, the receiver remembers the next expected index, buffers gaps, and ignores already applied entries. For STATE, it refuses an older version over a newer version from the same writer. Snapshot installation establishes the included index, then buffered newer entries are applied. The response's `applied_index` acknowledges completed application, not merely receipt. This design's ordered stream has one writer; conflict handling for concurrent writers belongs to `conflicts.py`.

## Demo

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

## What we are not building this week

We are not implementing disk-backed logs, unbounded history retention, or a global order across concurrent leaders. State survives a pause; a restarted empty process needs a new catch-up, not a claim that memory was durable.

## Git

The work is on `example02/replication`, reviewed in a pull request and merged by the model group's lead. Only the claimed plugin is implemented; the completed group design is stored as root `DESIGN.md`.
