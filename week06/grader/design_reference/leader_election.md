# Design solution: leader election

Group: Reference B. This is the completed election portion of the [model group design](GROUP_B_DESIGN.md).

## Roster

| Student name | CUNY alias | Plugin filename | Feature branch |
| --- | --- | --- | --- |
| Reference author 08 | example08 | leader_election.py | example08/leader_election |

## Platform reminder

Values are opaque bytes. Initially `n0` is leader. Membership is ordered consistently, and the majority is `len(node.nodes)//2+1`. [SETUP.md](SETUP.md) defines `c`, `split_n0`, and `heal`.

## Per owned plugin

**Plugin file:** `leader_election.py`.

**Modes we will implement:** `BULLY`, `RING`, and `RAFT_STYLE`.

**One history we will demo:** Bully elects the highest remaining reachable id after the current highest-id leader fails. Ring elects the reachable successor of failed initial leader `n0`, namely `n1`. In a split between `n0` and `n1/n2`, Bully can elect on both sides, while Raft-style denies the one-member side and permits the two-member side.

**Commands:** See [Demo](#demo).

**A mode combination that should fail, and the error Write or Read returns:** After the split, `RAFT_STYLE + SINGLE_LEADER + ACK_ONE` on minority node `n0` cannot authorize `alpha=minority`. Write returns an unsuccessful response such as `not leader`; one available acknowledgement does not replace a majority election.

## Tradeoffs

| Mode | Fault or change | What election and Write do | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| BULLY | Highest leader n2 fails | Highest remaining reachable id n1 takes over; each side of a split can also elect | Seeded alpha=seed remains seed; after split writes, n0 can have L while n1 has R | Simple priority, but separate components can have different leaders |
| RING | Initial leader n0 fails | Select the next reachable id after n0, which is n1; authorized writes use it | Election alone leaves alpha=seed unchanged on surviving nodes | Requires a shared ring order and failure detection; it does not enforce majority agreement |
| RAFT_STYLE | Split n0 from n1/n2 | n0 cannot elect or accept new leader-authorized writes; n1/n2 can elect with two votes | n0 may read old seed, but cannot claim a successful new minority value | Minority write availability is sacrificed for a majority requirement |

## Protocol notes

We use one deterministic node ordering and probe candidates with bounded peer RPCs. `node.reachable()` excludes configured drops but does not by itself prove a process is alive. A paused or stopped candidate that fails to answer the probe is not counted as an active winner.

For BULLY, the initiator contacts higher ids. A responding higher candidate takes over; if none responds, the initiator announces itself to reachable members. With `n2` stopped, `n1` wins. With a network split, highest ids can win independently in each component.

For RING, we implement the assignment's successor rule: walk the ordered membership starting immediately after the failed leader, wrapping around and skipping members that do not answer. With initial leader `n0` unavailable and `n1/n2` alive, `n1` wins. We announce that winner around the reachable ring. This is not a highest-id election under another name.

For RAFT_STYLE, a candidate raises its term, votes for itself, and sends `Elect(candidate=id, term=t, modes=...)`. A voter stores its term and its vote for that term; it grants at most one candidate per term, allowing repeat requests from that same candidate. Older-term requests are refused. A candidate becomes leader only with `N//2+1` distinct votes from current membership. A higher term invalidates an older cached leader. The minority records no usable leader, and the SINGLE_LEADER admission policy must refuse a write when there is no current authorization; falling back to an old/default leader would violate the design.

Elections select authority; they do not copy or commit a log. A seeded value stays unchanged simply because an election occurred. Replication and write completion remain responsible for moving bytes and acknowledgements.

## Demo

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

## What we are not building this week

We are not building full Raft log replication, durable vote recovery, or automatic membership-change consensus. Terms and votes are in memory for the stated pause/split histories. The design still requires minority write refusal; an election response alone is not enough.

## Git

The work is on `example08/leader_election`. The lead reviews and merges the pull request, with the completed group design at root as `DESIGN.md`.
