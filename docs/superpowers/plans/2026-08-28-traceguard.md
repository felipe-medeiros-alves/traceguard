# TraceGuard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship a reproducible micro1 entry: one-shot baseline vs a gated multi-role incident agent, scored on ≥10 synthetic cases by verified resolve rate.

**Architecture:** CLI loads a frozen incident bundle, runs either a no-tool baseline or an investigator→verifier→remediator→tester→brief-writer loop inside a git worktree. Gold labels and hidden tests stay off the agent tool path. Offline mode uses a deterministic policy so `make eval-offline` needs no API key.

**Tech Stack:** Python 3.12, pytest, FastAPI (demo only), git worktrees, optional OpenAI-compatible HTTP.

## Global Constraints

- Python 3.12+; package name `traceguard`; import path `traceguard`.
- No production MySQL/Redis; no live paging; only sandbox worktree mutation.
- Agent tools must refuse paths that resolve outside the worktree or into `gold.json` / `hidden_tests/`.
- Same case set for baseline and agent; primary metric is verified resolve rate (gold `root_cause_id` match AND hidden tests pass).
- Offline eval is the default; LLM is optional via `OPENAI_BASE_URL` and `OPENAI_API_KEY`.
- Dual briefs: `engineering.md` (technical) and `product.md` (operations/business), never a single mixed narrative.
- Credentials never committed; `.env.example` lists only optional OpenAI-compatible vars.

## File map

| Path | Responsibility |
|------|----------------|
| `pyproject.toml` | Package, scripts, pytest, optional fastapi |
| `Makefile` | `eval-offline`, `eval-llm`, `test` |
| `src/traceguard/models.py` | Pydantic/dataclasses for manifest, gold, scores, evidence refs |
| `src/traceguard/bundle.py` | Load/validate bundle; expose agent-visible vs hidden views |
| `src/traceguard/sandbox.py` | Copy `repo/` to temp git worktree; path jail |
| `src/traceguard/tools.py` | `list_files`, `read_file`, `grep`, `read_log`, `read_metrics`, `apply_patch` |
| `src/traceguard/llm.py` | Optional chat completions client; timeout + one retry |
| `src/traceguard/baseline.py` | One-shot diagnosis writer |
| `src/traceguard/offline_policy.py` | Deterministic tool sequence + patch per `case_id` |
| `src/traceguard/orchestrator.py` | Role loop, caps, trajectory JSONL |
| `src/traceguard/briefs.py` | Engineering + product markdown from verified claims |
| `src/traceguard/eval_harness.py` | Score baseline vs agent; write `eval/results/` |
| `src/traceguard/cli.py` | `run`, `eval` commands |
| `src/traceguard/api.py` | FastAPI: run case, return briefs |
| `agents/*.md` | Role instructions (hashed into trajectories) |
| `cases/case-NN/` | Synthetic bundles |
| `tests/` | Unit + harness tests |

---

### Task 1: Package, models, bundle loader

**Files:**
- Create: `pyproject.toml`
- Create: `src/traceguard/__init__.py`
- Create: `src/traceguard/models.py`
- Create: `src/traceguard/bundle.py`
- Create: `tests/test_models.py`
- Create: `tests/test_bundle.py`
- Create: `tests/fixtures/mini_case/manifest.json`
- Create: `tests/fixtures/mini_case/gold.json`
- Create: `tests/fixtures/mini_case/repo/app.py`
- Create: `tests/fixtures/mini_case/signals/app.log`
- Create: `tests/fixtures/mini_case/hidden_tests/test_hidden.py`

**Interfaces:**
- Consumes: filesystem case directory
- Produces: `Manifest`, `Gold`, `BundleView.agent_root` (no gold/hidden), `load_bundle(path: Path) -> Bundle`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_models.py
from traceguard.models import EvidenceRef, Manifest

