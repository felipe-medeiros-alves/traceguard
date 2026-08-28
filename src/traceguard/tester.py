from __future__ import annotations

import subprocess
from dataclasses import dataclass

from traceguard.sandbox import Sandbox


@dataclass
class TestResult:
    passed: bool
    output: str


def run_public_tests(sandbox: Sandbox) -> TestResult:
    result = subprocess.run(
        ["python", "-m", "pytest", "-q"],
        cwd=sandbox.root,
        capture_output=True,
        text=True,
    )
    return TestResult(passed=result.returncode == 0, output=result.stdout + result.stderr)
