# Week 06 design assignment solutions

This directory contains **completed model answers** for the design-document
assignment in [week06/README.md](../../README.md). It is the design counterpart
to the individual implementation solutions in [grader/reference](../reference/).
Each plugin has its own Markdown solution, with explicit design choices and
filled-in answers to the [design template](../../DESIGN_TEMPLATE.md).

| Claimed plugin | Design solution | Implementation example |
| --- | --- | --- |
| partitioning.py | [partitioning.md](partitioning.md) | [partitioning.py](../reference/partitioning.py) |
| replication.py | [replication.md](replication.md) | [replication.py](../reference/replication.py) |
| write_completion.py | [write_completion.md](write_completion.md) | [write_completion.py](../reference/write_completion.py) |
| leader_replication.py | [leader_replication.md](leader_replication.md) | [leader_replication.py](../reference/leader_replication.py) |
| conflicts.py | [conflicts.md](conflicts.md) | [conflicts.py](../reference/conflicts.py) |
| processing_guarantees.py | [processing_guarantees.md](processing_guarantees.md) | [processing_guarantees.py](../reference/processing_guarantees.py) |
| request_routing.py | [request_routing.md](request_routing.md) | [request_routing.py](../reference/request_routing.py) |
| leader_election.py | [leader_election.md](leader_election.md) | [leader_election.py](../reference/leader_election.py) |
| session_models.py | [session_models.md](session_models.md) | [session_models.py](../reference/session_models.py) |
| atomic_commit.py | [atomic_commit.md](atomic_commit.md) | [atomic_commit.py](../reference/atomic_commit.py) |

## Complete group submissions

These two completed examples show how five individual contributions form the
group's root `DESIGN.md`, following the assignment template's section order:

- [Group A: completed DESIGN.md](GROUP_A_DESIGN.md): partitioning, replication,
  write completion, leader replication, and conflicts.
- [Group B: completed DESIGN.md](GROUP_B_DESIGN.md): processing guarantees,
  request routing, leader election, session models, and atomic commit.

The reference authors and aliases are fictional teaching examples. Each group
has five distinct claims; a real group includes only its own members and claims.
The individual files are the completed role portions of these group examples.
All substantive design sections are included in the complete group documents,
not left as prompts or links to answers elsewhere.

## What each solution contains

- A filled roster entry and the claimed file/modes.
- A specific history with named nodes, exact keys and values, and expected
  successful or unsuccessful requests.
- A completed tradeoff row for every selected mode.
- Concrete protocol choices, including the additional notes required for
  partitioning, replication, conflicts, processing, election, and transactions.
- A numbered demo using the supplied node/client, with expected read values,
  errors, recovery behavior, and a failing mode combination.
- The scope of the design and the feature-branch/pull-request workflow.

For example, the partitioning solution chooses a specific stable hash and
rendezvous placement; the session solution chooses an owner-based authority
and explains its availability cost. These are worked answers. Other designs
can also satisfy the assignment if their behavior and tradeoffs are justified.

## Running the demonstrations

Start with [SETUP.md](SETUP.md). It gives the three node processes, a short
`c` helper that invokes the provided client, fault controls, an optional isolated
practice copy, and cleanup instructions. Then follow the numbered demo in the
selected solution. The [testing guide](../README.md) separately explains how
to run the automated checks against a student's implementation.

The listed results are **expected outcomes of the designs**, not transcripts
of newly executed tests. The solutions choose particular policies and failure
assumptions; the small Python reference files need not implement every detail
of those choices. In particular, the existing Ring implementation selects the
highest reachable id, while the assignment and design solution use the failed
leader's successor. The model answers also make the requirements for session
authority, uncertain exactly-once effects, and transaction recovery explicit.
The implementation examples and tests were not changed as part of adding these
design solutions.

## Using the solutions with a submission

The submitted group file is still **`DESIGN.md` at the group repository root**.
Its roster, selected modes, protocol, commands, and limitations should describe
the group's actual work. The design receives a separate grade out of 20; the
implementation receives a grade out of 50. These solutions do not add new
submission requirements or grading weights.
