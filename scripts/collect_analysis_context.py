#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SECTION_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
ID_PATTERNS = {
    "requirements": re.compile(r"\b(?:FR|NFR|SC)-\d+\b"),
    "tasks": re.compile(r"\bT\d{2,4}\b"),
    "user_stories": re.compile(r"\bUS\d+(?:-S\d+)?\b"),
}
CANONICAL_STAGE_CHOICES = (
    "pre-spec",
    "post-spec",
    "post-plan",
    "post-tasks",
    "implementation-readiness",
    "implementation-review",
)
STAGE_ALIASES = {
    "post-spec / pre-plan": "post-spec",
    "post-plan / pre-tasks": "post-plan",
    "post-tasks / pre-implementation": "post-tasks",
}
STAGE_HELP_TEXT = (
    "Stage hint. Use auto to infer from available artifacts. "
    "Canonical values: pre-spec, post-spec, post-plan, post-tasks, "
    "implementation-readiness, implementation-review. "
    "Accepted aliases: post-spec / pre-plan, post-plan / pre-tasks, "
    "post-tasks / pre-implementation."
)
WORKFLOW_SIGNALS = {
    "specify": [".specify", "specs"],
    "agent_os": ["agent-os"],
    "bmad": ["bmad"],
}
CODE_EXTENSIONS = {".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", ".java"}
MARKDOWN_EXTENSIONS = {".md", ".yaml", ".yml"}
TEST_NAME_MARKERS = (".test.", "_test.", ".spec.")
VALIDATION_DOC_NAMES = {"spec.md", "plan.md", "tasks.md", "research.md", "data-model.md", "quickstart.md"}
IGNORED_DIRS = {".git", "node_modules", ".venv", "__pycache__"}
CANDIDATE_LIMIT = 20
STAGE_REQUIREMENTS = {
    "pre-spec": [
        "governance docs",
        "user request or brief",
        "nearby code or docs when current behavior matters",
    ],
    "post-spec": [
        "governance docs",
        "brief",
        "spec",
        "relevant current code when the spec may conflict with reality",
    ],
    "post-plan": [
        "governance docs",
        "spec",
        "plan",
        "relevant interfaces or code touched by the plan",
    ],
    "post-tasks": [
        "governance docs",
        "spec",
        "plan",
        "tasks",
        "contracts or code when tasks depend on existing interfaces",
    ],
    "implementation-readiness": [
        "governance docs",
        "full planning artifact set",
        "relevant code, contracts, and tests",
        "validation or deployment docs the plan depends on",
    ],
    "implementation-review": [
        "governance docs",
        "approved artifacts",
        "code",
        "tests",
        "docs or contracts the implementation claims to satisfy",
    ],
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Collect structural context for intent-guard: workflow signals, artifact inventory, "
            "section headings, identifier extraction, and basic stage hints."
        ),
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--repo", default=".", help="Path inside the target repository or analysis directory.")
    parser.add_argument(
        "--scope",
        default=None,
        help="Optional file or directory to focus on (feature dir, spec file, planning doc, etc.).",
    )
    parser.add_argument(
        "--stage",
        default="auto",
        help=STAGE_HELP_TEXT,
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of text.")
    return parser.parse_args()


def try_find_git_root(start: Path) -> Path | None:
    cwd = start if start.is_dir() else start.parent
    result = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=cwd,
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        return None
    return Path(result.stdout.strip()).resolve()


def resolve_scope(base_path: Path, raw_scope: str | None) -> Path | None:
    if raw_scope is None:
        return None
    scope = Path(raw_scope)
    if not scope.is_absolute():
        scope = (base_path / scope).resolve()
    else:
        scope = scope.resolve()
    if not scope.exists():
        raise RuntimeError(f"Scope does not exist: {scope}")
    return scope


def resolve_analysis_context(repo_arg: str, raw_scope: str | None) -> tuple[Path, Path | None, Path | None, str]:
    repo_path = Path(repo_arg).resolve()
    scope = resolve_scope(repo_path, raw_scope)

    if scope is not None:
        scope_repo_root = try_find_git_root(scope)
        if scope_repo_root is not None:
            return scope_repo_root, scope_repo_root, scope, "git-repo"
        standalone_root = scope if scope.is_dir() else scope.parent
        return standalone_root, None, scope, "standalone"

    repo_root = try_find_git_root(repo_path)
    if repo_root is not None:
        return repo_root, repo_root, None, "git-repo"

    standalone_root = repo_path if repo_path.is_dir() else repo_path.parent
    return standalone_root, None, None, "standalone"


def detect_workflow_signals(analysis_root: Path) -> dict[str, bool]:
    detected: dict[str, bool] = {}
    for key, paths in WORKFLOW_SIGNALS.items():
        detected[key] = any((analysis_root / path).exists() for path in paths)
    return detected


def list_top_level_signals(analysis_root: Path) -> dict[str, bool]:
    return {
        "constitution": any(
            path.exists()
            for path in (
                analysis_root / ".specify" / "memory" / "constitution.md",
                analysis_root / "constitution.md",
                analysis_root / "CONSTITUTION.md",
            )
        ),
        "agents": (analysis_root / "AGENTS.md").exists(),
        "readme": (analysis_root / "README.md").exists(),
        "docs": (analysis_root / "docs").exists(),
        "tests": any(
            (analysis_root / name).exists()
            for name in ("tests", "apps/backend/tests", "apps/frontend/src/test")
        ),
    }


def existing_governance_files(analysis_root: Path) -> list[Path]:
    candidates = []
    for rel in (
        ".specify/memory/constitution.md",
        "constitution.md",
        "CONSTITUTION.md",
        "AGENTS.md",
        "README.md",
        "docs/README.md",
    ):
        path = analysis_root / rel
        if path.exists():
            candidates.append(path)
    return candidates


def walk_files(base: Path) -> list[Path]:
    results: list[Path] = []
    for root, dirs, files in os.walk(base):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_DIRS)
        for file_name in sorted(files):
            results.append(Path(root) / file_name)
    return results