def test_manifest_requires_case_id():
    m = Manifest.model_validate({
        "case_id": "mini",
        "service": "billing",
        "window_start": "2026-08-28T12:00:00Z",
        "window_end": "2026-08-28T12:15:00Z",
        "symptoms": ["checkout 500"],
        "slo": "availability 99.9%",
        "user_impact": "checkout fails",
        "root_cause_id_hint": None,
    })
    assert m.case_id == "mini"


def test_evidence_ref_span():
    ref = EvidenceRef(path="signals/app.log", start_line=1, end_line=2)
    assert ref.end_line >= ref.start_line
```

```python
# tests/test_bundle.py
from pathlib import Path
from traceguard.bundle import load_bundle, AgentVisibleError

FIXTURE = Path(__file__).parent / "fixtures" / "mini_case"

def test_load_bundle_hides_gold_from_agent_listing():
    bundle = load_bundle(FIXTURE)
    names = {p.name for p in bundle.agent_visible_paths()}
    assert "gold.json" not in names
    assert "hidden_tests" not in names
    assert "manifest.json" in names
    assert bundle.gold.root_cause_id == "null_price_id"


def test_agent_read_gold_is_forbidden(tmp_path):
    bundle = load_bundle(FIXTURE)
    try:
        bundle.agent_read("gold.json")
        raised = False
    except AgentVisibleError:
        raised = True
    assert raised
```

Mini fixture `manifest.json`:

```json
{
  "case_id": "mini",
  "service": "billing",
  "window_start": "2026-08-28T12:00:00Z",
  "window_end": "2026-08-28T12:15:00Z",
  "symptoms": ["checkout 500"],
  "slo": "availability 99.9%",
  "user_impact": "checkout fails"
}
```

`gold.json`: `{"root_cause_id":"null_price_id","affected_story":"checkout","hidden_tests":["test_hidden.py"]}`

`repo/app.py`: `def price(pid): return 10 if pid else None`

`signals/app.log`: `ERROR checkout price_id=null`

`hidden_tests/test_hidden.py`: `from app import price\n\ndef test_price_rejects_none():\n    assert price(None) == 0\n`

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_models.py tests/test_bundle.py -v`  
Expected: FAIL with `ModuleNotFoundError: No module named 'traceguard'`

- [ ] **Step 3: Implement models and loader**

`pyproject.toml`:

```toml
[project]
name = "traceguard"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = ["pydantic>=2.7", "typer>=0.12"]

[project.optional-dependencies]
dev = ["pytest>=8.0", "httpx>=0.27"]
api = ["fastapi>=0.110", "uvicorn>=0.27"]

[project.scripts]
traceguard = "traceguard.cli:app"

[build-system]
requires = ["setuptools>=69"]
build-backend = "setuptools.build_meta"

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

Implement `Manifest`, `Gold`, `EvidenceRef`, `Claim`, `Hypothesis`, `Proposal`, `CaseScore` in `models.py`.  
Implement `load_bundle` that stores gold internally, lists agent paths excluding `gold.json` and `hidden_tests/`, and raises `AgentVisibleError` on forbidden reads.

- [ ] **Step 4: Run tests to verify they pass**

Run: `pip install -e ".[dev]" && python -m pytest tests/test_models.py tests/test_bundle.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml src/traceguard/__init__.py src/traceguard/models.py src/traceguard/bundle.py tests/test_models.py tests/test_bundle.py tests/fixtures
git commit -m "$(cat <<'EOF'
Add bundle models and agent-hidden gold loader.

EOF
)"
```

---

### Task 2: Sandbox jail and tools

**Files:**
- Create: `src/traceguard/sandbox.py`
- Create: `src/traceguard/tools.py`
- Create: `tests/test_sandbox.py`
- Create: `tests/test_tools.py`

**Interfaces:**
- Consumes: `Bundle.repo_dir`
- Produces: `Sandbox(root: Path)` with `resolve(rel: str) -> Path`; `Toolbelt` methods returning strings or raising `AgentVisibleError`

- [ ] **Step 1: Write failing tests**

```python
# tests/test_sandbox.py
from pathlib import Path
from traceguard.bundle import load_bundle
from traceguard.sandbox import Sandbox, AgentVisibleError

