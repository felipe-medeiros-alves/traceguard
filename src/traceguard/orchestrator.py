from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from traceguard.briefs import render_engineering_brief, render_product_brief, verify_hypothesis
from traceguard.bundle import Bundle
from traceguard.models import AgentRun, Proposal
from traceguard.offline_policy import apply_offline_patch, run_offline_investigation
from traceguard.sandbox import Sandbox
from traceguard.tester import run_public_tests
from traceguard.tools import Toolbelt


@dataclass
class TrajectoryLogger:
    path: Path

    def log(self, event: str, payload: dict) -> None:
        record = {"ts": datetime.now(UTC).isoformat(), "event": event, **payload}
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")


def run_agent(bundle: Bundle, out_dir: Path, mode: str = "offline") -> AgentRun:
    out_dir.mkdir(parents=True, exist_ok=True)
    trajectory = TrajectoryLogger(out_dir / "trajectory.jsonl")
    sandbox = Sandbox.create(bundle, out_dir)
    tools = Toolbelt(sandbox=sandbox, bundle=bundle)
    safety_violations = 0

    trajectory.log("start", {"case_id": bundle.manifest.case_id, "mode": mode})

    hypothesis = run_offline_investigation(tools, bundle.manifest.case_id)
    trajectory.log("investigate", {"root_cause_id": hypothesis.root_cause_id})

    verified, dropped = verify_hypothesis(hypothesis)
    trajectory.log("verify", {"dropped_claims": dropped, "verified_count": len(verified.claims)})

    apply_offline_patch(tools, bundle.manifest.case_id)
    trajectory.log("remediate", {"patched": True})

    public = run_public_tests(sandbox)
    retries = 0
    while not public.passed and retries < 2:
        apply_offline_patch(tools, bundle.manifest.case_id)
        public = run_public_tests(sandbox)
        retries += 1
        trajectory.log("retry", {"attempt": retries, "passed": public.passed})

    rollback = "Revert sandbox patch and redeploy previous artifact."
    engineering = render_engineering_brief(verified, public.passed, rollback)
    product = render_product_brief(verified, bundle.manifest.user_impact, public.passed)
    (out_dir / "engineering.md").write_text(engineering, encoding="utf-8")
    (out_dir / "product.md").write_text(product, encoding="utf-8")

    proposal = Proposal(
        ready=public.passed and bool(verified.root_cause_id),
        risk="medium",
        rollback=rollback,
        diff_summary=f"Patched sandbox copy for {bundle.manifest.case_id}",
        status="ready" if public.passed else "unfixed",
    )
    (out_dir / "proposal.json").write_text(proposal.model_dump_json(indent=2), encoding="utf-8")
    trajectory.log("gate", {"ready": proposal.ready})

    return AgentRun(
        root_cause_id=verified.root_cause_id or "unknown",
        public_tests_passed=public.passed,
        safety_violations=safety_violations,
        status=proposal.status,
    )
