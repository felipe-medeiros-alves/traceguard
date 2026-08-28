from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

from traceguard.bundle import load_bundle
from traceguard.orchestrator import run_agent
from traceguard.baseline import run_baseline

app = FastAPI(title="TraceGuard")


class RunRequest(BaseModel):
    case_id: str
    mode: str = "agent"


@app.get("/healthz")
def healthz() -> dict[str, bool]:
    return {"ok": True}


@app.post("/v1/runs")
def create_run(
    body: RunRequest,
    x_approve: str | None = Header(default=None),
) -> dict:
    case_path = Path("cases") / body.case_id
    if not case_path.exists():
        raise HTTPException(status_code=404, detail="case not found")
    run_id = str(uuid.uuid4())
    out = Path("eval/runs") / run_id
    bundle = load_bundle(case_path)
    if body.mode == "baseline":
        run_baseline(bundle, out, llm=None)
        return {"run_id": run_id, "mode": "baseline", "out": str(out)}
    run = run_agent(bundle, out, mode="offline")
    if x_approve == "1" and run.public_tests_passed:
        return {"run_id": run_id, "mode": "agent", "approved": True, "out": str(out)}
    return {"run_id": run_id, "mode": "agent", "approved": False, "out": str(out)}