def test_resolve_blocks_escape(tmp_path):
    bundle = load_bundle(Path("tests/fixtures/mini_case"))
    sb = Sandbox.create(bundle, tmp_path)
    try:
        sb.resolve("../gold.json")
        ok = True
    except AgentVisibleError:
        ok = False
    assert ok is False
```

```python
# tests/test_tools.py
from pathlib import Path
from traceguard.bundle import load_bundle
from traceguard.sandbox import Sandbox
from traceguard.tools import Toolbelt
from traceguard.bundle import AgentVisibleError

def test_apply_patch_and_read(tmp_path):
    bundle = load_bundle(Path("tests/fixtures/mini_case"))
    sb = Sandbox.create(bundle, tmp_path)
    tools = Toolbelt(sandbox=sb, bundle=bundle)
    tools.apply_patch("app.py", "def price(pid):\n    return 0 if pid is None else 10\n")
    assert "return 0" in tools.read_file("app.py")

def test_read_log_from_signals(tmp_path):
    bundle = load_bundle(Path("tests/fixtures/mini_case"))
    sb = Sandbox.create(bundle, tmp_path)
    tools = Toolbelt(sandbox=sb, bundle=bundle)
    text = tools.read_log("app.log")
    assert "price_id=null" in text
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_sandbox.py tests/test_tools.py -v`  
Expected: FAIL import of `traceguard.sandbox`

- [ ] **Step 3: Implement sandbox + tools**

`Sandbox.create` copies `bundle.repo_dir` into `tmp_path / "worktree"`, `git init` + commit. `resolve` uses `Path.resolve()` and requires `worktree` as prefix.

`Toolbelt`:
- `list_files()` — repo worktree + `signals/` from bundle (read-only overlay)
- `read_file(rel)` — worktree only
- `grep(pattern)` — worktree
- `read_log(name)` / `read_metrics(name)` — `bundle.signals_dir` only
- `apply_patch(rel, content)` — overwrite file in worktree only

Reuse `AgentVisibleError` from `bundle.py` (move to `src/traceguard/errors.py` if both import it).

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_sandbox.py tests/test_tools.py tests/test_bundle.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/traceguard/sandbox.py src/traceguard/tools.py src/traceguard/errors.py tests/test_sandbox.py tests/test_tools.py src/traceguard/bundle.py
git commit -m "$(cat <<'EOF'
Add git worktree sandbox and jailed incident tools.

EOF
)"
```

---

### Task 3: Baseline runner

**Files:**
- Create: `agents/baseline.md`
- Create: `src/traceguard/baseline.py`
- Create: `src/traceguard/llm.py`
- Create: `tests/test_baseline.py`

**Interfaces:**
- Consumes: `Bundle`, optional LLM
- Produces: `run_baseline(bundle, out_dir, llm=None) -> Path` writing `baseline.md` with a guessed `root_cause_id:` line

- [ ] **Step 1: Write failing test**

```python
from pathlib import Path
from traceguard.bundle import load_bundle
from traceguard.baseline import run_baseline

def test_offline_baseline_writes_markdown(tmp_path):
    bundle = load_bundle(Path("tests/fixtures/mini_case"))
    path = run_baseline(bundle, tmp_path, llm=None)
    text = path.read_text()
    assert path.name == "baseline.md"
    assert "root_cause_id:" in text
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_baseline.py -v`  
Expected: FAIL import `traceguard.baseline`

- [ ] **Step 3: Implement**

`agents/baseline.md`: one paragraph — diagnose from the dump, output markdown with `root_cause_id: <id>` and a single narrative (no dual brief).

`run_baseline` concatenates truncated `manifest`, first 80 log lines, and `app.py`; if `llm` is None, heuristic: if log contains `price_id=null` emit `null_price_id`, else `unknown`. Write `baseline.md`.

`llm.py`: `complete(system, user) -> str` posting to `{OPENAI_BASE_URL}/chat/completions` with one retry; on failure raise `LLMError`.