def collect_markdown_inventory(base: Path) -> list[Path]:
    return [path for path in walk_files(base) if path.suffix.lower() in MARKDOWN_EXTENSIONS]


def collect_candidate_files(scope: Path | None, predicate, limit: int = CANDIDATE_LIMIT) -> list[Path]:
    if scope is None:
        return []

    search_roots: list[Path]
    if scope.is_dir():
        search_roots = [scope]
    else:
        search_roots = [scope.parent]
        if is_artifact_file(scope) and scope.parent.parent != scope.parent:
            search_roots.append(scope.parent.parent)
    candidates: list[Path] = []
    seen: set[Path] = set()

    if scope.is_file() and predicate(scope):
        candidates.append(scope)
        seen.add(scope)

    for search_root in search_roots:
        for path in walk_files(search_root):
            if path in seen:
                continue
            if predicate(path):
                candidates.append(path)
                seen.add(path)
            if len(candidates) >= limit:
                break
        if len(candidates) >= limit:
            break
    return candidates[:limit]


def choose_focus_files(analysis_root: Path, scope: Path | None) -> list[Path]:
    if scope is None:
        candidates = []
        for rel in (
            "AGENTS.md",
            ".specify/memory/constitution.md",
            "README.md",
            "docs/README.md",
        ):
            path = analysis_root / rel
            if path.exists():
                candidates.append(path)
        return candidates

    if scope.is_file():
        sibling_dir = scope.parent
        siblings = [scope]
        for name in ("spec.md", "plan.md", "tasks.md", "research.md", "data-model.md", "quickstart.md"):
            candidate = sibling_dir / name
            if candidate.exists() and candidate not in siblings:
                siblings.append(candidate)
        return siblings

    candidates = []
    for name in ("spec.md", "plan.md", "tasks.md", "research.md", "data-model.md", "quickstart.md"):
        candidate = scope / name
        if candidate.exists():
            candidates.append(candidate)
    if not candidates:
        candidates = collect_markdown_inventory(scope)[:20]
    return candidates


def normalize_requested_stage(raw_stage: str) -> tuple[str, str | None]:
    lowered = raw_stage.strip().lower()
    if lowered == "auto":
        return "auto", None
    if lowered in CANONICAL_STAGE_CHOICES:
        return lowered, None
    if lowered in STAGE_ALIASES:
        return STAGE_ALIASES[lowered], raw_stage.strip()
    allowed = ["auto", *CANONICAL_STAGE_CHOICES, *STAGE_ALIASES]
    allowed_values = ", ".join(allowed)
    raise RuntimeError(f"Unknown stage `{raw_stage}`. Use one of: {allowed_values}.")


