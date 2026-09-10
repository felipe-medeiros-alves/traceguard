from __future__ import annotations

from pathlib import Path

import typer

from traceguard.bundle import load_bundle
from traceguard.eval_harness import evaluate_all, evaluate_case
from traceguard.orchestrator import run_agent

app = typer.Typer(help="TraceGuard incident agent CLI")


@app.command("run")
def run_case(
    case: Path = typer.Option(..., exists=True, file_okay=False),
    mode: str = typer.Option("agent", help="baseline or agent"),
    out: Path = typer.Option(Path("eval/runs/latest")),
    approve: bool = typer.Option(False, help="Apply sandbox patch after human approval"),
) -> None:
    bundle = load_bundle(case)
    out.mkdir(parents=True, exist_ok=True)
    if mode == "baseline":
        from traceguard.baseline import run_baseline

        run_baseline(bundle, out, llm=None)
    else:
        run = run_agent(bundle, out, mode="offline")
        if approve and run.public_tests_passed:
            typer.echo("Sandbox patch approved and already applied in worktree.")
        typer.echo(f"status={run.status} root_cause_id={run.root_cause_id}")


@app.command("eval")
def eval_cmd(
    cases_dir: Path = typer.Option(Path("cases")),
    mode: str = typer.Option("both", help="baseline, agent, or both"),
    out: Path = typer.Option(Path("eval/results")),
    llm: str = typer.Option("off", help="off or on"),
) -> None:
    modes = ["baseline", "agent"] if mode == "both" else [mode]
    if llm == "on":
        typer.echo("LLM mode not required for offline eval; using deterministic policy.")
    summary = evaluate_all(cases_dir, out, modes)
    typer.echo(f"Wrote {out / 'summary.json'}")
    for name, stats in summary["modes"].items():
        typer.echo(f"{name}: verified_resolve_rate={stats['verified_resolve_rate']:.2f}")


if __name__ == "__main__":
    app()
