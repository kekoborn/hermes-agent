"""TEMPORARY wine2e proof (never merged): does a reaped pid get reused, and what does the
marker's own probe see for a pinned exited pid? Writes to <repo>/dead-pid-proof.txt."""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys

import pytest

from tests.scripts.desktop_update.windows_handoff_support import MARKER_PS1, POWERSHELL, ROOT, _dead_pid


def _reaped_pid() -> int:   # origin/main's helper
    proc = subprocess.Popen([sys.executable, '-c', 'pass'])
    proc.wait()
    return proc.pid


def _reuse_hits(make_dead, rounds: int, spawns: int) -> int:
    hits = 0
    for _ in range(rounds):
        dead = make_dead()
        kids = [subprocess.Popen(['cmd', '/c', 'exit']) for _ in range(spawns)]
        hits += any(k.pid == dead for k in kids)
        for k in kids:
            k.wait()
    return hits


def _probe(pid: int) -> str:
    cmd = (f". '{MARKER_PS1}'; $p = Get-Process -Id {pid} -ErrorAction SilentlyContinue; "
           f"$r = Get-LiveProcessCt {pid} -Fresh; "
           "'listed=' + [bool]$p + ' alive=' + $r.Alive + ' ct=' + $r.Ct")
    return subprocess.run([POWERSHELL, '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', cmd],
                          capture_output=True, text=True, timeout=120, check=False).stdout.strip()


@pytest.mark.platforms('windows')
def test_reaped_pid_reuse_vs_pinned() -> None:
    rounds, spawns = 60, 64
    reaped = _reuse_hits(_reaped_pid, rounds, spawns)
    pinned = _reuse_hits(_dead_pid, rounds, spawns)
    probe = _probe(_dead_pid())
    Path(ROOT / 'dead-pid-proof.txt').write_text(
        f'rounds={rounds} spawns/round={spawns} reaped_reused={reaped} pinned_reused={pinned} pinned_probe=[{probe}]\n',
        encoding='utf-8')
    assert pinned == 0
