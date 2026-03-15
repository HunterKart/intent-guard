#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

ISSUE_HEADER_RE = re.compile(r"^###\s+(?P<issue_id>[A-Z]{2,}-\d+)\s+-\s+(?P<title>.+?)\s*$")
FIELD_RE = re.compile(r"^-\s+(?P<field>[A-Za-z ]+):\s*(?P<value>.*)\s*$")
PATH_SPLIT_RE = re.compile(r"\s*,\s*")
ACTIVE_STATUSES = {"open"}
SETTLED_STATUSES = {"accepted-default", "resolved", "deferred", "wont-fix"}
ALLOWED_STATUSES = ACTIVE_STATUSES | SETTLED_STATUSES
ALLOWED_VERIFICATION_STATES = {"pending", "verified"}
ALLOWED_FIELDS = {
    "severity",
    "status",
    "recommended_option",
    "chosen_option",
    "decision_note",
    "verification_state",
    "verification_note",
    "scope",
    "last_reviewed",
}
ALWAYS_REQUIRED_FIELDS = {
    "severity",
    "status",
    "recommended_option",
    "scope",
    "last_reviewed",
}
SETTLED_REQUIRED_FIELDS = {
    "chosen_option",
    "decision_note",
    "verification_state",
    "verification_note",
}


class FindingsFormatError(ValueError):
    pass


@dataclass
class Finding:
    issue_id: str
    title: str
    severity: str = ""
    status: str = ""
    recommended_option: str = ""
    chosen_option: str = ""
    decision_note: str = ""
    verification_state: str = ""
    verification_note: str = ""
    scope: list[str] | None = None
    last_reviewed: str = ""

    def normalized_scope(self) -> list[str]:
        return self.scope or []

    def is_settled(self) -> bool:
        return self.status in SETTLED_STATUSES

    def is_verified(self) -> bool:
        return self.verification_state == "verified"


