"""Check repository layout and essential ignore rules without reading data."""
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = [
    ".gitignore", "README.md", "requirements.txt", ".env.example",
    "scripts/verify_repository.py",
    "notebooks/00_repository_verification.ipynb",
    "data/raw", "data/processed", "sql/setup", "sql/practice",
    "backups", "reports/figures", "dashboard", "evidence",
]
missing = [item for item in REQUIRED if not (ROOT / item).exists()]
if missing:
    raise SystemExit("Missing required paths: " + ", ".join(missing))

checks = {
    "data/raw/example.csv": True,
    "data/processed/example.csv": True,
    "backups/example.db": True,
    ".env": True,
    ".venv/example.txt": True,
}
for path, expected in checks.items():
    result = subprocess.run(
        ["git", "check-ignore", "--quiet", path], cwd=ROOT, check=False
    )
    if (result.returncode == 0) != expected:
        raise SystemExit(f"Ignore rule check failed: {path}")
print(f"Repository layout OK ({len(REQUIRED)} required paths).")
print(f"Security ignore checks OK ({len(checks)} paths).")