def infer_stage(
    scope: Path | None,
    focus_files: list[Path],
    requested_stage: str,
    requested_stage_alias: str | None,
) -> tuple[str, str]:
    if requested_stage != "auto":
        if requested_stage_alias is not None:
            return (
                requested_stage,
                f"Stage was provided explicitly as `{requested_stage_alias}` and normalized to `{requested_stage}`.",
            )
        return requested_stage, "Stage was provided explicitly."

    names = {path.name for path in focus_files}
    if scope is not None and scope.is_dir():
        if {"spec.md", "plan.md", "tasks.md"}.issubset(names):
            return (
                "implementation-readiness",
                "Scope is a feature directory with spec, plan, and tasks artifacts present.",
            )
        if "tasks.md" in names:
            return "post-tasks", "Scope is a directory with tasks artifacts present."
        if "plan.md" in names:
            return "post-plan", "Scope is a directory with plan artifacts present."
        if "spec.md" in names:
            return "post-spec", "Scope is a directory with spec artifacts present."
    if "tasks.md" in names:
        return "post-tasks", "Tasks artifact is in focus."
    if "plan.md" in names:
        return "post-plan", "Plan artifact is in focus."
    if "spec.md" in names:
        return "post-spec", "Spec artifact is in focus."
    if scope is not None and scope.is_file():
        lower_name = scope.name.lower()
        if "feature-brief" in lower_name or lower_name.endswith("brief.md"):
            return "pre-spec", "Scoped file looks like a brief or analysis artifact."
        if "analysis" in lower_name:
            return "pre-spec", "Scoped file looks like an analysis artifact."
        if scope.suffix.lower() in CODE_EXTENSIONS:
            return "implementation-review", "Scoped file is source code."
        if scope.suffix.lower() in MARKDOWN_EXTENSIONS:
            return "pre-spec", "Scoped file is a standalone Markdown artifact without formal planning siblings."
    return "pre-spec", "No later-stage artifact pattern was detected."


def extract_sections_and_ids(path: Path) -> dict[str, object]:
    try:
        content = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        content = path.read_text(errors="replace")

    sections = []
    for line in content.splitlines():
        match = SECTION_RE.match(line)
        if match:
            sections.append(match.group(2).strip())

    found_ids: dict[str, list[str]] = {}
    for key, pattern in ID_PATTERNS.items():
        matches = sorted(set(pattern.findall(content)))
        if matches:
            found_ids[key] = matches

    return {
        "path": str(path),
        "sections": sections,
        "ids": found_ids,
    }


def detect_structural_gaps(stage: str, focus_files: list[Path]) -> list[str]:
    names = {path.name for path in focus_files}
    gaps: list[str] = []
    if stage in {"post-spec", "post-plan", "post-tasks", "implementation-readiness"} and "spec.md" not in names:
        gaps.append("Expected a spec artifact for this stage but did not find `spec.md` in the focus set.")
    if stage in {"post-plan", "post-tasks", "implementation-readiness"} and "plan.md" not in names:
        gaps.append("Expected a plan artifact for this stage but did not find `plan.md` in the focus set.")
    if stage in {"post-tasks", "implementation-readiness"} and "tasks.md" not in names:
        gaps.append("Expected a task artifact for this stage but did not find `tasks.md` in the focus set.")
    return gaps


def is_code_file(path: Path) -> bool:
    return path.suffix.lower() in CODE_EXTENSIONS and not is_test_file(path)


def is_test_file(path: Path) -> bool:
    normalized = Path(str(path).lower())
    if any(part in {"test", "tests"} for part in normalized.parts):
        return True
    name = normalized.name
    return name.startswith("test_") or any(marker in name for marker in TEST_NAME_MARKERS)


def is_validation_context_file(path: Path) -> bool:
    return path.name.lower() in VALIDATION_DOC_NAMES


def is_artifact_file(path: Path) -> bool:
    return path.suffix.lower() in MARKDOWN_EXTENSIONS and not is_test_file(path)