def with_comparison_note(finding: Finding, note: str) -> dict[str, object]:
    entry = asdict(finding)
    entry["comparison_note"] = note
    return entry


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Compare prior and current Intent Guard findings to support focused reruns "
            "without re-litigating already settled issues."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--repo", default=".", help="Repository root used for scope normalization.")
    parser.add_argument("--prior-file", required=True, help="Path to the prior findings Markdown file.")
    parser.add_argument("--current-file", help="Optional path to the current findings Markdown file.")
    parser.add_argument(
        "--scope",
        action="append",
        default=[],
        help="Optional file or directory scope for narrowing the comparison. Repeat as needed.",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of text.")
    return parser.parse_args()


def normalize_path(repo_root: Path, value: str) -> str:
    raw = Path(value.strip())
    if not raw:
        return ""
    resolved = raw if raw.is_absolute() else (repo_root / raw).resolve()
    try:
        return str(resolved.relative_to(repo_root))
    except ValueError:
        return str(resolved)


def fail_for(path: Path, line_no: int, message: str) -> FindingsFormatError:
    return FindingsFormatError(f"{path}:{line_no}: {message}")


def validate_finding(path: Path, line_no: int, finding: Finding) -> None:
    missing_fields: list[str] = []
    for field_name in sorted(ALWAYS_REQUIRED_FIELDS):
        value = getattr(finding, field_name)
        if field_name == "scope":
            if not value:
                missing_fields.append("Scope")
        elif not value:
            missing_fields.append(field_name.replace("_", " ").title())

    if missing_fields:
        joined = ", ".join(missing_fields)
        raise fail_for(path, line_no, f"{finding.issue_id} is missing required field(s): {joined}.")

    if finding.status not in ALLOWED_STATUSES:
        allowed = ", ".join(sorted(ALLOWED_STATUSES))
        raise fail_for(
            path,
            line_no,
            f"{finding.issue_id} has invalid Status `{finding.status}`. Allowed values: {allowed}.",
        )

    if finding.verification_state and finding.verification_state not in ALLOWED_VERIFICATION_STATES:
        allowed = ", ".join(sorted(ALLOWED_VERIFICATION_STATES))
        raise fail_for(
            path,
            line_no,
            f"{finding.issue_id} has invalid Verification State `{finding.verification_state}`. "
            f"Allowed values: {allowed}.",
        )

    if finding.verification_note and not finding.verification_state:
        raise fail_for(
            path,
            line_no,
            f"{finding.issue_id} cannot set Verification Note without Verification State.",
        )

    if not finding.is_settled():
        return

    missing_settled_fields: list[str] = []
    for field_name in sorted(SETTLED_REQUIRED_FIELDS):
        if not getattr(finding, field_name):
            missing_settled_fields.append(field_name.replace("_", " ").title())
    if missing_settled_fields:
        joined = ", ".join(missing_settled_fields)
        raise fail_for(
            path,
            line_no,
            f"{finding.issue_id} is settled but missing durable decision field(s): {joined}.",
        )


def parse_findings(path: Path, repo_root: Path) -> dict[str, Finding]:
    findings: dict[str, Finding] = {}
    current: Finding | None = None
    current_line_no = 0
    seen_fields: set[str] = set()

    def finalize_current() -> None:
        nonlocal current, current_line_no, seen_fields
        if current is None:
            return
        validate_finding(path, current_line_no, current)
        findings[current.issue_id] = current
        current = None
        current_line_no = 0
        seen_fields = set()

    for line_no, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue

        if line.startswith("###"):
            header_match = ISSUE_HEADER_RE.match(line)
            if not header_match:
                raise fail_for(path, line_no, "Malformed issue header. Use `### IG-001 - Title`.")
            finalize_current()
            issue_id = header_match.group("issue_id")
            if issue_id in findings:
                raise fail_for(path, line_no, f"Duplicate issue ID `{issue_id}`.")
            current = Finding(
                issue_id=issue_id,
                title=header_match.group("title").strip(),
                scope=[],
            )
            current_line_no = line_no
            seen_fields = set()
            continue

        if current is None:
            continue

        field_match = FIELD_RE.match(line)
        if not field_match:
            raise fail_for(path, line_no, f"Unexpected content inside {current.issue_id}: `{line}`.")

        field = field_match.group("field").strip().lower().replace(" ", "_")
        if field not in ALLOWED_FIELDS:
            allowed = ", ".join(sorted(name.replace("_", " ") for name in ALLOWED_FIELDS))
            raise fail_for(
                path,
                line_no,
                f"{current.issue_id} uses unknown field `{field_match.group('field').strip()}`. "
                f"Allowed fields: {allowed}.",
            )
        if field in seen_fields:
            raise fail_for(path, line_no, f"{current.issue_id} repeats field `{field_match.group('field').strip()}`.")

        value = field_match.group("value").strip()
        seen_fields.add(field)
        if field == "severity":
            current.severity = value
        elif field == "status":
            current.status = value
        elif field == "recommended_option":
            current.recommended_option = value
        elif field == "chosen_option":
            current.chosen_option = value
        elif field == "decision_note":
            current.decision_note = value
        elif field == "verification_state":
            current.verification_state = value
        elif field == "verification_note":
            current.verification_note = value
        elif field == "scope":
            scopes = [item for item in PATH_SPLIT_RE.split(value) if item]
            current.scope = [normalize_path(repo_root, item) for item in scopes]
        elif field == "last_reviewed":
            current.last_reviewed = value

    finalize_current()
    return findings


def normalize_scope_inputs(repo_root: Path, scopes: list[str]) -> list[str]:
    return [normalize_path(repo_root, item) for item in scopes if item.strip()]


def scope_matches(finding: Finding, requested_scope: list[str]) -> bool:
    if not requested_scope:
        return True
    finding_scopes = finding.normalized_scope()
    if not finding_scopes:
        return True
    for requested in requested_scope:
        requested_path = Path(requested)
        for item in finding_scopes:
            item_path = Path(item)
            if item == requested:
                return True
            if requested_path in item_path.parents or item_path in requested_path.parents:
                return True
    return False


def classify(
    prior: dict[str, Finding],
    current: dict[str, Finding] | None,
    requested_scope: list[str],
) -> dict[str, list[dict[str, object]]]:
    filtered_prior = {key: item for key, item in prior.items() if scope_matches(item, requested_scope)}
    filtered_current = (
        {key: item for key, item in current.items() if scope_matches(item, requested_scope)}
        if current is not None
        else {}
    )

    result: dict[str, list[dict[str, object]]] = {
        "still_open": [],
        "new_issues": [],
        "reopened_issues": [],
        "pending_verification": [],
        "resolved_or_accepted": [],
        "unchanged_settled": [],
    }

    for issue_id, finding in filtered_prior.items():
        entry = asdict(finding)
        current_item = filtered_current.get(issue_id)
        if current_item is None:
            if current is None:
                if finding.status in ACTIVE_STATUSES:
                    result["still_open"].append(entry)
                elif finding.is_settled() and not finding.is_verified():
                    result["pending_verification"].append(
                        with_comparison_note(finding, "settled but not yet verified")
                    )
                else:
                    result["resolved_or_accepted"].append(entry)
            else:
                if finding.status in ACTIVE_STATUSES:
                    result["still_open"].append(
                        with_comparison_note(finding, "missing from current report")
                    )
                elif finding.is_settled() and not finding.is_verified():
                    result["pending_verification"].append(
                        with_comparison_note(finding, "needs targeted verification rerun")
                    )
                else:
                    result["unchanged_settled"].append(entry)
            continue

        if finding.is_settled() and finding.is_verified() and current_item.status in ACTIVE_STATUSES:
            result["reopened_issues"].append(asdict(current_item))
        elif current_item.is_settled() and not current_item.is_verified():
            result["pending_verification"].append(
                with_comparison_note(current_item, "settled but not yet verified")
            )
        elif current_item.is_settled():
            result["resolved_or_accepted"].append(asdict(current_item))
        elif finding.is_settled():
            result["reopened_issues"].append(asdict(current_item))
        else:
            result["still_open"].append(asdict(current_item))

    for issue_id, finding in filtered_current.items():
        if issue_id not in filtered_prior:
            result["new_issues"].append(asdict(finding))

    for key in result:
        result[key].sort(key=lambda item: item["issue_id"])
    return result


def render_text(
    summary: dict[str, list[dict[str, object]]],
    repo_root: Path,
    prior_file: Path,
    current_file: Path | None,
    requested_scope: list[str],
) -> str:
    lines = [
        "Intent Guard Findings Comparison",
        f"Repo root: {repo_root}",
        f"Prior file: {prior_file}",
        f"Current file: {current_file or '(none)'}",
        f"Scope: {', '.join(requested_scope) if requested_scope else '(all prior findings)'}",
        "",
    ]
    labels = {
        "still_open": "Still open",
        "new_issues": "New issues",
        "reopened_issues": "Re-opened issues",
        "pending_verification": "Pending verification",
        "resolved_or_accepted": "Resolved or accepted",
        "unchanged_settled": "Unchanged settled issues",
    }
    visible_keys = ("still_open", "new_issues", "reopened_issues", "pending_verification")
    for key in visible_keys:
        label = labels[key]
        lines.append(f"{label}:")
        items = summary[key]
        if not items:
            lines.append("- none")
            lines.append("")
            continue
        for item in items:
            status = item.get("status") or "open"
            note = item.get("comparison_note")
            suffix = f" ({note})" if note else ""
            lines.append(f"- {item['issue_id']} [{status}] {item['title']}{suffix}")
        lines.append("")
    if not any(summary[key] for key in visible_keys):
        lines.append("No material changes detected:")
        lines.append("- yes")
    else:
        lines.append("No material changes detected:")
        lines.append("- no")
    lines.append("")
    settled_count = len(summary["resolved_or_accepted"]) + len(summary["unchanged_settled"])
    lines.append(f"Settled issues suppressed: {settled_count}")
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    args = parse_args()
    repo_root = Path(args.repo).resolve()
    prior_file = Path(args.prior_file).resolve()
    current_file = Path(args.current_file).resolve() if args.current_file else None
    if not prior_file.exists():
        raise SystemExit(f"Prior findings file does not exist: {prior_file}")
    if current_file is not None and not current_file.exists():
        raise SystemExit(f"Current findings file does not exist: {current_file}")

    try:
        requested_scope = normalize_scope_inputs(repo_root, args.scope)
        prior = parse_findings(prior_file, repo_root)
        current = parse_findings(current_file, repo_root) if current_file else None
        summary = classify(prior, current, requested_scope)
    except FindingsFormatError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    payload = {
        "repo_root": str(repo_root),
        "prior_file": str(prior_file),
        "current_file": str(current_file) if current_file else None,
        "scope": requested_scope,
        "summary": summary,
    }
    if args.json:
        json.dump(payload, sys.stdout, indent=2)
        sys.stdout.write("\n")
    else:
        sys.stdout.write(render_text(summary, repo_root, prior_file, current_file, requested_scope))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
