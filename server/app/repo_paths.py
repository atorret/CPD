from pathlib import Path


def postgresql_dir() -> Path:
    # server/app/repo_paths.py -> server -> repo root
    return Path(__file__).resolve().parents[2] / "postgresql"
