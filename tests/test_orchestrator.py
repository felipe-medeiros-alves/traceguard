from pathlib import Path

from traceguard.bundle import load_bundle
from traceguard.orchestrator import run_agent


def test_offline_agent_writes_dual_briefs_and_trajectory(tmp_path):
    bundle = load_bundle(Path("tests/fixtures/mini_case"))
    run = run_agent(bundle, tmp_path, mode="offline")
    assert (tmp_path / "engineering.md").exists()
    assert (tmp_path / "product.md").exists()
    assert (tmp_path / "proposal.json").exists()
    assert (tmp_path / "trajectory.jsonl").exists()
    assert run.root_cause_id == "null_price_id"
    eng = (tmp_path / "engineering.md").read_text()
    prod = (tmp_path / "product.md").read_text()
    assert "## Causa raiz" in eng
    assert "checkout" in prod.lower()
