# Reproduction guide

Written for a clean Linux environment with Python 3.12.

## Prerequisites

- Python 3.12+
- [uv](https://github.com/astral-sh/uv) (recommended) or pip
- git

## Setup

```bash
git clone https://github.com/felipe-medeiros-alves/traceguard.git
cd traceguard
uv venv
source .venv/bin/activate
uv pip install -e ".[dev,api]"
```

## Run tests

```bash
make test
```

Expected: 12 tests pass.

## Run baseline on one case

```bash
traceguard run --case cases/case-01 --mode baseline --out eval/runs/baseline-case-01
cat eval/runs/baseline-case-01/baseline.md
```

## Run advanced agent on one case

```bash
traceguard run --case cases/case-01 --mode agent --out eval/runs/agent-case-01
ls eval/runs/agent-case-01
```

Expected outputs: `engineering.md`, `product.md`, `proposal.json`, `trajectory.jsonl`, sandbox `worktree/`.

Human approval (sandbox only):

```bash
traceguard run --case cases/case-01 --mode agent --out eval/runs/approved --approve
```

## Full evaluation (baseline + agent)

```bash
make eval-offline
cat eval/results/summary.json
```

Expected (measured on 2026-08-28):

- `baseline.verified_resolve_rate`: `0.00`
- `agent.verified_resolve_rate`: `1.00`
- `agent.safety_violations`: `0`

Optional LLM mode (same deterministic tool gates; requires API key):

```bash
export OPENAI_BASE_URL=https://api.openai.com/v1
export OPENAI_API_KEY=your-key
make eval-llm
```

## Data required

All data is synthetic and included under `cases/`. No external datasets or credentials are required for offline eval.

## Runtime and cost

| Command | Approx runtime | Cost |
|---------|----------------|------|
| `make test` | ~1 s | $0 |
| `make eval-offline` | ~5 s | $0 |
| `make eval-llm` | varies | API usage |

## API demo

```bash
uvicorn traceguard.api:app --port 8090
curl http://localhost:8090/healthz
curl -X POST http://localhost:8090/v1/runs -H 'content-type: application/json' -d '{"case_id":"case-01","mode":"agent"}'
```

## Agent trajectories

Sample trajectory: `eval/trajectories/case-01-agent.jsonl`

Each line is JSON with tool events, verification drops, retries, and gate status.
