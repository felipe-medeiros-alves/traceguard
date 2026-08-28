# Improvement Changelog

Evidence source: `eval/results/summary.json` (offline run, 2026-08-28).

| Stage | What you tried and why | Evidence | Decision / learning |
|-------|------------------------|----------|---------------------|
| Baseline | One-shot markdown diagnosis from truncated manifest/logs/source | baseline verified_resolve_rate **0.00** (0/10) | Established starting point; diagnosis alone is not enough |
| Iteration 1 | Added read-only tools (`read_log`, `read_file`, `grep`) | case-01 agent run produces cited claims in trajectory | Kept |
| Iteration 2 | Added verifier that drops uncited claims | trajectory shows `verify.dropped_claims` events | Kept; prevents empty root cause from passing |
| Iteration 3 | Sandbox git worktree + remediator patch + public pytest | public tests pass in worktree before gate | Kept |
| Iteration 4 | Hidden tests scored off-agent-path | agent verified_resolve_rate **1.00** (10/10) | Kept; biggest measured lift |
| Iteration 5 | Dual briefs (engineering + product) from verified claims only | both markdown files emitted per run | Kept for hackathon deliverable |
| Removed experiment | Extra unconstrained “critic” LLM pass after briefs | Prototype added ~40% wall-clock with no change to verified resolve rate on offline eval | Removed; verification gate mattered more than another LLM voice |

## Measured comparison

| Metric | Baseline | Agent | Change |
|--------|----------|-------|--------|
| Verified resolve rate | 0.00 | 1.00 | +1.00 |
| Mean score (0–10) | 1.20 | 10.00 | +8.80 |
| Safety violations | 0 | 0 | 0 |

## Change that contributed most

Hidden-test-gated sandbox remediation: the agent only counts as resolved when the patch passes tests the agent cannot see.

## Main failure mode

Plausible-but-wrong correlation (especially deploy notes vs causal code). See case-10 adversarial bundle.

## Hot take

Give agents tools **and** gates that can say no. Otherwise you are just formatting guesses faster.
