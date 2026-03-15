from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
COMPARE_SCRIPT = SKILL_ROOT / "scripts" / "compare_findings_state.py"
COLLECT_SCRIPT = SKILL_ROOT / "scripts" / "collect_analysis_context.py"
BEHAVIOR_FIXTURES = SKILL_ROOT / "tests" / "behavior_contract_cases.json"


def load_behavior_fixtures() -> list[dict[str, object]]:
    payload = json.loads(BEHAVIOR_FIXTURES.read_text(encoding="utf-8"))
    return payload["first_pass_scenarios"]


def evaluate_first_pass_contract(case: dict[str, object]) -> dict[str, object]:
    findings: list[str] = []
    plausible_risks: list[str] = []
    suppressed: list[str] = []

    for candidate in case["candidates"]:
        candidate_id = candidate["id"]
        evidence = candidate.get("evidence", False)
        material = candidate.get("material", False)
        stage_fit = candidate.get("stage_fit", True)
        root_cause = candidate.get("root_cause", False)
        practical_value = candidate.get("practical_value", False)
        duplicate = candidate.get("duplicate", False)
        already_handled = candidate.get("already_handled", False)
        settled_verified = candidate.get("settled_verified", False)
        speculative = candidate.get("speculative", False)
        blocks_confidence = candidate.get("blocks_confidence", False)

        if duplicate or already_handled or settled_verified or not stage_fit:
            suppressed.append(candidate_id)
            continue

        if speculative and not evidence:
            suppressed.append(candidate_id)
            continue

        if evidence and material and root_cause and practical_value:
            findings.append(candidate_id)
            continue

        if blocks_confidence and material:
            plausible_risks.append(candidate_id)
            continue

        suppressed.append(candidate_id)

    no_material_issues = not findings and not plausible_risks
    next_step = "stop" if no_material_issues else "decision_needed" if findings else "open_question"

    return {
        "findings": findings,
        "plausible_risks": plausible_risks,
        "suppressed": suppressed,
        "no_material_issues": no_material_issues,
        "next_step": next_step,
        "ask_decision": bool(findings),
        "allow_clarification_by_default": False,
        "allow_resolution_by_default": False,
        "require_findings_file_by_default": False,
    }


