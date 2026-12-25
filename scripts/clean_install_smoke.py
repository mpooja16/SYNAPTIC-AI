"""Check setup from a temporary source copy with fresh dependencies."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import venv

ROOT = Path(__file__).resolve().parents[1]


def main():
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
    if not npm:
        raise SystemExit("npm is required")
    with tempfile.TemporaryDirectory(prefix="synaptic-install-") as directory:
        copy = Path(directory)
        (copy / "backend").mkdir()
        shutil.copytree(ROOT / "backend/synaptic", copy / "backend/synaptic",
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        shutil.copy2(ROOT / "backend/requirements.txt", copy / "backend/requirements.txt")
        (copy / "frontend").mkdir()
        for folder in ("src", "public"):
            shutil.copytree(ROOT / "frontend" / folder, copy / "frontend" / folder)
        for name in ("package.json", "package-lock.json", "index.html", "tsconfig.json",
                     "vite.config.ts", "eslint.config.mjs"):
            shutil.copy2(ROOT / "frontend" / name, copy / "frontend" / name)
        venv.create(copy / ".venv", with_pip=True)
        python = copy / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        commands = [
            ([str(python), "-m", "pip", "install", "-r", "backend/requirements.txt"], copy),
            ([npm, "ci", "--no-audit"], copy / "frontend"),
            ([npm, "run", "build"], copy / "frontend"),
            ([str(python), "-c", "from synaptic.main import app; print(app.title)"], copy / "backend"),
        ]
        for command, cwd in commands:
            subprocess.run(command, cwd=cwd, check=True)
    print("Clean dependency installation, frontend build and API import passed.")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
