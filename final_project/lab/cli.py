"""One CLI for students: inspect one case, run it, or run its fault matrix."""
from __future__ import annotations

import argparse
from dataclasses import asdict, replace
from datetime import datetime, timezone
import importlib.util
import itertools
import json
import math
from pathlib import Path
import shlex
import subprocess
import sys
from typing import Sequence, cast
import uuid

from .catalog import CASES, DEFAULT_MODES, FAULTS, MITIGATIONS, canonical_fault, select_case
from .domain import FIXED_WORKLOAD_SEED, Fault, JSON, Record, Settings, Use
from .cli_help import ROOT_HELP, ROOT_EPILOG, RUN_HELP, MATRIX_HELP, experiment_epilog
from .engine import Experiment
from .investigate import observe, trace_report, slo, sample
from .reports import case_description, report_template, summary_markdown

ROOT = Path(__file__).resolve().parents[2]


def mode_choices() -> dict[str, tuple[str, ...]]:
    """Load the supplied constants by file, without importing package platform."""
    spec = importlib.util.spec_from_file_location("week06_lab_modes", ROOT / "week06" / "platform" / "modes.py")
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot find the storage and coordination mode definitions in week06/platform/modes.py.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return {name: cast(tuple[str, ...], getattr(module, name.upper())) for name in DEFAULT_MODES}


