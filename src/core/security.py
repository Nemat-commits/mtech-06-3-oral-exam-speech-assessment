from __future__ import annotations
from pathlib import Path
from src.core.errors import InvalidRequestError

ALLOWED_ARTIFACTS: frozenset[str] = frozenset({"eval_summary.png", "eval_results.json", "eval_30_clips.csv", "annotation_sheet_30_recordings.csv"})


def safe_artifact_path(artifacts_dir: Path, filename: str) -> Path:
    if filename not in ALLOWED_ARTIFACTS or "/" in filename or "\\" in filename or ".." in filename:
        raise InvalidRequestError("Artifact not allowed.", details={"allowed": sorted(ALLOWED_ARTIFACTS)})
    base = artifacts_dir.resolve()
    target = (base / filename).resolve()
    if target.parent != base:
        raise InvalidRequestError("Invalid path.")
    return target
