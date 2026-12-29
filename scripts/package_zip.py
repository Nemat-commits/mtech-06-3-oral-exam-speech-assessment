"""Clean candidate ZIP packager for Project 06.3."""
from __future__ import annotations
import argparse, hashlib, subprocess, zipfile
from pathlib import Path

FORBIDDEN_PARTS = (".venv/", "venv/", "node_modules/", "__pycache__/", ".pytest_cache/", ".git/", "data/raw/", "models/cache/")
FORBIDDEN_NAMES = (".env",)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--ref", default="HEAD")
    p.add_argument("--out", type=Path, default=Path("dist/06.3-oral-exam-speech-assessment-candidate.zip"))
    args = p.parse_args()
    root = Path(__file__).resolve().parents[1]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "-C", str(root), "archive", "--format=zip", "-o", str(args.out), args.ref], check=True)
    sz = args.out.stat().st_size
    if sz >= 500 * 1024 * 1024:
        raise RuntimeError(f"ZIP exceeds 500 MB: {sz / (1024*1024):.2f} MB")
    with zipfile.ZipFile(args.out, "r") as zf:
        bad = [n for n in zf.namelist() if any(pt in n.replace("\\", "/") for pt in FORBIDDEN_PARTS) or n.replace("\\", "/").rsplit("/", 1)[-1] in FORBIDDEN_NAMES]
        if bad:
            raise RuntimeError(f"Forbidden ZIP entries: {bad[:10]}")
    print(f"ZIP verified: {args.out} ({sz / (1024*1024):.2f} MB) SHA256={hashlib.sha256(args.out.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
