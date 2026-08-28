# TraceGuard

TraceGuard helps on-call engineers and product owners decide what to do in the first 15 minutes of an incident. Evidence is scattered across logs, metrics, deploy notes, and source code. A one-shot LLM write-up often names the wrong service, invents a cause, or suggests a patch that would fail tests.

TraceGuard compares a **baseline** (single narrative diagnosis) with an **advanced agent workflow** that investigates with tools, verifies citations, patches only a sandbox git worktree, runs tests, and stops for human approval before any apply.

## Intended user

On-call backend engineers and the product owner who need a fast, evidence-backed next step without auto-running production changes.

## Bottleneck

Split evidence makes diagnosis slow and inconsistent. Product and engineering need different briefs from the same facts. Consequential actions must stay sandboxed until a qualified reviewer approves.

## Why it matters

Faster verified diagnosis plus a sandbox-proven patch reduces time to a safe decision while keeping human judgment in the loop.

## Quick start

```bash
uv venv && source .venv/bin/activate
uv pip install -e ".[dev,api]"
make test
make eval-offline
traceguard run --case cases/case-01 --mode agent --out eval/runs/demo
```

Optional API demo:

```bash
uvicorn traceguard.api:app --reload --port 8090
```

## Baseline vs advanced

| Mode | What it does |
|------|----------------|
| Baseline | One markdown diagnosis from a truncated bundle dump |
| Advanced | Investigator → verifier → remediator → tester → dual briefs → human gate |

Primary metric: **verified resolve rate** (correct `root_cause_id` and hidden tests pass).

See [REPRODUCTION.md](REPRODUCTION.md) and [IMPROVEMENT_CHANGELOG.md](IMPROVEMENT_CHANGELOG.md).

## What existed before the hackathon

Nothing in this repository predates the hackathon entry. Related personal projects (`llm-gateway`, `async-rag-pipeline`) are separate and not required.

## Main failure mode

The agent can cite real log lines and still pick a correlating deploy instead of the causal code path. Verifier plus hidden tests exist to catch that; case-10 is the adversarial example.

## Hot take

Tool access without a hard verification gate is theater. The biggest win was not “more agents” — it was refusing to ship a root cause without citations and a hidden-test-passing sandbox patch.
