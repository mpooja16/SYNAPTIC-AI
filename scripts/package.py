"""Package source and research reports using an explicit file allowlist."""
import argparse
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parents[1]
files = [root / name for name in ["README.md", ".env.example", ".gitignore", "pytest.ini",
    "Dockerfile", "compose.yaml", ".dockerignore", ".github/workflows/validation.yml",
    "backend/requirements.txt", "frontend/package.json", "frontend/package-lock.json",
    "frontend/tsconfig.json", "frontend/vite.config.ts", "frontend/playwright.config.mjs", "frontend/eslint.config.mjs", "frontend/index.html", "frontend/public/favicon.svg"]]
files.extend(root / "reports" / name for name in (
    "causal-evaluation.json", "causal-study.json", "governance-evaluation.json",
    "intent-evaluation.json", "lalonde-study.json", "massive-ood.json", "ood-study.json",
    "language-profile-evaluation.json", "experimental-study.json"
) if (root / "reports" / name).is_file())
for folder, suffixes in {
    "backend/synaptic": {".py", ".json", ".sql"},
    "backend/tests": {".py"},
    "frontend/src": {".ts", ".tsx", ".css"},
    "frontend/tests": {".tsx"},
    "frontend/e2e": {".ts", ".mjs"},
    "scripts": {".py"},
    "docs": {".md"},
    "research": {".csv"},
}.items():
    files.extend(p for p in (root / folder).rglob("*") if p.is_file()
                 and p.suffix in suffixes and "__pycache__" not in p.parts)
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output", type=Path, help="New archive path; must not already exist")
args = parser.parse_args()
output = args.output or root / "SYNAPTIC-AI-source.zip"
with ZipFile(output, "x" if args.output else "w", ZIP_DEFLATED) as archive:
    for path in sorted(set(files)):
        archive.write(path, "SYNAPTIC-AI/" + path.relative_to(root).as_posix())
print(f"Packaged {len(set(files))} files: {output}")