def seconds(value: str) -> float:
    factor = .001 if value.endswith("ms") else 1.0
    raw = value[:-2] if value.endswith("ms") else value[:-1] if value.endswith("s") else value
    try:
        result = float(raw) * factor
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Use seconds (5 or 5s) or milliseconds (500ms).") from exc
    if not math.isfinite(result) or result <= 0:
        raise argparse.ArgumentTypeError("Time must be finite and positive.")
    return result


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=ROOT_HELP, epilog=ROOT_EPILOG,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="list the seven use cases and the problem menu")
    describe = sub.add_parser("describe", help="read one case's story, request flow, and exact requirements")
    describe.add_argument("--use-case", required=True)
    describe.add_argument("--json", action="store_true", help="show configuration metadata instead of the student explanation")
    template = sub.add_parser("report-template", help="create an individual Markdown report skeleton")
    template.add_argument("--use-case", required=True)
    template.add_argument("--output", type=Path)
    compare = sub.add_parser("compare", help="show differences between two saved runs")
    compare.add_argument("left", type=Path)
    compare.add_argument("right", type=Path)
    observation = sub.add_parser("observe", help="query retained events, spans, or every offered submission")
    observation.add_argument("directory", type=Path)
    observation.add_argument("--signal", choices=("observations", "events", "spans"), default="observations")
    observation.add_argument("--where", action="append", default=[], help="repeat FIELD=VALUE or quote 'FIELD>NUMBER'")
    observation.add_argument("--group-by", action="append", default=[])
    observation.add_argument("--fields", action="store_true", help="discover fields before choosing a question")
    observation.add_argument("--limit", type=int, default=20)
    tracing = sub.add_parser("trace", help="follow a caller and its linked background operations")
    tracing.add_argument("directory", type=Path)
    selector = tracing.add_mutually_exclusive_group(required=True)
    selector.add_argument("--request")
    selector.add_argument("--submission", type=int)
    selector.add_argument("--trace-id")
    service = sub.add_parser("slo", help="evaluate an explicitly chosen user requirement from complete evidence")
    service.add_argument("directory", type=Path)
    service.add_argument("--within", type=seconds, required=True, help="user budget, independent of timeout flags")
    service.add_argument("--target", type=float, required=True, help="required percentage, 0..100")
    service.add_argument("--unit", choices=("submission", "request"), default="submission")
    service.add_argument("--measure", choices=("fresh", "response"), default="fresh")
    service.add_argument("--require", action="append", default=[], choices=("write-ack", "read-match", "transaction", "no-partial-effects", "single-charge", "archive", "notifications", "memory", "knowledge"))
    service.add_argument("--window", type=seconds, default=10.0)
    sampling = sub.add_parser("sample", help="optional offline sampling exercise; original evidence stays complete")
    sampling.add_argument("directory", type=Path)
    sampling.add_argument("--output", type=Path, required=True)
    sampling.add_argument("--rate", type=float, required=True)
    sampling.add_argument("--method", choices=("head", "tail"), default="head")
    choices = mode_choices()
    for command in ("run", "matrix"):
        run = sub.add_parser(
            command, help="run one configuration" if command == "run" else "run a batch of 16 fault experiments",
            description=RUN_HELP if command == "run" else MATRIX_HELP,
            epilog=experiment_epilog(command == "matrix"),
            formatter_class=argparse.RawDescriptionHelpFormatter,
            usage="%(prog)s --use-case CASE [options]" if command == "run" else
                  "%(prog)s --use-case CASE --problems A B C [options]",
        )
        fault_options = run.add_argument_group("Faults and recovery")
        protections = run.add_argument_group("Ordered protections and their settings")
        workload = run.add_argument_group("Workload, observation period, and capacity")
        messaging_options = run.add_argument_group("Messaging and streaming")
        week6_options = run.add_argument_group("Distributed storage and coordination")
        run.add_argument("--use-case", required=True, help="one number (1..7) or one name")
        run.add_argument("--output", type=Path, help="new directory; existing directories are never overwritten")
        for name, allowed in choices.items():
            values = (*allowed, "OWNER") if name == "leader_replication" else allowed
            week6_options.add_argument("--"+name.replace("_", "-"), choices=values, default=None,
                                       help="Read-consistency promises within a session; unrelated to an AI model"
                                       if name == "session_models" else None)
        # Keep the existing matrix validation/error for --fault, but do not
        # advertise an option that matrix deliberately refuses to execute.
        fault_options.add_argument("--fault", action="append", default=[], metavar="NAME@TIME",
                                   help=("start a problem, e.g. lost-reply@5s; repeat for up to three distinct faults; "
                                         "starts overlap until --recover-at; omit for a healthy baseline")
                                   if command == "run" else argparse.SUPPRESS)
        if command == "matrix":
            fault_options.add_argument("--problems", nargs=3, required=True, type=canonical_fault,
                                       choices=tuple(FAULTS), metavar=("A", "B", "C"),
                                       help="three different fault names without @TIME; generates all 16 schedules")
            fault_options.add_argument("--fault-spacing", type=seconds, default=5.0,
                                       help="gap between fault starts (default: 5s gives starts at 5s, 10s, 15s)")
        protections.add_argument("--mitigation", action="append", choices=MITIGATIONS, default=[], metavar="NAME",
                                 help="select a protection, not a fault; repeat in execution order, FIRST outermost; none enabled by default")
        # Accept the fixed value for compatibility with recorded commands.
        workload.add_argument("--seed", type=int, choices=(FIXED_WORKLOAD_SEED,),
                              default=FIXED_WORKLOAD_SEED, help=argparse.SUPPRESS)
        for name, default in (("requests",60), ("workers",4), ("runners",2),
                              ("runner-capacity",2), ("queue-limit",20), ("max-attempts",3),
                              ("breaker-threshold",2), ("partitions",3), ("consumers",2),
                              ("pending-limit",200), ("min-in-sync",2)):
            group = protections if name in ("max-attempts", "breaker-threshold") else workload
            capacity_help = {
                "requests": "number of simulated base requests for the ONE selected use case (default: 60; surges may add submissions)",
                "runners": "number of simulated AI workers (default: 2)",
                "runner-capacity": "concurrent computations per AI worker (default: 2)",
                "workers": "application admission capacity, separate from AI worker capacity (default: 4)",
            }
            group.add_argument("--"+name, type=int, default=default, help=capacity_help.get(name))
        for name, float_default in (("rate",3.0), ("rate-limit",5.0)):
            group = protections if name == "rate-limit" else workload
            group.add_argument("--"+name, type=float, default=float_default)
        for name, time_default in (("duration",40.0), ("recover-at",25.0), ("deadline",5.0),
                              ("attempt-timeout",1.0), ("breaker-cooldown",2.0),
                              ("window-size",10.0), ("window-advance",10.0),
                              ("allowed-lateness",5.0), ("retention",120.0)):
            time_help = {
                "duration": "stop observation at this simulated time; pending work remains pending (default: 40s; use the assigned case duration)",
                "recover-at": "remove ALL injected conditions together; data effects/backlogs may remain (default: 25s)",
                "deadline": "original-arrival budget used when --mitigation deadline is selected (default: 5s)",
                "attempt-timeout": "inner-operation budget used when --mitigation attempt-timeout is selected (default: 1s)",
                "breaker-cooldown": "wait before testing a failed worker again (default: 2s)",
            }
            group = (fault_options if name == "recover-at" else workload if name == "duration" else
                     protections if name in ("deadline", "attempt-timeout", "breaker-cooldown") else messaging_options)
            group.add_argument("--"+name, type=seconds, default=time_default, help=time_help.get(name))
        for name in ("jitter", "cancel-remote", "outbox", "inbox", "idempotent-consumers", "dead-letter", "compaction", "replay"):
            group = protections if name in ("jitter", "cancel-remote") else messaging_options
            group.add_argument("--"+name, choices=("on", "off"), default="off")
        protections.add_argument("--backoff", choices=("fixed", "exponential"), default="exponential")
        protections.add_argument("--retry-policy", choices=("transient", "all"), default="transient")
        protections.add_argument("--rate-policy", choices=("token-bucket", "leaky-bucket"), default="token-bucket")
        messaging_options.add_argument("--messaging-streaming", choices=("DIRECT", "QUEUE", "STREAM"), default="DIRECT",
                                       help="select transport; broker faults require QUEUE or STREAM (default: DIRECT)")
        messaging_options.add_argument("--messaging-use", choices=("requests", "events", "both"), default="events",
                         help="choose where the general messaging plugin is used")
        messaging_options.add_argument("--event-use", action="append", choices=("metrics", "memory", "usage", "archive", "notifications", "knowledge", "none"),
                         help="repeat to select independent event activities; defaults to metrics,memory,usage")
        messaging_options.add_argument("--event-key", choices=("conversation", "request"), default="conversation")
        messaging_options.add_argument("--time-basis", choices=("event", "append", "processing"), default="event")
        messaging_options.add_argument("--late-policy", choices=("drop", "revise"), default="revise")
        messaging_options.add_argument("--state-recovery", choices=("none", "changelog"), default="changelog")
        messaging_options.add_argument("--state-location", choices=("local", "external"), default="local")
        messaging_options.add_argument("--producer-acks", choices=("0", "1", "all"), default="all")
    return p


