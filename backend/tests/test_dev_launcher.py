import runpy
import subprocess
from pathlib import Path

import pytest


def test_launcher_reports_child_failure(monkeypatch):
    class FailedChild:
        def __init__(self, *args, **kwargs):
            pass

        def poll(self):
            return 1

    monkeypatch.setattr(subprocess, "Popen", FailedChild)
    launcher = Path(__file__).resolve().parents[2] / "scripts" / "dev.py"
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(str(launcher), run_name="__main__")
    assert exc.value.code == 1