class IntentGuardScriptTests(unittest.TestCase):
    def init_repo(self, repo_root: Path) -> None:
        subprocess.run(["git", "init", "-q"], cwd=repo_root, check=True)
        (repo_root / "README.md").write_text("# Temp Repo\n", encoding="utf-8")

    def run_compare(self, repo_root: Path, prior_file: Path, current_file: Path | None = None) -> subprocess.CompletedProcess[str]:
        command = [
            sys.executable,
            str(COMPARE_SCRIPT),
            "--repo",
            str(repo_root),
            "--prior-file",
            str(prior_file),
        ]
        if current_file is not None:
            command.extend(["--current-file", str(current_file)])
        command.append("--json")
        return subprocess.run(command, text=True, capture_output=True, check=False)

    def run_collect(
        self,
        repo_root: Path,
        stage: str,
        scope: Path | None = None,
    ) -> subprocess.CompletedProcess[str]:
        command = [
            sys.executable,
            str(COLLECT_SCRIPT),
            "--repo",
            str(repo_root),
            "--stage",
            stage,
            "--json",
        ]
        if scope is not None:
            command.extend(["--scope", str(scope)])
        return subprocess.run(command, text=True, capture_output=True, check=False)

    def run_compare_text(self, repo_root: Path, prior_file: Path, current_file: Path | None = None) -> subprocess.CompletedProcess[str]:
        command = [
            sys.executable,
            str(COMPARE_SCRIPT),
            "--repo",
            str(repo_root),
            "--prior-file",
            str(prior_file),
        ]
        if current_file is not None:
            command.extend(["--current-file", str(current_file)])
        return subprocess.run(command, text=True, capture_output=True, check=False)

    def test_duplicate_issue_ids_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo_root = Path(tmp_dir)
            self.init_repo(repo_root)
            prior_file = repo_root / "prior.md"
            prior_file.write_text(
                textwrap.dedent(
                    """
                    # Intent Guard Findings

                    ### IG-001 - First title
                    - Severity: High
                    - Status: open
                    - Recommended Option: 1
                    - Scope: docs/a.md
                    - Last Reviewed: 2026-03-14

                    ### IG-001 - Second title
                    - Severity: Medium
                    - Status: open
                    - Recommended Option: 2
                    - Scope: docs/b.md
                    - Last Reviewed: 2026-03-14
                    """
                ).strip()
                + "\n",
                encoding="utf-8",
            )

            result = self.run_compare(repo_root, prior_file)

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Duplicate issue ID `IG-001`", result.stderr)

    def test_invalid_status_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo_root = Path(tmp_dir)
            self.init_repo(repo_root)
            prior_file = repo_root / "prior.md"
            prior_file.write_text(
                textwrap.dedent(
                    """
                    # Intent Guard Findings

                    ### IG-002 - Invalid status
                    - Severity: High
                    - Status: done
                    - Recommended Option: 1
                    - Scope: docs/a.md
                    - Last Reviewed: 2026-03-14
                    """
                ).strip()
                + "\n",
                encoding="utf-8",
            )

            result = self.run_compare(repo_root, prior_file)

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("IG-002 has invalid Status `done`", result.stderr)

    def test_invalid_verification_state_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo_root = Path(tmp_dir)
            self.init_repo(repo_root)
            prior_file = repo_root / "prior.md"
            prior_file.write_text(
                textwrap.dedent(
                    """
                    # Intent Guard Findings

                    ### IG-003 - Invalid verification state
                    - Severity: Medium
                    - Status: resolved
                    - Recommended Option: 2
                    - Chosen Option: 2
                    - Decision Note: Updated the brief.
                    - Verification State: complete
                    - Verification Note: Verified in rerun.
                    - Scope: docs/a.md
                    - Last Reviewed: 2026-03-14
                    """
                ).strip()
                + "\n",
                encoding="utf-8",
            )

            result = self.run_compare(repo_root, prior_file)

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("IG-003 has invalid Verification State `complete`", result.stderr)

    def test_settled_finding_missing_durable_fields_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo_root = Path(tmp_dir)
            self.init_repo(repo_root)
            prior_file = repo_root / "prior.md"
            prior_file.write_text(
                textwrap.dedent(
                    """
                    # Intent Guard Findings

                    ### IG-004 - Missing durable fields
                    - Severity: High
                    - Status: accepted-default
                    - Recommended Option: 1
                    - Scope: docs/a.md
                    - Last Reviewed: 2026-03-14
                    """
                ).strip()
                + "\n",
                encoding="utf-8",
            )

            result = self.run_compare(repo_root, prior_file)

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("IG-004 is settled but missing durable decision field(s)", result.stderr)

    def test_open_finding_can_omit_optional_decision_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo_root = Path(tmp_dir)
            self.init_repo(repo_root)
            prior_file = repo_root / "prior.md"
            prior_file.write_text(
                textwrap.dedent(
                    """
                    # Intent Guard Findings

                    ### IG-005 - Open finding
                    - Severity: Medium
                    - Status: open
                    - Recommended Option: 3
                    - Scope: docs/a.md
                    - Last Reviewed: 2026-03-14
                    """
                ).strip()
                + "\n",
                encoding="utf-8",
            )

            result = self.run_compare(repo_root, prior_file)

            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["summary"]["still_open"][0]["issue_id"], "IG-005")

    def test_collect_accepts_alias_stage_and_normalizes_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo_root = Path(tmp_dir)
            self.init_repo(repo_root)

            result = self.run_collect(repo_root, "post-plan / pre-tasks")

            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["stage"], "post-plan")
            self.assertIn("normalized to `post-plan`", payload["stage_rationale"])

    def test_collect_accepts_canonical_stage(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo_root = Path(tmp_dir)
            self.init_repo(repo_root)

            result = self.run_collect(repo_root, "post-plan")

            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["stage"], "post-plan")
            self.assertEqual(payload["stage_rationale"], "Stage was provided explicitly.")

    def test_collect_rejects_unknown_stage(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo_root = Path(tmp_dir)
            self.init_repo(repo_root)

            result = self.run_collect(repo_root, "release-readiness")

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Unknown stage `release-readiness`", result.stderr)

    def test_collect_external_scope_uses_scope_repo_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            outer_repo = Path(tmp_dir) / "outer"
            outer_repo.mkdir()
            self.init_repo(outer_repo)

            external_repo = Path(tmp_dir) / "external"
            external_repo.mkdir()
            self.init_repo(external_repo)
            scoped_dir = external_repo / "feature"
            scoped_dir.mkdir()
            (external_repo / "AGENTS.md").write_text("# Agents\n", encoding="utf-8")
            (scoped_dir / "spec.md").write_text("# Spec\n", encoding="utf-8")

            result = self.run_collect(outer_repo, "post-spec", scoped_dir)

            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["analysis_mode"], "git-repo")
            self.assertEqual(payload["analysis_root"], str(external_repo))
            self.assertEqual(payload["repo_root"], str(external_repo))
            self.assertIn(str(scoped_dir / "spec.md"), payload["focus_files"])
            self.assertIn(str(scoped_dir / "spec.md"), payload["candidate_artifact_files"])

    def test_collect_standalone_scope_reports_candidate_code_and_tests(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            scope_dir = Path(tmp_dir) / "standalone-scope"
            (scope_dir / "src").mkdir(parents=True)
            (scope_dir / "tests").mkdir()
            (scope_dir / "src" / "example.py").write_text("print('hi')\n", encoding="utf-8")
            (scope_dir / "tests" / "test_example.py").write_text("assert True\n", encoding="utf-8")

            result = self.run_collect(scope_dir, "implementation-review", scope_dir)

            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["analysis_mode"], "standalone")
            self.assertIsNone(payload["repo_root"])
            self.assertEqual(payload["analysis_root"], str(scope_dir))
            self.assertIn(str(scope_dir / "src" / "example.py"), payload["candidate_code_files"])
            self.assertIn(str(scope_dir / "tests" / "test_example.py"), payload["candidate_test_files"])
            self.assertNotIn(str(scope_dir / "tests" / "test_example.py"), payload["candidate_code_files"])
            self.assertIn(str(scope_dir / "src" / "example.py"), payload["recommended_reads"])
            self.assertNotIn("Implementation-review expects code in scope.", payload["coverage_gaps"])
            self.assertNotIn(
                "Implementation-review expects tests in scope, or an explicit note that no tests exist.",
                payload["coverage_gaps"],
            )

    def test_collect_file_scope_artifact_counts_as_implementation_review_coverage(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            scope_dir = Path(tmp_dir) / "review-scope"
            (scope_dir / "src").mkdir(parents=True)
            (scope_dir / "tests").mkdir()
            artifact = scope_dir / "review-note.md"
            code_file = scope_dir / "src" / "example.py"
            test_file = scope_dir / "tests" / "test_example.py"
            artifact.write_text("# Review Note\n", encoding="utf-8")
            code_file.write_text("print('hi')\n", encoding="utf-8")
            test_file.write_text("assert True\n", encoding="utf-8")

            result = self.run_collect(scope_dir, "implementation-review", artifact)

            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertIn(str(artifact), payload["focus_files"])
            self.assertIn(str(artifact), payload["candidate_artifact_files"])
            self.assertIn(str(artifact), payload["artifact_files"])
            self.assertNotIn(
                "Implementation-review expects an approved artifact or supporting doc in scope.",
                payload["coverage_gaps"],
            )
            self.assertLess(payload["recommended_reads"].index(str(artifact)), payload["recommended_reads"].index(str(code_file)))
            self.assertLess(payload["recommended_reads"].index(str(artifact)), payload["recommended_reads"].index(str(test_file)))

    def test_collect_directory_scope_noncanonical_artifact_name_counts_as_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            scope_dir = Path(tmp_dir) / "feature"
            (scope_dir / "docs").mkdir(parents=True)
            (scope_dir / "src").mkdir()
            (scope_dir / "tests").mkdir()
            artifact = scope_dir / "docs" / "analysis-summary.md"
            artifact.write_text("# Analysis Summary\n", encoding="utf-8")
            (scope_dir / "src" / "feature.py").write_text("print('ok')\n", encoding="utf-8")
            (scope_dir / "tests" / "test_feature.py").write_text("assert True\n", encoding="utf-8")

            result = self.run_collect(scope_dir, "implementation-review", scope_dir)

            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertIn(str(artifact), payload["focus_files"])
            self.assertIn(str(artifact), payload["candidate_artifact_files"])
            self.assertNotIn(
                "Implementation-review expects an approved artifact or supporting doc in scope.",
                payload["coverage_gaps"],
            )

    def test_collect_non_git_repo_arg_without_scope_uses_standalone_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo_root = Path(tmp_dir) / "standalone-root"
            repo_root.mkdir()
            (repo_root / "README.md").write_text("# Standalone\n", encoding="utf-8")

            result = self.run_collect(repo_root, "pre-spec")

            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["analysis_mode"], "standalone")
            self.assertIsNone(payload["repo_root"])
            self.assertEqual(payload["analysis_root"], str(repo_root))

    def test_collect_code_and_tests_only_still_reports_missing_artifact_gap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            scope_dir = Path(tmp_dir) / "code-only"
            (scope_dir / "src").mkdir(parents=True)
            (scope_dir / "tests").mkdir()
            (scope_dir / "src" / "example.py").write_text("print('hi')\n", encoding="utf-8")
            (scope_dir / "tests" / "test_example.py").write_text("assert True\n", encoding="utf-8")

            result = self.run_collect(scope_dir, "implementation-review", scope_dir)

            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertEqual(payload["candidate_artifact_files"], [])
            self.assertIn(
                "Implementation-review expects an approved artifact or supporting doc in scope.",
                payload["coverage_gaps"],
            )

    def test_collect_speckit_analyze_followup_artifact_avoids_false_gap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo_root = Path(tmp_dir) / "repo"
            repo_root.mkdir()
            self.init_repo(repo_root)
            feature_dir = repo_root / "specs" / "feature-a"
            (feature_dir / "notes").mkdir(parents=True)
            (feature_dir / "src").mkdir()
            (feature_dir / "tests").mkdir()
            artifact = feature_dir / "notes" / "analyze-followup.md"
            code_file = feature_dir / "src" / "feature.py"
            test_file = feature_dir / "tests" / "test_feature.py"
            artifact.write_text("# Follow-up\n", encoding="utf-8")
            code_file.write_text("print('ok')\n", encoding="utf-8")
            test_file.write_text("assert True\n", encoding="utf-8")

            result = self.run_collect(repo_root, "implementation-review", artifact)

            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            self.assertIn(str(artifact), payload["candidate_artifact_files"])
            self.assertNotIn(
                "Implementation-review expects an approved artifact or supporting doc in scope.",
                payload["coverage_gaps"],
            )
            self.assertLess(payload["recommended_reads"].index(str(artifact)), payload["recommended_reads"].index(str(code_file)))
            self.assertLess(payload["recommended_reads"].index(str(artifact)), payload["recommended_reads"].index(str(test_file)))

    def test_compare_classifies_rerun_buckets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo_root = Path(tmp_dir)
            self.init_repo(repo_root)
            prior_file = repo_root / "prior.md"
            current_file = repo_root / "current.md"
            prior_file.write_text(
                textwrap.dedent(
                    """
                    # Intent Guard Findings

                    ### IG-010 - Still open
                    - Severity: High
                    - Status: open
                    - Recommended Option: 1
                    - Scope: docs/a.md
                    - Last Reviewed: 2026-03-14

                    ### IG-011 - Reopened later
                    - Severity: High
                    - Status: resolved
                    - Recommended Option: 2
                    - Chosen Option: 2
                    - Decision Note: Resolved in the earlier pass.
                    - Verification State: verified
                    - Verification Note: Narrow rerun confirmed the fix.
                    - Scope: docs/b.md
                    - Last Reviewed: 2026-03-14

                    ### IG-012 - Pending verification
                    - Severity: Medium
                    - Status: accepted-default
                    - Recommended Option: 3
                    - Chosen Option: 3
                    - Decision Note: Accepted the recommended default.
                    - Verification State: pending
                    - Verification Note: Waiting for the narrow rerun.
                    - Scope: docs/c.md
                    - Last Reviewed: 2026-03-14
                    """
                ).strip()
                + "\n",
                encoding="utf-8",
            )
            current_file.write_text(
                textwrap.dedent(
                    """
                    # Intent Guard Findings

                    ### IG-010 - Still open
                    - Severity: High
                    - Status: open
                    - Recommended Option: 1
                    - Scope: docs/a.md
                    - Last Reviewed: 2026-03-15

                    ### IG-011 - Reopened later
                    - Severity: High
                    - Status: open
                    - Recommended Option: 2
                    - Scope: docs/b.md
                    - Last Reviewed: 2026-03-15

                    ### IG-012 - Pending verification
                    - Severity: Medium
                    - Status: accepted-default
                    - Recommended Option: 3
                    - Chosen Option: 3
                    - Decision Note: Accepted the recommended default.
                    - Verification State: pending
                    - Verification Note: Waiting for the narrow rerun.
                    - Scope: docs/c.md
                    - Last Reviewed: 2026-03-15

                    ### IG-013 - New issue
                    - Severity: Medium
                    - Status: open
                    - Recommended Option: 1
                    - Scope: docs/d.md
                    - Last Reviewed: 2026-03-15
                    """
                ).strip()
                + "\n",
                encoding="utf-8",
            )

            result = self.run_compare(repo_root, prior_file, current_file)

            self.assertEqual(result.returncode, 0, result.stderr)
            payload = json.loads(result.stdout)
            summary = payload["summary"]
            self.assertEqual([item["issue_id"] for item in summary["still_open"]], ["IG-010"])
            self.assertEqual([item["issue_id"] for item in summary["reopened_issues"]], ["IG-011"])
            self.assertEqual([item["issue_id"] for item in summary["pending_verification"]], ["IG-012"])
            self.assertEqual([item["issue_id"] for item in summary["new_issues"]], ["IG-013"])

    def test_rerun_docs_include_pending_verification_bucket(self) -> None:
        skill_text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        rerun_strategy_text = (SKILL_ROOT / "references" / "rerun-strategy.md").read_text(encoding="utf-8")
        self.assertIn("`Pending verification`", skill_text)
        self.assertIn("`Pending verification`", rerun_strategy_text)

    def test_docs_define_first_pass_no_material_issues_path(self) -> None:
        skill_text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        output_template_text = (SKILL_ROOT / "references" / "output-template.md").read_text(encoding="utf-8")

        self.assertRegex(
            skill_text,
            re.compile(r"conclude\s+`No material issues found`.*first pass", re.IGNORECASE | re.DOTALL),
        )
        self.assertRegex(
            output_template_text,
            re.compile(r"Choose one first-pass outcome:.*No material issues found", re.IGNORECASE | re.DOTALL),
        )

    def test_self_check_gate_stops_when_concerns_are_handled_or_suppressed(self) -> None:
        gate_text = (SKILL_ROOT / "references" / "self-check-gate.md").read_text(encoding="utf-8")

        self.assertRegex(
            gate_text,
            re.compile(r"already sufficiently handled", re.IGNORECASE),
        )
        self.assertRegex(
            gate_text,
            re.compile(r"if every candidate concern was suppressed.*No material issues found", re.IGNORECASE | re.DOTALL),
        )

    def test_resolution_loop_stays_opt_in(self) -> None:
        resolution_loop_text = (SKILL_ROOT / "references" / "resolution-loop.md").read_text(encoding="utf-8")

        self.assertRegex(
            resolution_loop_text,
            re.compile(r"only when.*surviving findings", re.IGNORECASE | re.DOTALL),
        )
        self.assertRegex(
            resolution_loop_text,
            re.compile(r"Do not use it.*No material issues found", re.IGNORECASE | re.DOTALL),
        )

    def test_behavior_contract_first_pass_scenarios(self) -> None:
        for case in load_behavior_fixtures():
            with self.subTest(case=case["name"]):
                result = evaluate_first_pass_contract(case)
                expected = case["expected"]

                self.assertEqual(result["findings"], expected["findings"])
                self.assertEqual(result["plausible_risks"], expected["plausible_risks"])
                self.assertEqual(result["suppressed"], expected["suppressed"])
                self.assertEqual(result["no_material_issues"], expected["no_material_issues"])
                self.assertEqual(result["next_step"], expected["next_step"])
                self.assertEqual(result["ask_decision"], expected["ask_decision"])
                self.assertFalse(result["allow_clarification_by_default"])
                self.assertFalse(result["allow_resolution_by_default"])
                self.assertFalse(result["require_findings_file_by_default"])

    def test_behavior_contract_docs_support_scenario_outcomes(self) -> None:
        skill_text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
        gate_text = (SKILL_ROOT / "references" / "self-check-gate.md").read_text(encoding="utf-8")
        resolution_loop_text = (SKILL_ROOT / "references" / "resolution-loop.md").read_text(encoding="utf-8")

        self.assertIn("plausible risk or open question", skill_text.lower())
        self.assertIn("already sufficiently handled", gate_text.lower())
        self.assertIn("no material issues found", gate_text.lower())
        self.assertIn("do not use it for a clean first pass", resolution_loop_text.lower())

    def test_compare_verified_settled_issue_stays_suppressed_on_clean_rerun(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            repo_root = Path(tmp_dir)
            self.init_repo(repo_root)
            prior_file = repo_root / "prior.md"
            current_file = repo_root / "current.md"
            prior_file.write_text(
                textwrap.dedent(
                    """
                    # Intent Guard Findings

                    ### IG-020 - Verified fix
                    - Severity: Medium
                    - Status: resolved
                    - Recommended Option: 1
                    - Chosen Option: 1
                    - Decision Note: Updated the spec wording.
                    - Verification State: verified
                    - Verification Note: Narrow rerun confirmed the fix.
                    - Scope: docs/spec.md
                    - Last Reviewed: 2026-03-14
                    """
                ).strip()
                + "\n",
                encoding="utf-8",
            )
            current_file.write_text("# Intent Guard Findings\n", encoding="utf-8")

            json_result = self.run_compare(repo_root, prior_file, current_file)
            self.assertEqual(json_result.returncode, 0, json_result.stderr)
            payload = json.loads(json_result.stdout)
            summary = payload["summary"]
            self.assertEqual(summary["still_open"], [])
            self.assertEqual(summary["new_issues"], [])
            self.assertEqual(summary["reopened_issues"], [])
            self.assertEqual(summary["pending_verification"], [])
            self.assertEqual(len(summary["unchanged_settled"]), 1)
            self.assertEqual(summary["unchanged_settled"][0]["issue_id"], "IG-020")

            text_result = self.run_compare_text(repo_root, prior_file, current_file)
            self.assertEqual(text_result.returncode, 0, text_result.stderr)
            self.assertIn("No material changes detected:", text_result.stdout)
            self.assertIn("- yes", text_result.stdout)


if __name__ == "__main__":
    unittest.main()
