"""Plain-English evidence summaries and an individual Markdown report template."""
from __future__ import annotations

from pathlib import Path

from .domain import Case, Record


def case_description(case: Case) -> str:
    """Display the student's full case file, regardless of the working directory."""
    case_file = Path(__file__).resolve().parents[1] / "use_cases" / f"use_case_{case.number}.md"
    description = case_file.read_text(encoding="utf-8").rstrip()
    return (description + "\n\nAlso follow the shared experiment rules, resource limits, and permitted"
            " problems in final_project/README.md. All measured times are simulated.\n")


def report_template(case: Case) -> str:
    """Fill the shared, human-readable report template with the student's case."""
    path = Path(__file__).resolve().parents[1] / "REPORT_TEMPLATE.md"
    template = path.read_text(encoding="utf-8")
    return (template.replace("{{CASE_NUMBER}}", str(case.number))
            .replace("{{CASE_TITLE}}", case.title))


def summary_markdown(summary: Record) -> str:
    return "\n".join([
        f"# Experiment: {summary['title']}",
        "",
        "This is a deterministic classroom simulation using the supplied storage and coordination plugins.",
        "Times and capacity are simulated, not measurements of a production AI service.",
        "",
        f"- Use case: {summary['case']}",
        f"- Protection order: {summary['mitigation_order']}",
        f"- Fault order: {summary['fault_order']}",
        f"- Requests still pending at the stopping point: {summary['pending_requests']}",
        "",
        "Inspect summary.json for counts and state, requests.jsonl for caller outcomes,",
        "events.jsonl for contextual events, spans.jsonl for timed operations and links,",
        "observations.jsonl for all offered work, and state.sqlite3 for application state.",
        "In config.json, repository_commit is the HEAD of the checkout used for this run.",
        "It may be the group repository's commit, and it does not record uncommitted changes.",
        "Compare the saved settings and results with your predictions and case requirements.",
        "A timed-out caller does not prove that remote work or a storage change did not occur.",
        "",
        "Acks and mode names inherit the teaching implementation's limitations.",
        "Report observed mismatches and partial transactions rather than claiming guarantees from a flag.",
        "",
    ])