def build_recommended_reads(
    analysis_root: Path,
    focus_files: list[Path],
    candidate_artifact_files: list[Path],
    candidate_validation_files: list[Path],
    candidate_code_files: list[Path],
    candidate_test_files: list[Path],
    stage: str,
) -> list[Path]:
    seen: set[Path] = set()
    ordered: list[Path] = []

    groups: list[list[Path]] = [existing_governance_files(analysis_root), focus_files, candidate_artifact_files]
    if stage in {"post-spec", "post-plan", "post-tasks", "implementation-readiness"}:
        groups.append(candidate_validation_files)
    if stage in {"pre-spec", "post-spec", "post-plan", "post-tasks", "implementation-readiness", "implementation-review"}:
        groups.append(candidate_code_files)
    if stage in {"implementation-readiness", "implementation-review"}:
        groups.append(candidate_test_files)

    for group in groups:
        for path in group:
            if path not in seen:
                ordered.append(path)
                seen.add(path)
    return ordered


def detect_coverage_gaps(
    analysis_root: Path,
    stage: str,
    focus_files: list[Path],
    candidate_artifact_files: list[Path],
    candidate_code_files: list[Path],
    candidate_test_files: list[Path],
    candidate_validation_files: list[Path],
    recommended_reads: list[Path],
) -> list[str]:
    gaps = detect_structural_gaps(stage, focus_files)
    governance_files = existing_governance_files(analysis_root)
    governance_set = set(governance_files)
    focus_set = set(focus_files)
    names = {path.name for path in focus_files}
    if governance_files and governance_set.isdisjoint(focus_set):
        gaps.append(
            "No governance doc is in the focus set yet. Read the recommended governance files before concluding."
        )

    has_code = any(is_code_file(path) for path in focus_files) or bool(candidate_code_files)
    has_tests = any(is_test_file(path) for path in focus_files) or bool(candidate_test_files)
    has_artifact_docs = any(is_artifact_file(path) for path in focus_files) or bool(candidate_artifact_files)
    if stage in {"post-plan", "post-tasks"} and not has_code:
        gaps.append(
            "No relevant code or interface file is in scope yet. Inspect it if the plan depends on existing behavior."
        )
    if stage == "implementation-readiness" and not has_code:
        gaps.append(
            "Implementation-readiness usually needs relevant code or contracts in scope. None were found yet."
        )
    if stage == "implementation-review":
        if not has_code:
            gaps.append("Implementation-review expects code in scope.")
        if not has_tests:
            gaps.append("Implementation-review expects tests in scope, or an explicit note that no tests exist.")
        if not has_artifact_docs:
            gaps.append(
                "Implementation-review expects an approved artifact or supporting doc in scope."
            )
    if stage == "pre-spec" and not names and not candidate_code_files and not candidate_artifact_files:
        gaps.append("No scoped artifact, brief, or nearby implementation surface is in scope yet.")
    if not recommended_reads:
        gaps.append("No recommended reads were found for this scope.")
    return gaps


def build_payload(
    analysis_root: Path,
    repo_root: Path | None,
    analysis_mode: str,
    scope: Path | None,
    stage: str,
) -> dict[str, object]:
    focus_files = choose_focus_files(analysis_root, scope)
    candidate_artifact_files = collect_candidate_files(scope, is_artifact_file)
    candidate_code_files = collect_candidate_files(scope, is_code_file)
    candidate_test_files = collect_candidate_files(scope, is_test_file)
    candidate_validation_files = collect_candidate_files(scope, is_validation_context_file)
    normalized_stage, stage_alias = normalize_requested_stage(stage)
    resolved_stage, stage_rationale = infer_stage(scope, focus_files, normalized_stage, stage_alias)
    recommended_reads = build_recommended_reads(
        analysis_root,
        focus_files,
        candidate_artifact_files,
        candidate_validation_files,
        candidate_code_files,
        candidate_test_files,
        resolved_stage,
    )
    payload = {
        "analysis_root": str(analysis_root),
        "analysis_mode": analysis_mode,
        "repo_root": str(repo_root) if repo_root is not None else None,
        "scope": str(scope) if scope is not None else None,
        "stage": resolved_stage,
        "stage_rationale": stage_rationale,
        "workflow_signals": detect_workflow_signals(analysis_root),
        "top_level_signals": list_top_level_signals(analysis_root),
        "focus_files": [str(path) for path in focus_files],
        "required_surfaces": STAGE_REQUIREMENTS.get(resolved_stage, []),
        "test_files": [str(path) for path in focus_files if is_test_file(path)],
        "artifact_files": [str(path) for path in focus_files if is_artifact_file(path)],
        "validation_context_files": [str(path) for path in focus_files if is_validation_context_file(path)],
        "candidate_artifact_files": [str(path) for path in candidate_artifact_files],
        "candidate_code_files": [str(path) for path in candidate_code_files],
        "candidate_test_files": [str(path) for path in candidate_test_files],
        "candidate_validation_files": [str(path) for path in candidate_validation_files],
        "recommended_reads": [str(path) for path in recommended_reads],
        "artifacts": [extract_sections_and_ids(path) for path in focus_files],
        "structural_gaps": detect_structural_gaps(resolved_stage, focus_files),
        "coverage_gaps": detect_coverage_gaps(
            analysis_root,
            resolved_stage,
            focus_files,
            candidate_artifact_files,
            candidate_code_files,
            candidate_test_files,
            candidate_validation_files,
            recommended_reads,
        ),
    }
    return payload