def configuration(args: argparse.Namespace) -> Settings:
    case = select_case(str(args.use_case))
    modes = {**DEFAULT_MODES, **case.defaults}
    for name in modes:
        value: str | None = getattr(args, name)
        if value is not None:
            modes[name] = "" if value == "OWNER" else value
    faults: list[Fault] = []
    for text in cast(list[str], args.fault):
        name, separator, at = text.partition("@")
        if not separator:
            raise ValueError("Fault must be a listed NAME@SECONDS; run list for names.")
        faults.append(Fault(canonical_fault(name), seconds(at)))
    if args.event_use and "none" in args.event_use and args.event_use != ["none"]:
        raise ValueError("Use --event-use none by itself, or select one or more activities.")
    # Explicitly enumerate shared fields; unknown CLI names cannot accidentally
    # become settings or silently bypass validation.
    result = Settings(
        case=case, modes=modes, requests=int(args.requests), rate=float(args.rate), seed=int(args.seed),
        duration=float(args.duration), recover_at=float(args.recover_at), faults=tuple(faults),
        mitigations=tuple(cast(list[str], args.mitigation)), workers=int(args.workers),
        runners=int(args.runners), runner_capacity=int(args.runner_capacity), rate_limit=float(args.rate_limit),
        queue_limit=int(args.queue_limit), deadline=float(args.deadline), attempt_timeout=float(args.attempt_timeout),
        max_attempts=int(args.max_attempts), backoff=str(args.backoff), jitter=args.jitter == "on",
        retry_policy=str(args.retry_policy), breaker_threshold=int(args.breaker_threshold),
        breaker_cooldown=float(args.breaker_cooldown), rate_policy=str(args.rate_policy),
        cancel_remote=args.cancel_remote == "on", messaging=str(args.messaging_streaming),
        messaging_use=str(args.messaging_use),
        event_uses=() if args.event_use == ["none"] else (tuple(cast(list[Use], args.event_use)) if args.event_use else ("metrics", "memory", "usage")),
        partitions=int(args.partitions), consumers=int(args.consumers), event_key=str(args.event_key),
        time_basis=str(args.time_basis), window_size=float(args.window_size), window_advance=float(args.window_advance),
        allowed_lateness=float(args.allowed_lateness), late_policy=str(args.late_policy),
        retention=float(args.retention), compaction=args.compaction == "on", outbox=args.outbox == "on",
        inbox=args.inbox == "on", idempotent_consumers=args.idempotent_consumers == "on",
        pending_limit=int(args.pending_limit), state_recovery=str(args.state_recovery),
        state_location=str(args.state_location), dead_letter=args.dead_letter == "on",
        producer_acks=str(args.producer_acks), min_in_sync=int(args.min_in_sync), replay=args.replay == "on",
    )
    validate(result)
    return result


