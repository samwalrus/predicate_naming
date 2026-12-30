"""Isolated subprocess runner for Popper predicate-invention tasks."""

from __future__ import annotations

import dataclasses
import json
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
POPPER_DIR = REPO_ROOT / "third_party" / "Popper"


@dataclasses.dataclass
class PopperRunResult:
    task_dir: str
    solved: bool
    has_invention: bool
    timed_out: bool
    runtime_sec: float
    program_raw: str | None
    score: dict[str, Any] | None
    stdout: str
    stderr: str
    error: str | None = None


_SUBPROCESS_SCRIPT = r"""
import json, sys, time
sys.path.insert(0, sys.argv[1])
kbpath = sys.argv[2]
timeout = float(sys.argv[3])
noisy = sys.argv[4] == "1"

from popper.util import Settings, order_prog, format_rule, prog_has_invention, calc_prog_size
from popper.loop import popper

t0 = time.perf_counter()
settings = Settings(
    kbpath=kbpath,
    bk_file=f"{kbpath}/bk.pl",
    ex_file=f"{kbpath}/exs.pl",
    bias_file=f"{kbpath}/bias.pl",
    timeout=timeout,
    noisy=noisy,
    verbosity=0,
)
prog, score = popper(settings)
elapsed = time.perf_counter() - t0

if prog:
    ordered = order_prog(prog)
    rules = [format_rule(r) for r in ordered]
    has_pi = bool(prog_has_invention(prog))
    tp, fn, tn, fp = score[:4]
    size = score[4] if len(score) > 4 else calc_prog_size(prog)
    prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    result = {
        "solved": True,
        "has_invention": has_pi,
        "runtime_sec": round(elapsed, 3),
        "rules": rules,
        "score": {
            "tp": int(tp),
            "fn": int(fn),
            "tn": int(tn),
            "fp": int(fp),
            "size": int(size),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
        },
    }
else:
    result = {
        "solved": False,
        "has_invention": False,
        "runtime_sec": round(elapsed, 3),
        "rules": [],
        "score": None,
    }

print("__POPPER_RESULT__" + json.dumps(result))
"""


def run_popper_task(
    task_dir: Path,
    timeout_sec: float = 45.0,
    noisy: bool = False,
    python_exe: str | None = None,
) -> PopperRunResult:
    """Run Popper in a fresh subprocess on a directory containing bk.pl, exs.pl, bias.pl."""
    py = python_exe or sys.executable
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            [
                py,
                "-c",
                _SUBPROCESS_SCRIPT,
                str(POPPER_DIR),
                str(task_dir),
                str(timeout_sec),
                "1" if noisy else "0",
            ],
            capture_output=True,
            text=True,
            timeout=timeout_sec + 15.0,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        elapsed = time.perf_counter() - t0
        return PopperRunResult(
            task_dir=str(task_dir),
            solved=False,
            has_invention=False,
            timed_out=True,
            runtime_sec=round(elapsed, 3),
            program_raw=None,
            score=None,
            stdout=exc.stdout or "",
            stderr=exc.stderr or "",
            error=f"Hard timeout after {elapsed:.1f}s",
        )

    elapsed = time.perf_counter() - t0
    marker = "__POPPER_RESULT__"
    payload = None
    for line in reversed(proc.stdout.splitlines()):
        if line.startswith(marker):
            payload = json.loads(line[len(marker) :])
            break

    if payload is None:
        return PopperRunResult(
            task_dir=str(task_dir),
            solved=False,
            has_invention=False,
            timed_out=False,
            runtime_sec=round(elapsed, 3),
            program_raw=None,
            score=None,
            stdout=proc.stdout,
            stderr=proc.stderr,
            error=f"Popper exited with code {proc.returncode} without result payload",
        )

    rules = payload.get("rules", [])
    program_raw = "\n".join(rules) if rules else None
    timed_out = bool(re.search(r"TIMEOUT OF \d+ SECONDS EXCEEDED", proc.stdout + proc.stderr))
    return PopperRunResult(
        task_dir=str(task_dir),
        solved=bool(payload["solved"]),
        has_invention=bool(payload["has_invention"]),
        timed_out=timed_out,
        runtime_sec=float(payload["runtime_sec"]),
        program_raw=program_raw,
        score=payload["score"],
        stdout=proc.stdout,
        stderr=proc.stderr,
    )
