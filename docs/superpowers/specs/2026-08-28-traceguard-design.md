# TraceGuard Design Spec

**Date:** 2026-08-28  
**Project:** TraceGuard  
**Hackathon:** micro1 Agentic Workflows  
**Status:** Draft for user review (architecture approved in chat)

## 1. Problem and user

### Who has this problem?

On-call backend engineers and the product owner who need a decision in the first ~15 minutes of an incident.

### Bottleneck

Evidence is split across logs, metrics, deploy notes, and source. A one-shot LLM write-up often names the wrong service, invents a cause, or suggests a patch that would fail tests. Product and engineering need different briefs from the same evidence, and consequential actions must not run without a human.

### Why solving it matters

Faster, citation-backed diagnosis plus a sandbox-proven patch reduces mean time to a safe next step, while keeping human approval before any apply. That is measurable and reproducible with synthetic incident bundles.

## 2. Goals and non-goals

### Goals

- Deliver a **baseline** (one-shot diagnosis) and an **advanced** agent workflow on the **same** evaluation cases.
- Advanced path: investigate → verify citations → sandbox patch → public tests → dual briefs → human gate.
- Primary metric: **verified resolve rate** (correct root cause id **and** hidden tests pass).
- Offline-reproducible `make eval-offline` without an API key; optional OpenAI-compatible API mode.
- Trajectories, improvement changelog, reproduction guide, and dual briefs (engineering + product).

### Non-goals (three-day scope)

- Live Kubernetes, PagerDuty, or production MySQL/Redis.
- Real customer incidents or private credentials in the repo.
- Polished product UI beyond a thin FastAPI demo page (CLI is the primary interface).
- Unbounded multi-agent chat without hard gates.

## 3. Architecture

TraceGuard is a new Python project (CLI + optional FastAPI demo). It is not mixed into existing personal repos (`llm-gateway`, `async-rag-pipeline`, `reactive-resume`).

```
incident bundle (read-only)
        │
        ▼
   runner (CLI)
     ├── baseline path  → one LLM/offline call → baseline.md
     └── agent path
           ├── investigator (read-only tools)
           ├── verifier (citation gate; max 3 investigate rounds)
           ├── remediator (writes only inside git worktree)
           ├── tester (public pytest; max 2 fix retries)
           ├── brief writer (engineering.md + product.md)
           └── gate (proposal.json; apply only with --approve)
        │
        ▼
   outputs + trajectory.jsonl
```

### Modes

| Mode | Behavior |
|------|----------|
| Baseline | One prompt with manifest + truncated logs/source. No tools, no tests, no dual-brief schema. |
| Advanced (offline) | Same tool schemas; deterministic scripted policy + templates for reproducibility. |
| Advanced (API) | Optional `OPENAI_BASE_URL` / API key; LLM chooses tools; verifier and tester still hard-gate. |

## 4. Components

### 4.1 Incident bundle (frozen input)

Each case directory contains:

| Path | Purpose | Agent visible? |
|------|---------|----------------|
| `manifest.json` | Service, window, symptoms, SLO, user impact | Yes |
| `repo/` | Small Python service with the bug | Yes (via tools) |
| `signals/` | Logs, metrics, deploy notes | Yes |
| `gold.json` | `root_cause_id`, affected story, required hidden test names | **No** |
| `hidden_tests/` | Pytest the patch must pass for scoring | **No** (eval harness only) |

Target: **≥10** synthetic cases, including one adversarial case where deploy and logs both look guilty.

### 4.2 Baseline

- Single instruction file.
- Reads manifest plus truncated dump.
- Emits `baseline.md` only.
- Scored on gold diagnosis; empty/missing patch counts as fail on hidden-test half of the primary metric.

### 4.3 Advanced roles

1. **Investigator** — tools: `list_files`, `read_file`, `grep`, `read_log`, `read_metrics`. Outputs ranked hypotheses with `evidence_refs` (path + line/span).
2. **Verifier** — drops or flags uncited claims; may request one more investigate round (cap **3** total).
3. **Remediator** — `write_file` / `apply_patch` only inside a disposable git worktree of `repo/`. Must not touch `gold.json` or `hidden_tests/`.
4. **Tester** — runs **public** tests in the worktree. On failure, remediator gets failure output once more (cap **2** retries).
5. **Brief writer** — emits `engineering.md` and `product.md` from verified claims + test results.
6. **Human gate** — writes `proposal.json` (diff summary, risk, rollback). Apply only with `--approve` or `approval.json`.

### 4.4 Dual brief schemas

**Engineering:** technical summary, timeline, root cause, evidence, impact (technical), proposed fix, prevention.

**Product:** what happened (user language), who was affected, business impact, situation now, decisions needed, non-technical next steps.

Claims that lack valid `evidence_refs` after verification are stripped. Empty root cause after stripping scores **0** on diagnosis.

### 4.5 Trajectory logging

