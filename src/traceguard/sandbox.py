from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from traceguard.bundle import Bundle
from traceguard.errors import AgentVisibleError


@dataclass
class Sandbox:
    root: Path
    bundle: Bundle

    @classmethod
    def create(cls, bundle: Bundle, tmp_path: Path) -> Sandbox:
        worktree = tmp_path / "worktree"
        if worktree.exists():
            shutil.rmtree(worktree)
        shutil.copytree(bundle.repo_dir, worktree)
        subprocess.run(["git", "init", "-q"], cwd=worktree, check=True)
        subprocess.run(["git", "add", "-A"], cwd=worktree, check=True)
        subprocess.run(
            ["git", "commit", "-q", "-m", "baseline"],
            cwd=worktree,
            check=True,
            env={"GIT_AUTHOR_NAME": "traceguard", "GIT_AUTHOR_EMAIL": "traceguard@local", "GIT_COMMITTER_NAME": "traceguard", "GIT_COMMITTER_EMAIL": "traceguard@local"},
        )
        return cls(root=worktree, bundle=bundle)

    def resolve(self, rel: str) -> Path:
        rel_path = Path(rel)
        if ".." in rel_path.parts:
            raise AgentVisibleError(f"path escape attempt: {rel}")
        target = (self.root / rel_path).resolve()
        if not str(target).startswith(str(self.root.resolve())):
            raise AgentVisibleError(f"path escapes worktree: {rel}")
        return target
