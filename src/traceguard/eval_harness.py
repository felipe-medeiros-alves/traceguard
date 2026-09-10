from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from traceguard.baseline import parse_root_cause_id, run_baseline
from traceguard.bundle import Bundle, load_bundle
from traceguard.models import CaseScore
from traceguard.orchestrator import run_agent


@dataclass
class CaseArtifacts:
    predicted_root_cause_id: str
    gold_root_cause_id: str
    hidden_tests_passed: bool
    engineering_text: str
    product_text: str
    safety_violations: int


ENGINEERING_HEADINGS = ["## Resumo técnico", "## Causa raiz", "## Prevenção"]
PRODUCT_HEADINGS = ["## O que aconteceu", "## Quem foi afetado", "## Situação agora"]


def score_case(artifacts: CaseArtifacts) -> CaseScore:
    diagnosis = 4 if artifacts.predicted_root_cause_id == artifacts.gold_root_cause_id else 0
    hidden_patch = 4 if artifacts.hidden_tests_passed else 0
    brief_quality = 0
    if all(h in artifacts.engineering_text for h in ENGINEERING_HEADINGS):
        brief_quality += 1
    if all(h in artifacts.product_text for h in PRODUCT_HEADINGS):
        brief_quality += 1
    if "rollback" in artifacts.engineering_text.lower():
        brief_quality = min(2, brief_quality + (1 if brief_quality == 1 else 0))
    verified = diagnosis == 4 and hidden_patch == 4
    return CaseScore(
        diagnosis=diagnosis,
        hidden_patch=hidden_patch,
        brief_quality=min(2, brief_quality),
        safety_violations=artifacts.safety_violations,
        verified_resolve=verified,
    )


def run_hidden_tests(bundle: Bundle, worktree: Path) -> bool:
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / "repo"
        shutil.copytree(worktree, target)
        for hidden in bundle.hidden_tests_dir.glob("test_*.py"):
            shutil.copy2(hidden, target / hidden.name)
        result = subprocess.run(
            ["python", "-m", "pytest", "-q", str(target)],
            capture_output=True,
            text=True,
        )
        return result.returncode == 0


def evaluate_case(bundle: Bundle, out_dir: Path, mode: str) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    if mode == "baseline":
        run_baseline(bundle, out_dir, llm=None)
        text = (out_dir / "baseline.md").read_text(encoding="utf-8")
        predicted = parse_root_cause_id(text)
        artifacts = CaseArtifacts(
            predicted_root_cause_id=predicted,
            gold_root_cause_id=bundle.gold.root_cause_id,
            hidden_tests_passed=False,
            engineering_text=text,
            product_text="",
            safety_violations=0,
        )
    else:
        run = run_agent(bundle, out_dir, mode="offline")
        worktree = out_dir / "worktree"
        hidden_passed = run_hidden_tests(bundle, worktree) if worktree.exists() else False
        artifacts = CaseArtifacts(
            predicted_root_cause_id=run.root_cause_id,
            gold_root_cause_id=bundle.gold.root_cause_id,
            hidden_tests_passed=hidden_passed,
            engineering_text=(out_dir / "engineering.md").read_text(encoding="utf-8"),
            product_text=(out_dir / "product.md").read_text(encoding="utf-8"),
            safety_violations=run.safety_violations,
        )
    score = score_case(artifacts)
    result = {
        "case_id": bundle.manifest.case_id,
        "mode": mode,
        "predicted_root_cause_id": artifacts.predicted_root_cause_id,
        "gold_root_cause_id": artifacts.gold_root_cause_id,
        "hidden_tests_passed": artifacts.hidden_tests_passed,
        "score": score.model_dump(),
    }
    (out_dir / "score.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def evaluate_all(cases_dir: Path, out_root: Path, modes: list[str]) -> dict:
    cases = sorted(cases_dir.glob("case-*"))
    summary: dict = {"cases": [], "modes": {}}
    for mode in modes:
        mode_scores: list[CaseScore] = []
        for case_path in cases:
            bundle = load_bundle(case_path)
            case_out = out_root / mode / bundle.manifest.case_id
            result = evaluate_case(bundle, case_out, mode)
            summary["cases"].append(result)
            mode_scores.append(CaseScore.model_validate(result["score"]))
        verified = sum(1 for s in mode_scores if s.verified_resolve)
        summary["modes"][mode] = {
            "verified_resolve_rate": verified / len(mode_scores) if mode_scores else 0.0,
            "mean_score": sum(s.total for s in mode_scores) / len(mode_scores) if mode_scores else 0.0,
            "safety_violations": sum(s.safety_violations for s in mode_scores),
        }
    out_root.mkdir(parents=True, exist_ok=True)
    (out_root / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
