# Design solution: session models

Group: Reference B. This is the completed session-model portion of the [model group design](GROUP_B_DESIGN.md).

## Roster

| Student name | CUNY alias | Plugin filename | Feature branch |
| --- | --- | --- | --- |
| Reference author 09 | example09 | session_models.py | example09/session_models |

## Platform reminder

Values are opaque bytes. A newer version is determined by an operation sequence, not by alphabetical or numeric comparison of its value. The [shared setup](SETUP.md) makes `n1` the owner of `alpha` under KEY_RANGE.

## Per owned plugin

**Plugin file:** `session_models.py`.

**Modes we will implement:** `READ_OWN_WRITES`, `MONOTONIC_READS`, and `NO_SESSION`.

**One history we will demo:** All nodes initially hold `alpha=old`. Owner `n1` accepts `alpha=one` for session `s1` while its outgoing replication paths are blocked. The same session reads through stale nodes `n0` and `n2`; successful strict-session reads return `one`. When a reader cannot contact the session's authority, it fails instead of returning `old` as a successful strict-session read.

**Commands:** See [Demo](#demo).

**A mode combination that should fail, and the error Write or Read returns:** `READ_OWN_WRITES + session_id=s1` on isolated stale `n0` fails with `stale read` or an authority-unavailable error/deadline. `CLIENT_AWARE` routing does not override the session guarantee and permit a stale success.

## Tradeoffs

| Mode | Fault or change | What Write does | What Read returns on which node | What we give up |
| --- | --- | --- | --- | --- |
| READ_OWN_WRITES | s1 moves from writer n1 to stale reader n0 | Record the confirmed per-key write version for s1 | A successful read through n0 returns one or a later version; inability to verify it causes failure | We may wait or fail even when a stale local copy exists |
| MONOTONIC_READS | s1 first sees one, then reads through stale n2 | Writes establish ordered versions; reads retain the highest version s1 has seen | The second successful read cannot return old; it returns one or later | Session history must remain authoritative when clients change nodes |
| NO_SESSION | Client reads a disconnected old replica | Add no session constraint | n0 may return old; ordinary repair can also produce a newer value when possible | No read-own-writes or monotonic-read guarantee |

## Protocol notes

We choose a conservative design: the key's owner is the session authority for that key, and strict-session reads are served through that owner. All writes in this history follow normal owner-based routing; membership/ownership stays fixed during the session. This gives one version sequence per key instead of trying to compare unrelated counters from different writers.

At the owner, we retain the installed value's sequence, the latest confirmed write sequence for each `(session_id, key)`, and the highest sequence returned to that session. READ_OWN_WRITES requires a returned sequence at least as large as the session's last confirmed write. MONOTONIC_READS requires a sequence at least as large as its previous successful read. The owner reads the value and its sequence together and updates the session's read floor before returning.

A request arriving at another node is forwarded to the authority with the same session id, modes, and an incremented hop. The authority enforces the rule even on a forwarded request. The proxy returns that response; it does not label an unverified local value as current. Because every strict read for that key visits the same authority, its recorded read floor follows the session across client entry nodes. The fixed Read response does not need an added version field for this chosen design: the authority performs the comparison before sending the bytes.

If the authority cannot be reached, we return a failure. We do not fall back to stale local data under a strict session mode. NO_SESSION bypasses this extra constraint and leaves ordinary read/repair behavior in charge. If the value changes from `zebra` at sequence 1 to `apple` at sequence 2, `apple` is newer; the bytes are never used as a version comparison.

This choice sacrifices availability and does not support arbitrary leaderless writes outside the authority or changing key ownership without transferring session state. Those would require a shared version/session protocol beyond this fixed-owner demonstration.

## Demo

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

## What we are not building this week

We are not building a global version order, migrating session authorities, or session recovery after process restart. The fixed-owner approach gives a complete rule for the assignment's cross-node pause/staleness history while keeping the provided RPC schema unchanged.

## Git

The work is on `example09/session_models`. The model group's lead reviews and merges its pull request; the shared completed design is root `DESIGN.md`.
