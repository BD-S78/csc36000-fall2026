# Design solution: leader replication

Group: Reference A. This is the completed leader-replication portion of the [model group design](GROUP_A_DESIGN.md).

## Roster

| Student name | CUNY alias | Plugin filename | Feature branch |
| --- | --- | --- | --- |
| Reference author 04 | example04 | leader_replication.py | example04/leader_replication |

## Platform reminder

Values are opaque bytes. The initial leader is `n0`. Ownership and leadership are different: `alpha` has KEY_RANGE owner `n1`, but a SINGLE_LEADER write is admitted by `n0`. See [SETUP.md](SETUP.md) for the processes and client helpers.

## Per owned plugin

**Plugin file:** `leader_replication.py`.

**Modes we will implement:** `SINGLE_LEADER`, `LEADERLESS`, and `MULTI_LEADER`.

**One history we will demo:** First a follower sends `alpha=before` to leader `n0`. We split `n0` from `n1/n2`. A SINGLE_LEADER write on `n1` then fails. Under LEADERLESS or MULTI_LEADER, `n0` accepts `alpha=L` and `n1` accepts `alpha=R`. Local reads return `L` on `n0` and `R` on `n1`; multileader copying also delivers `R` to reachable `n2`.

**Commands:** See [Demo](#demo).

**A mode combination that should fail, and the error Write or Read returns:** `SINGLE_LEADER + ACK_ONE` on follower `n1` after the split returns `ok=False error='not leader'`. Needing only one acknowledgement does not authorize the follower to become leader.

## Tradeoffs

| Mode | Fault or change | What Write does | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| SINGLE_LEADER | n1 loses contact with leader n0 | Forward while connected; reject when the leader cannot be reached | The rejected request does not change alpha to rejected on n1; existing before remains until another accepted update | One place orders writes, but isolated followers cannot keep writing |
| LEADERLESS | n0 and n1/n2 split | Accept L on n0 and R on n1 using ACK_ONE | During the split, n0 returns L and n1 returns R | More availability, but there is no single order for these concurrent values |
| MULTI_LEADER | The same split | Accept on either side and copy to other reachable eligible leaders | n0 returns L; n1 and, after delivery, n2 return R | Local progress requires extra copying and later conflict resolution |

## Protocol notes

For SINGLE_LEADER, we consult `node.leader` and the current election term before installing a value. A follower forwards the unchanged request to that leader, with `hop` increased by one. If the leader is unknown, unreachable, or no longer authorized, the follower returns `not leader`. Forwarding stops after 8 hops. The default when no leader mode is selected is normal owner-based routing, not an implicit SINGLE_LEADER policy.

For this model's MULTI_LEADER mode, every current member is eligible to accept a write. After accepting it, the node sends a `Replicate` message with the original bytes/version and any conflict metadata to every other reachable leader. We do not send another ordinary Write, which could start a forwarding or replication loop. Failed destinations remain eligible for later repair. LEADERLESS permits admission locally; replication and acknowledgement rules remain separate supporting policies.

Both split writes use ACK_ONE. With ACK_ALL, even an eligible leader cannot succeed without all members. After healing, the selected conflict policy decides whether `L` or `R` wins or whether values merge. Admission alone does not promise convergence.

## Demo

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

## What we are not building this week

We are not implementing full consensus or defining the conflict winner in this plugin. Leader election establishes authorization, and conflict resolution/repair handles divergent values after a split.

## Git

The work is on `example04/leader_replication`; the lead reviews and merges its pull request. The completed group design is committed at root as `DESIGN.md`.