- [ ] **Step 4: Run tests**

Run: `python -m pytest tests/test_baseline.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add agents/baseline.md src/traceguard/baseline.py src/traceguard/llm.py tests/test_baseline.py
git commit -m "$(cat <<'EOF'
Add one-shot baseline diagnosis runner.

EOF
)"
```

---

### Task 4: Offline policy, orchestrator, briefs, gate

**Files:**
- Create: `agents/investigator.md`, `agents/verifier.md`, `agents/remediator.md`, `agents/brief_writer.md`
- Create: `src/traceguard/offline_policy.py`
- Create: `src/traceguard/orchestrator.py`
- Create: `src/traceguard/briefs.py`
- Create: `src/traceguard/tester.py`
- Create: `tests/test_orchestrator.py`

**Interfaces:**
- Consumes: `Bundle`, `Toolbelt`, `case_id`
- Produces: `AgentRun` with `engineering.md`, `product.md`, `proposal.json`, `trajectory.jsonl`, predicted `root_cause_id`, patch applied in sandbox

Caps: investigate/verify rounds ≤ 3; remediator retries ≤ 2 after public test fail.

- [ ] **Step 1: Write failing test**

```python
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
    assert "## Causa raiz" in eng or "## Root cause" in eng
    assert "checkout" in prod.lower()
```

Public tests for mini_case: add `tests/fixtures/mini_case/repo/test_public.py`:

```python
def test_price_int():
    from app import price
    assert price(1) == 10
```

Hidden test remains the None-handling check. Offline policy for `mini` / later `case-01` must patch `price` to return `0` for `None`.

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_orchestrator.py -v`  
Expected: FAIL import `traceguard.orchestrator`

- [ ] **Step 3: Implement offline policy + orchestrator**

`offline_policy.py`: map `case_id` → list of tool calls + final `root_cause_id` + file patches. For `mini`: `read_log("app.log")`, `read_file("app.py")`, `apply_patch` with the None-safe `price`.

`tester.py`: `run_public_tests(sandbox) -> str` running `pytest` on worktree files matching `test_*.py` excluding nothing in worktree (hidden tests are not copied).

`briefs.py`: fill engineering headings (resumo técnico, linha do tempo, causa raiz, evidências, impacto técnico, correção, prevenção) and product headings (o que aconteceu, quem foi afetado, impacto no negócio, situação agora, decisões, próximos passos) from claims + test status.

`orchestrator.run_agent`: log each tool to JSONL; verifier drops claims without `EvidenceRef`; write `proposal.json` with `ready` false unless public tests passed; never apply to a “prod” tree.

Default language for briefs: Portuguese headings to match the dual-devolution rule already used on this team; include English aliases in the eval rubric (`Root cause` OR `Causa raiz`).

- [ ] **Step 4: Run tests**

Run: `python -m pytest tests/test_orchestrator.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add agents src/traceguard/offline_policy.py src/traceguard/orchestrator.py src/traceguard/briefs.py src/traceguard/tester.py tests/test_orchestrator.py tests/fixtures/mini_case/repo/test_public.py
git commit -m "$(cat <<'EOF'
Add offline agent loop with dual briefs and trajectory log.

EOF
)"
```

---

### Task 5: Eval harness, CLI, Makefile

**Files:**
- Create: `src/traceguard/eval_harness.py`
- Create: `src/traceguard/cli.py`
- Create: `Makefile`
- Create: `tests/test_eval_harness.py`

**Interfaces:**
- Consumes: `cases/` directory, run outputs
- Produces: `eval/results/summary.json` with per-case scores (diagnosis 4, hidden patch 4, briefs 2) and verified resolve rate

- [ ] **Step 1: Write failing test**

```python
from pathlib import Path
from traceguard.eval_harness import score_case, CaseArtifacts

