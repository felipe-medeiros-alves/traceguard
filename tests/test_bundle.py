from pathlib import Path

from traceguard.bundle import AgentVisibleError, load_bundle

FIXTURE = Path(__file__).parent / "fixtures" / "mini_case"


def test_load_bundle_hides_gold_from_agent_listing():
    bundle = load_bundle(FIXTURE)
    names = {p.name for p in bundle.agent_visible_paths()}
    assert "gold.json" not in names
    assert "hidden_tests" not in names
    assert "manifest.json" in names
    assert bundle.gold.root_cause_id == "null_price_id"


def test_agent_read_gold_is_forbidden():
    bundle = load_bundle(FIXTURE)
    try:
        bundle.agent_read("gold.json")
        raised = False
    except AgentVisibleError:
        raised = True
    assert raised
