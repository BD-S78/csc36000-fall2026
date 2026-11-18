# Design solution: request routing

Group: Reference B. This is the completed routing portion of the [model group design](GROUP_B_DESIGN.md).

## Roster

| Student name | CUNY alias | Plugin filename | Feature branch |
| --- | --- | --- | --- |
| Reference author 07 | example07 | request_routing.py | example07/request_routing |

## Platform reminder

Keys and values are bytes. With the [shared setup](SETUP.md), KEY_RANGE assigns `hex:f0` to `n2`; a request sent to `n0` therefore needs forwarding or rejection. An unspecified leader mode leaves this owner-based routing in control.

## Per owned plugin

**Plugin file:** `request_routing.py`.

**Modes we will implement:** `FORWARD`, `DIRECTORY_TIER`, and `CLIENT_AWARE`.

**One history we will demo:** Send `hex:f0=forwarded` through non-owner `n0` and read it on owner `n2`. Reject a different non-owner write under CLIENT_AWARE and show the owner has no value from that call. For DIRECTORY_TIER, cache `r → n1`, move its directory pin to `n2`, make the cached destination unreachable, and show one fresh lookup delivers `r=after` to `n2`.

**Commands:** See [Demo](#demo).

**A mode combination that should fail, and the error Write or Read returns:** `KEY_RANGE + CLIENT_AWARE` writing `hex:f1` through `n0` returns `ok=False error='not owner' owner=n2`. The call does not install the rejected value on `n2`.

## Tradeoffs

| Mode | Fault or change | What Write does | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| FORWARD | Client contacts n0 for n2's key | Forward with hop increased by one | n2 returns forwarded for hex:f0 | A simple client costs an extra network hop and needs loop protection |
| DIRECTORY_TIER | Cached r→n1 becomes stale after pinning r to n2 | Try the cached route, discard it on failure, refresh once, then send to n2 | n2 returns after for r | Directory availability and cache management add cost |
| CLIENT_AWARE | Client contacts n0 for n2's new key | Reject with not owner and the current owner id | n2 reports found=False for rejected hex:f1 | The client must select or retry the correct destination |

## Protocol notes

FORWARD uses the partitioning plugin's current owner. We copy the complete request, preserving key/value bytes, modes, session id, and idempotency key; only `hop` increases. Before forwarding again, `hop > 8` returns `hop limit`. A failed send returns `forward failed`, not a fabricated success.

DIRECTORY_TIER keeps a per-key owner cache. In this model the first two ordered members are directory contacts. A local directory contact can query the partitioning policy directly; a remote one supplies its existing key ownership through `Status.owners`, whose keys are hex encoded. For a new key without a directory entry we use the agreed partitioning rule. Failed or stale cached destinations are removed, a fresh lookup is made, and at most one retry is sent. The retry does not reset the hop count. An unavailable old destination therefore cannot trap a request in an unlimited loop.

CLIENT_AWARE returns the current owner in the Write response and makes no local installation on a non-owner. Existing local replicas can still serve ordinary reads according to the supporting read/repair policies; the rejection guarantee is about the rejected write's effect.

## Demo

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

## What we are not building this week

We are not building a separate directory server, a smart client library, or general automatic discovery. The existing membership, partitioning policy, Status RPC, and bounded retry supply this exercise's routing information.

## Git

The work is on `example07/request_routing`. The lead merges the reviewed plugin pull request, and the group keeps its completed design at root as `DESIGN.md`.