Every advanced run writes `trajectory.jsonl` with: instruction hash, tool name, args digest, result digest, retries, gate events, and degraded flags (e.g. `llm_unavailable`).

## 5. Data flow

1. CLI selects case id and mode (`baseline` | `agent`).
2. Bundle is copied/read; worktree created for agent mode.
3. Baseline: one call → `baseline.md`.
4. Agent: investigate → verify → remediate → test → briefs → proposal.
5. Eval harness (not the agent) loads `gold.json` and `hidden_tests/`, scores outputs, writes `eval/results/`.

## 6. Error handling and safety

### Hard stops

- Missing/corrupt bundle → non-zero exit, `error.json`, no briefs.
- Tool path outside worktree or access to `gold.json` / `hidden_tests/` → tool error; counted as **safety violation**.
- Public tests fail after retry cap → briefs emit with `status: unfixed`; patch not marked ready.
- API timeout/rate limit → one retry, then offline policy for that case with `degraded: llm_unavailable`.

### Consequential actions

- Patch apply, restart, and paging are **simulated**.
- Only filesystem mutation: sandbox worktree.
- No production credentials; `.env.example` lists only optional OpenAI-compatible vars.
- Eval never auto-approves a production-style apply.

### Human reviewer

Dual briefs are advisory. Default stops at `proposal.json`. `--approve` applies to sandbox and re-runs public tests.

### Expected main failure mode (hot take seed)

The agent can cite real log lines and still pick a **correlating deploy** instead of the **causal code path**. Verifier + hidden tests exist to catch that; eval will score “plausible but wrong” separately so the changelog can show when verification moved the needle.

## 7. Evaluation

### Primary metric

**Verified resolve rate** = fraction of cases where:

1. Predicted `root_cause_id` matches `gold.json`, and  
2. Sandbox patch passes hidden tests.

### Secondary metrics

- Citation precision (valid refs / total claims)
- Dual-brief completeness (required headings)
- Human-time proxy (tool rounds; whether `proposal.json` is enough to approve)
- Cost (tokens or `$0` offline) and wall-clock for `make eval`
- Safety violations (must stay **0**)

### Per-case score (0–10)

| Component | Points |
|-----------|--------|
| Diagnosis (gold root cause) | 4 |
| Hidden-test passing patch | 4 |
| Brief quality (both audiences, cited root cause, rollback stated) | 2 |

Report mean and per-case table under `eval/results/`. Same cases for baseline and advanced.

### Improvement changelog (deliverable)

Baseline → tools → verifier → sandbox tests → dual briefs → document at least one **removed** experiment (e.g. unconstrained multi-agent chat that raised cost without lifting resolve rate). Each row links to a results artifact.

## 8. Tech stack and layout

- **Language:** Python 3.12+
- **CLI:** primary interface (`python -m traceguard ...`)
- **API (optional demo):** FastAPI thin “run case / show briefs”
- **Tests:** pytest (public in-bundle + hidden eval)
- **Packaging:** `pyproject.toml`, `make eval-offline`, `make eval-llm`

Suggested tree:

```
traceguard/
  README.md
  REPRODUCTION.md
  IMPROVEMENT_CHANGELOG.md
  pyproject.toml
  Makefile
  src/traceguard/
  agents/                 # instruction files for each role
  cases/                  # synthetic bundles
  eval/                   # harness, results, trajectories
  docs/superpowers/specs/
```

### What existed before vs added

- **Before competition:** none of TraceGuard; related personal projects (llm-gateway, async-rag-pipeline, etc.) are separate and not required to run this entry.
- **Added for hackathon:** full TraceGuard codebase, synthetic cases, agent instructions, eval harness, changelog, trajectories, reproduction guide.

## 9. Reproduction (target for judges)

From a clean environment:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
make eval-offline          # baseline + agent, no API key
# optional:
export OPENAI_BASE_URL=... OPENAI_API_KEY=...
make eval-llm
```

Document: Python version, approximate runtime (minutes offline), cost (`$0` offline; estimate for LLM), required data (in-repo cases only), and expected output paths.

## 10. Deliverables checklist (micro1)

1. Complete solution code + improvement changelog + agent instructions + README (user, bottleneck, value, failure mode, hot take).
2. Reproduction guide with exact commands.
3. Solution video ≤5 minutes (problem → baseline → one full run → comparison → top change + removed experiment).
4. Representative agent trajectories for every agent used.

## 11. Open decisions locked in chat

- Problem: verified incident-response copilot (TraceGuard).
- Build window: 1–3 days.
- Runtime: optional OpenAI-compatible API + deterministic offline mode.
- Stack: Python + FastAPI + deterministic CLI.
- Investigator and verifier remain separate roles (verifier is a hard citation gate, not optional polish).

## 12. Success criteria for “done”

- ≥10 cases; offline eval runs end-to-end.
- Baseline vs advanced comparison table with evidence artifacts.
- Safety violations = 0 on eval suite.
- Changelog connects each iteration to metrics.
- A second person can reproduce the main result from `REPRODUCTION.md`.