def validate(s: Settings) -> None:
    if not 1 <= s.requests <= 500 or not math.isfinite(s.rate) or not .1 <= s.rate <= 100:
        raise ValueError("Use 1..500 requests and a finite rate of 0.1..100 per simulated second.")
    if not 1 <= s.duration <= 600 or not 0 < s.recover_at < s.duration:
        raise ValueError("Duration must be 1..600 seconds; recovery must be before the end.")
    if (s.requests-1)/s.rate >= s.duration:
        raise ValueError("The base workload must fit inside duration; increase duration/rate or reduce requests.")
    if any(not 0 < f.at < s.recover_at for f in s.faults):
        raise ValueError("Each problem must start after zero and before recovery.")
    if len({f.name for f in s.faults}) != len(s.faults) or len(s.faults) > 3:
        raise ValueError("Select at most three distinct problems per run.")
    if len(set(s.mitigations)) != len(s.mitigations):
        raise ValueError("List each mitigation once; repeated options are the ordered chain, not duplicates.")
    if len(set(s.event_uses)) != len(s.event_uses):
        raise ValueError("Select each event activity once.")
    if not all(1 <= n <= 32 for n in (s.workers, s.runners, s.runner_capacity, s.partitions, s.consumers)):
        raise ValueError("Worker, runner, capacity, partition, and consumer counts must be 1..32.")
    if not 1 <= s.max_attempts <= 10 or not 1 <= s.breaker_threshold <= 20:
        raise ValueError("Use 1..10 attempts and breaker threshold 1..20.")
    if not 0 <= s.queue_limit <= 500 or not 1 <= s.pending_limit <= 2000:
        raise ValueError("Use queue limit 0..500 and pending allowance 1..2000.")
    if not math.isfinite(s.rate_limit) or not 1 <= s.rate_limit <= 1000:
        raise ValueError("Rate limit must be finite and between 1 and 1000.")
    if not 0 < s.window_advance <= s.window_size <= 600 or s.window_size/s.window_advance > 100:
        raise ValueError("Window advance must be positive, no larger than size, with at most 100 overlapping windows.")
    if s.min_in_sync not in (1,2,3):
        raise ValueError("The simulated broker has three copies; min-in-sync must be 1, 2, or 3.")
    if s.messaging == "QUEUE" and s.messaging_use in ("events", "both") and len(s.event_uses) > 1:
        raise ValueError("QUEUE shares work for one event activity. Select one --event-use, or use STREAM for independent readers.")
    if s.messaging == "DIRECT" and (s.outbox or s.replay or s.compaction):
        raise ValueError("Outbox/replay/compaction need a messaging transport; use QUEUE or STREAM.")
    if s.replay and s.messaging != "STREAM":
        raise ValueError("Replay needs STREAM; processed queue messages are not retained.")
    if s.compaction and (s.messaging != "STREAM" or s.messaging_use != "events"):
        raise ValueError("Compaction is for STREAM event views; it cannot discard queued requests to AI workers.")


def schedules(problems: Sequence[str], spacing: float) -> list[tuple[Fault, ...]]:
    problems = tuple(canonical_fault(name) for name in problems)
    if len(problems) != 3 or len(set(problems)) != 3:
        raise ValueError("A matrix requires exactly three different problems.")
    result: list[tuple[Fault, ...]] = [()]
    for length in (1,2,3):
        for permutation in itertools.permutations(problems, length):
            result.append(tuple(Fault(name, spacing*(i+1)) for i,name in enumerate(permutation)))
    return result


def default_output(case_number: int) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return ROOT / "final_project" / "evidence" / f"case-{case_number}-{stamp}-{uuid.uuid4().hex[:6]}"