def render_text(payload: dict[str, object]) -> str:
    lines: list[str] = []
    lines.append("Intent Guard Context")
    lines.append(f"Analysis root: {payload['analysis_root']}")
    lines.append(f"Analysis mode: {payload['analysis_mode']}")
    if payload["repo_root"]:
        lines.append(f"Repo root: {payload['repo_root']}")
    lines.append(f"Scope: {payload['scope'] or '(repo-level)'}")
    lines.append(f"Stage: {payload['stage']}")
    lines.append(f"Stage rationale: {payload['stage_rationale']}")
    lines.append("")
    lines.append("Required surfaces:")
    for item in payload["required_surfaces"]:
        lines.append(f"- {item}")
    lines.append("")
    lines.append("Workflow signals:")
    for key, value in payload["workflow_signals"].items():
        lines.append(f"- {key}: {'yes' if value else 'no'}")
    lines.append("")
    lines.append("Focus files:")
    for path in payload["focus_files"]:
        lines.append(f"- {path}")
    lines.append("")
    lines.append("Recommended reads:")
    for path in payload["recommended_reads"]:
        lines.append(f"- {path}")
    if payload["candidate_artifact_files"]:
        lines.append("")
        lines.append("Candidate artifact files:")
        for path in payload["candidate_artifact_files"]:
            lines.append(f"- {path}")
    if payload["candidate_validation_files"]:
        lines.append("")
        lines.append("Candidate validation files:")
        for path in payload["candidate_validation_files"]:
            lines.append(f"- {path}")
    if payload["candidate_code_files"]:
        lines.append("")
        lines.append("Candidate code files:")
        for path in payload["candidate_code_files"]:
            lines.append(f"- {path}")
    if payload["candidate_test_files"]:
        lines.append("")
        lines.append("Candidate test files:")
        for path in payload["candidate_test_files"]:
            lines.append(f"- {path}")
    if payload["test_files"]:
        lines.append("")
        lines.append("Test files in focus:")
        for path in payload["test_files"]:
            lines.append(f"- {path}")
    if payload["artifact_files"]:
        lines.append("")
        lines.append("Artifact files in focus:")
        for path in payload["artifact_files"]:
            lines.append(f"- {path}")
    if payload["validation_context_files"]:
        lines.append("")
        lines.append("Validation docs in focus:")
        for path in payload["validation_context_files"]:
            lines.append(f"- {path}")
    if payload["structural_gaps"]:
        lines.append("")
        lines.append("Structural gaps:")
        for gap in payload["structural_gaps"]:
            lines.append(f"- {gap}")
    if payload["coverage_gaps"]:
        lines.append("")
        lines.append("Coverage gaps:")
        for gap in payload["coverage_gaps"]:
            lines.append(f"- {gap}")
    if payload["artifacts"]:
        lines.append("")
        lines.append("Artifact summaries:")
        for artifact in payload["artifacts"]:
            sections = artifact["sections"][:8]
            lines.append(f"- {artifact['path']}")
            if sections:
                lines.append(f"  sections: {', '.join(sections)}")
            ids = artifact["ids"]
            if ids:
                id_parts = []
                for key, values in ids.items():
                    preview = ", ".join(values[:8])
                    suffix = " ..." if len(values) > 8 else ""
                    id_parts.append(f"{key}: {preview}{suffix}")
                lines.append(f"  ids: {' | '.join(id_parts)}")
    return "\n".join(lines)


def main() -> int:
    args = parse_args()
    try:
        analysis_root, repo_root, scope, analysis_mode = resolve_analysis_context(args.repo, args.scope)
        payload = build_payload(analysis_root, repo_root, analysis_mode, scope, args.stage)
    except Exception as exc:  # noqa: BLE001
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        print(render_text(payload))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
