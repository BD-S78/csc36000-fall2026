# Design solution: write completion

Group: Reference A. This is the completed write-completion portion of the [model group design](GROUP_A_DESIGN.md).

## Roster

| Student name | CUNY alias | Plugin filename | Feature branch |
| --- | --- | --- | --- |
| Reference author 03 | example03 | write_completion.py | example03/write_completion |

## Platform reminder

Values are opaque bytes. `N` is the full current membership, not the number of responding nodes. The [shared setup](SETUP.md) defines `c`, `heal`, and the three initial processes.

## Per owned plugin

**Plugin file:** `write_completion.py`.

**Modes we will implement:** `ACK_ONE`, `ACK_QUORUM`, and `ACK_ALL`.

**One history we will demo:** Initially all nodes store `alpha=seed`. We pause `n2`, write `alpha=later` on owner `n1` using ACK_ONE, then recover and repair `n2`. Its final local read returns `later`, even though it already had an older value. We also compare ALL and QUORUM with one unavailable member.

**Commands:** See [Demo](#demo).

**A mode combination that should fail, and the error Write or Read returns:** `STATE + ACK_ALL` with `n2` paused returns `ok=False error='ack timeout'`, or a deadline. `ACK_QUORUM` also fails if only one of the three members can acknowledge.

## Tradeoffs

| Mode | Fault or change | What Write does | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| ACK_ONE | n2 is paused while alpha changes from seed to later | Succeed after one distinct member accepts later | n1 returns later; n2 can retain seed until repair, then returns later | Fast completion, but copies can lag |
| ACK_QUORUM | One of three members is paused | Require 2 acknowledgements; n0/n1 are sufficient | n0/n1 have later; n2 may be stale until repair | More waiting than ONE; fewer than a majority cannot make progress |
| ACK_ALL | n2 is paused | Require all 3 acknowledgements and fail or time out without n2 | n1 may already return later despite the failure; after repair n2 returns later | Stronger successful completion condition, but one unavailable member prevents success |

## Protocol notes

We compute `W=1`, `W=N//2+1`, or `W=N`. In a five-node cluster QUORUM needs three acknowledgements; two reachable nodes are not a majority of five. We count each member once, including the local installation.

We ask the replication policy to install the local version, then send that version to peers. Unsuccessful deliveries are kept as pending work. ONE may finish before all deliveries; QUORUM and ALL finish successfully only after reaching their threshold. Exhausting the request's wait budget returns failure with the acknowledgements actually received.

Repair sends pending versions after recovery. Read repair compares versions, not just whether a key is present: `seed` must be replaced by `later`. For the demo, one owner orders a key's writes. Pending work retains the newest needed state, or the required ordered suffix for a log policy. We do not discard a log dependency merely because a later value exists.

A failed Write may have installed data locally or on a subset of replicas. We retain that data and repair it; we do not pretend an acknowledgement failure rolled back the operation. A successful quorum write alone also does not make every single-replica read current.

## Demo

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

## What we are not building this week

We are not promising linearizable reads from any arbitrary replica, disk durability, or automatic rollback of failed writes. This policy determines the acknowledgement condition and repair obligations.

## Git

The work is on `example03/write_completion`. The model group's lead reviews and merges the pull request; the group submits its completed root `DESIGN.md` and claimed plugins.