def execute(settings: Settings, output: Path, command: str) -> Record:
    validate(settings)
    output.mkdir(parents=True, exist_ok=False)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=False)
    config = asdict(settings)
    # HEAD describes this checkout, including a student's group repository;
    # it does not establish that the working tree has no uncommitted changes.
    repository_commit = commit.stdout.strip()
    config["repository_commit"] = repository_commit
    config["instructor_commit"] = repository_commit  # Compatibility with existing evidence readers.
    config["command"] = command
    (output / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    try:
        summary = Experiment(settings, output).run()
    except BaseException as exc:
        (output / "ERROR.txt").write_text(str(exc)+"\n", encoding="utf-8")
        raise
    (output / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    (output / "summary.md").write_text(summary_markdown(summary), encoding="utf-8")
    counts = cast(Record, summary["counts"])
    print(f"Case {settings.case.number}: completed={counts.get('completed',0)}, degraded={counts.get('degraded',0)}, "
          f"pending={summary['pending_requests']}; evidence: {output}", flush=True)
    return summary


def main(argv: Sequence[str] | None = None) -> int:
    p = parser()
    args = p.parse_args(argv)
    try:
        if args.command == "observe":
            if not 1 <= args.limit <= 10000:
                raise ValueError("Use limit 1..10000.")
            print(json.dumps(observe(args.directory, args.signal, args.where, args.group_by, args.fields, args.limit), indent=2))
        elif args.command == "trace":
            print(trace_report(args.directory, args.request, args.submission, args.trace_id), end="")
        elif args.command == "slo":
            if not math.isfinite(args.target) or not 0 <= args.target <= 100:
                raise ValueError("SLO target must be a finite percentage from 0 to 100.")
            print(json.dumps(slo(args.directory, args.within, args.target, args.unit, args.measure, args.require, args.window), indent=2))
        elif args.command == "sample":
            print(json.dumps(sample(args.directory, args.output, args.rate, args.method), indent=2))
        elif args.command == "list":
            print("Each case is a DISTRIBUTED AI service workflow across separate request handlers,\n"
                  "AI workers, storage nodes, and message readers, simulated on one machine.\n"
                  "Plugins control how these participants communicate and share work and data.\n")
            for case in CASES:
                print(f"{case.number}. {case.title} ({case.slug})\n   {case.situation}\n   Ask: {case.question}")
            print("\nRead a full story and its requirements: python final_project/distributed_ai_lab.py describe --use-case 2")
            print("\nProblems:")
            for name, explanation in FAULTS.items():
                print(f"  {explanation}\n    Command option: --fault {name}@5s")
        elif args.command in ("describe", "report-template"):
            case = select_case(str(args.use_case))
            if args.command == "describe":
                if args.json:
                    print(json.dumps(asdict(case), indent=2))
                else:
                    print(case_description(case), end="")
            else:
                output = cast(Path | None, args.output) or Path(f"use_case_{case.number}.md")
                with output.open("x", encoding="utf-8") as file:
                    file.write(report_template(case))
                print(output)
        elif args.command == "compare":
            left = cast(Record, json.loads((args.left / "summary.json").read_text()))
            right = cast(Record, json.loads((args.right / "summary.json").read_text()))
            if left["case"] != right["case"]:
                raise ValueError("Compare configurations of the same use case.")
            for field in ("counts", "latency", "pending_requests", "mitigation_order", "fault_order", "messaging"):
                print(f"{field}\n  left:  {left[field]}\n  right: {right[field]}")
            for label, directory in (("left", args.left), ("right", args.right)):
                configuration_data = cast(Record, json.loads((directory / "config.json").read_text()))
                print(f"{label} settings: {json.dumps(configuration_data, sort_keys=True)}")
        else:
            settings = configuration(args)
            output = cast(Path | None, args.output) or default_output(settings.case.number)
            command = shlex.join([sys.executable, "final_project/distributed_ai_lab.py", *(argv if argv is not None else sys.argv[1:])])
            if args.command == "run":
                execute(settings, output, command)
            else:
                if args.fault:
                    raise ValueError("matrix uses --problems instead of --fault.")
                plans = schedules(cast(list[str], args.problems), float(args.fault_spacing))
                if 3 * float(args.fault_spacing) >= settings.recover_at:
                    raise ValueError("All three starts must be before recovery; reduce fault-spacing.")
                if output.exists():
                    raise FileExistsError(f"Output already exists: {output}")
                output.mkdir(parents=True)
                results: list[JSON] = []
                for index, plan in enumerate(plans):
                    name = "baseline" if not plan else "-then-".join(f.name for f in plan)
                    directory = output / f"{index:02}-{name}"
                    result = execute(replace(settings, faults=plan), directory, command)
                    results.append({"directory": directory.name, "counts": result["counts"],
                                    "pending_requests": result["pending_requests"],
                                    "fault_order": result["fault_order"]})
                (output / "matrix.json").write_text(json.dumps(results, indent=2)+"\n", encoding="utf-8")
                print(f"Saved all {len(results)} schedules to {output}")
        return 0
    except (ValueError, OSError, RuntimeError, argparse.ArgumentTypeError) as exc:
        print(f"Lab: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
