"""Run both local development servers until interrupted."""
import os
from pathlib import Path
import subprocess
import sys
import time

root = Path(__file__).resolve().parents[1]
processes = []
try:
    processes.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "synaptic.main:app", "--host", "127.0.0.1", "--port", "8000"], cwd=root/"backend"))
    processes.append(subprocess.Popen(["node", "node_modules/vite/bin/vite.js", "--host", "127.0.0.1"], cwd=root/"frontend"))
    processes.append(subprocess.Popen([sys.executable, "-m", "synaptic.worker"], cwd=root/"backend"))
    while all(p.poll() is None for p in processes):
        time.sleep(1)
    print("A development process exited unexpectedly.", file=sys.stderr)
    sys.exit(1)
except KeyboardInterrupt:
    pass
finally:
    for p in reversed(processes):
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
