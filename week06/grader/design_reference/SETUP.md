# Shared setup for the design solutions

[Solution index](README.md) · [Assignment](../../README.md)

## Platform assumptions


- Keys and values are bytes. `alpha` represents `b'alpha'`; `hex:f0` represents
  the single byte `0xf0`. Except for the assignment's explicit conflict examples,
  plugins must not assume values are JSON, numbers, or valid UTF-8 text.
- Start with `n0`, `n1`, and `n2` on ports 9600, 9601, and 9602. Compute thresholds
  from `len(node.nodes)`, so the same logic works with two, five, or more members.
- An **owner** is the node selected by partitioning. A **replica** is another
  node holding a copy. A **leader** controls which node may accept writes.
  These need not be the same node.
- A timeout means the caller did not get a successful answer in time. The
  operation may already have changed a store. A timeout is not a rollback.
- Pausing a process does not erase its memory. A stopped and restarted process
  loses this starter's in-memory state. Do not claim restart recovery from a
  demonstration that only pauses and resumes a process.
- Mode flags belong to each request. Repeat the relevant flags on writes,
  reads, and repair commands; do not assume a previous command configures them
  permanently for the cluster.

For examples using `KEY_RANGE`, use the reference partitioner's three ranges:
first byte 0–84 goes to `n0`, 85–169 to `n1`, and 170–255 to `n2`.
Thus `alpha` belongs to `n1`, and `hex:f0` belongs to `n2`.
The worked solutions use these boundaries for their supporting partitioner.

## Demo setup

Use the Python environment from the [testing guide](../README.md). The following
optional setup creates a separate practice copy with all reference plugins.
It leaves the instructor starter and your group submission unchanged.

From the **instructor repository root**, in a Bash terminal:

```bash
source .venv-week06/bin/activate
DESIGN_DEMO_DIR=$(mktemp -d "${TMPDIR:-/tmp}/week06-design.XXXXXX")
cp -R week06/platform "$DESIGN_DEMO_DIR/"
cp week06/cluster.json "$DESIGN_DEMO_DIR/"
cp week06/grader/reference/*.py "$DESIGN_DEMO_DIR/platform/plugins/"
printf 'Practice directory: %s\n' "$DESIGN_DEMO_DIR"
cd "$DESIGN_DEMO_DIR"
```

To try your own plugin, copy only that file over its matching file in the
practice directory before starting any nodes. Leave the supporting reference
plugins there. This is also how the automated grader isolates an individual role.

Open three node terminals. In each, activate the instructor's environment using
its absolute path and change to the printed practice directory. Then start
**one** of these commands in each terminal:

```bash
python -m platform.node --node-id n0 --port 9600 --config cluster.json
python -m platform.node --node-id n1 --port 9601 --config cluster.json
python -m platform.node --node-id n2 --port 9602 --config cluster.json
```

Keep the original terminal for client commands. Define these Bash helpers there:

```bash
# c 1 read alpha means: use the provided client against n1, port 9601.
c() {
    local demo_node="$1"
    shift
    python -m platform.client --addr "127.0.0.1:$((9600 + demo_node))" "$@"
}

# Split n0 from the pair n1/n2, blocking traffic in both directions.
split_n0() {
    c 0 fault --drop-to n1,n2
    c 1 fault --drop-to n0
    c 2 fault --drop-to n0
}

# Clear the faults on the original three nodes.
heal() {
    for demo_node in 0 1 2; do
        c "$demo_node" fault --pause off --isolate off --delay-ms 0
    done
}

c 0 health
c 1 health
c 2 health
```

Each health response should name the expected node and show `ok=True`.
`--drop-to` blocks the named node's **outgoing** peer calls; a real split needs
both directions blocked. `--isolate off` clears the drop list. An empty
`--drop-to` argument does not clear it in this client.

Start each independent demo with a **fresh cluster**: stop all three
node processes with Ctrl+C, then restart them with the commands above. This
clears previous values, leaders, run records, and membership changes. `heal`
clears faults but does not clear data. Finish a pause experiment promptly: the
starter simulates a pause with a bounded wait, not a permanently frozen process.

Read the `ok`, `error`, `found`, `value`, `owner`, `served_by`, and `acked_by`
fields that the client prints. The order of names in `acked_by` is not important.
Expected failures may print `ok=False` or a gRPC deadline exception. Run these
commands interactively so an expected failure does not stop the whole demo.

A successful read can involve forwarding or repair. To check that a node now
has a local copy, block its outgoing calls **after repair**, then read it again.
`Status.keys_per_node` describes ownership counts; it is not proof that bytes
were physically copied. Restore the fault afterward.

## Cleanup


Stop every node terminal with Ctrl+C, including `n3` if you started it. In the
original client terminal, which still has `DESIGN_DEMO_DIR` set, run:

```bash
cd /
if [ -n "${DESIGN_DEMO_DIR:-}" ]; then
    rm -r -- "$DESIGN_DEMO_DIR"
fi
unset DESIGN_DEMO_DIR
deactivate
```

This removes the temporary practice copy. The reusable Python environment stays
in the instructor repository for later test runs.