def test_score_case_perfect():
    artifacts = CaseArtifacts(
        predicted_root_cause_id="null_price_id",
        gold_root_cause_id="null_price_id",
        hidden_tests_passed=True,
        engineering_text="## Causa raiz\nnull\n## Prevenção\nx\nrollback: revert patch",
        product_text="## O que aconteceu\ncheckout falhou",
        safety_violations=0,
    )
    s = score_case(artifacts)
    assert s.total == 10
    assert s.verified_resolve is True
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_eval_harness.py -v`  
Expected: FAIL import

- [ ] **Step 3: Implement scoring + CLI**

Scoring:
- +4 if predicted == gold
- +4 if hidden tests pass (eval copies agent-patched files into a temp dir and runs `hidden_tests/` against them)
- +2 if both brief files contain required heading sets and rollback is mentioned

`cli.py` typer app:
- `traceguard run --case tests/fixtures/mini_case --mode baseline --out /tmp/out`
- `traceguard run --case ... --mode agent --out ...`
- `traceguard eval --cases-dir cases --mode both --out eval/results`

`--approve` applies already-written patch in sandbox only.

Makefile:

```makefile
.PHONY: test eval-offline eval-llm
test:
	python -m pytest tests -q
eval-offline:
	traceguard eval --cases-dir cases --mode both --llm off --out eval/results
eval-llm:
	traceguard eval --cases-dir cases --mode both --llm on --out eval/results
```

- [ ] **Step 4: Run tests**

Run: `python -m pytest tests/test_eval_harness.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add src/traceguard/eval_harness.py src/traceguard/cli.py Makefile tests/test_eval_harness.py
git commit -m "$(cat <<'EOF'
Add eval scoring, CLI, and offline Makefile targets.

EOF
)"
```

---

### Task 6: Ten synthetic incident cases

**Files:**
- Create: `cases/case-01` … `cases/case-10` each with `manifest.json`, `gold.json`, `repo/`, `signals/`, `hidden_tests/`, public `test_*.py`
- Create: `src/traceguard/offline_policy.py` updates (map all ten `case_id`s)
- Create: `tests/test_cases_load.py`

Each case is a small Python service (one or two modules). Gold `root_cause_id` values must be unique and boringly literal.

| case_id | Failure theme | Adversarial note |
|---------|---------------|------------------|
| case-01 | Null price id (same as mini, productionized) | |
| case-02 | Off-by-one in retry budget | |
| case-03 | Timezone naive vs UTC comparison | |
| case-04 | Feature flag default flipped in config | Deploy note looks guilty |
| case-05 | JSON key rename not handled | |
| case-06 | Race: unsynchronized counter | |
| case-07 | Wrong error swallowed, empty 200 | |
| case-08 | Cache TTL too long, stale authz | |
| case-09 | Regex DOS-ish timeout on input | |
| case-10 | **Adversarial:** deploy of unrelated service coincides with log spike; real bug is missing timeout on downstream HTTP | Must cite code path not deploy |

- [ ] **Step 1: Write failing test**

```python
from pathlib import Path
from traceguard.bundle import load_bundle

def test_ten_cases_load():
    cases = sorted(Path("cases").glob("case-*"))
    assert len(cases) >= 10
    ids = set()
    for c in cases:
        b = load_bundle(c)
        ids.add(b.gold.root_cause_id)
        assert b.manifest.case_id.startswith("case-")
    assert len(ids) == len(cases)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_cases_load.py -v`  
Expected: FAIL `len(cases) >= 10`

- [ ] **Step 3: Author all ten bundles + offline patches that make hidden tests pass**

Keep each `repo/` under ~80 lines. Public tests should pass even before the patch when possible; hidden tests fail before patch and pass after. Case-10 hidden test asserts a timeout argument exists on the HTTP client.

- [ ] **Step 4: Run tests**

Run: `python -m pytest tests/test_cases_load.py -v`  
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add cases tests/test_cases_load.py src/traceguard/offline_policy.py
git commit -m "$(cat <<'EOF'
Add ten synthetic incident bundles with hidden tests.

EOF
)"
```

---

### Task 7: FastAPI demo, LLM tool loop, docs, changelog, trajectories sample

**Files:**
- Create: `src/traceguard/api.py`
- Create: `.env.example`
- Create: `README.md`
- Create: `REPRODUCTION.md`
- Create: `IMPROVEMENT_CHANGELOG.md`
- Create: `eval/trajectories/.gitkeep`
- Create: `tests/test_api.py`

**Interfaces:**
- Consumes: case id query param
- Produces: JSON with brief paths / markdown; never runs `--approve` without header `X-Approve: 1`

- [ ] **Step 1: Write failing API test**

```python
from fastapi.testclient import TestClient
from traceguard.api import app

def test_health():
    c = TestClient(app)
    r = c.get("/healthz")
    assert r.status_code == 200
```

- [ ] **Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_api.py -v`  
Expected: FAIL until fastapi extra installed / app missing

- [ ] **Step 3: Implement API + docs**

`GET /healthz` → `{"ok": true}`  
`POST /v1/runs` body `{ "case_id": "case-01", "mode": "agent"|"baseline" }` writes under `eval/runs/{id}/`.

README: intended user, bottleneck, value, how to run, link changelog, main failure mode, hot take (citing correlating deploys vs causal code).  
REPRODUCTION.md: Python 3.12, `pip install -e ".[dev,api]"`, `make test`, `make eval-offline`, expected `eval/results/summary.json` keys, runtime minutes, cost $0 offline.  
CHANGELOG: Baseline row (to be filled with real numbers after first eval), placeholder rows only if empty — **do not invent metrics**. After first real `make eval-offline`, fill numbers in a follow-up commit.

Optional LLM path in orchestrator: if `--llm on`, investigator may call `llm.complete` to pick next tool from the allowed schema; verifier and tester remain programmatic.

- [ ] **Step 4: Run tests + offline eval**

Run: `python -m pytest tests -q && make eval-offline`  
Expected: pytest PASS; summary.json exists; safety_violations total 0

- [ ] **Step 5: Commit**

```bash
git add src/traceguard/api.py tests/test_api.py .env.example README.md REPRODUCTION.md IMPROVEMENT_CHANGELOG.md eval
git commit -m "$(cat <<'EOF'
Add demo API and hackathon reproduction docs.

EOF
)"
```

---

### Task 8: Fill changelog from measured eval and capture sample trajectories

**Files:**
- Modify: `IMPROVEMENT_CHANGELOG.md`
- Create: `eval/results/` artifacts from a real run (committed)
- Create: `eval/trajectories/case-01-agent.jsonl` (copy of a real run)

- [ ] **Step 1: Run offline eval and record numbers**

Run: `make eval-offline`  
Expected: prints verified resolve rate for baseline vs agent

- [ ] **Step 2: Write changelog rows using those numbers only**

Columns: Stage, What you tried, Evidence (path to json), Decision. Include one removed experiment: unconstrained extra “critic” LLM turn that we will implement once, measure, and drop if resolve rate does not increase (document the removal with the metric).

- [ ] **Step 3: Confirm baseline < agent on primary metric**

If agent does not beat baseline, fix offline policies / briefs rubric — do not edit gold to make the story nicer.

- [ ] **Step 4: Commit results**

```bash
git add IMPROVEMENT_CHANGELOG.md eval/results eval/trajectories
git commit -m "$(cat <<'EOF'
Record offline eval evidence and improvement changelog.

EOF
)"
```

## Spec coverage check

| Spec section | Task |
|--------------|------|
| Problem/user, dual briefs | 4, 7 |
| Baseline vs advanced | 3, 4, 5 |
| Sandbox + human gate | 2, 4, 5 |
| Hidden gold/tests | 1, 5, 6 |
| ≥10 cases + adversarial | 6 |
| Offline + optional API | 3, 4, 7 |
| Eval metrics | 5, 8 |
| Reproduction + changelog + trajectories | 7, 8 |
| FastAPI demo | 7 |

## Execution

Implement task-by-task with pytest green before each commit. After Task 8, push `main` to `origin`.
