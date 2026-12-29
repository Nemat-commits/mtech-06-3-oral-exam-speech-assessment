"""Compute agreement between two real human examiners and the model once filled in.

Usage:
  python scripts/compute_examiner_agreement.py --sheet data/sample/annotation_sheet_30_recordings.csv
Refuses to fabricate scores when rows are blank.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np
from scipy.stats import pearsonr
from sklearn.metrics import cohen_kappa_score


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--sheet", type=Path, default=Path("data/sample/annotation_sheet_30_recordings.csv"))
    args = p.parse_args()
    rows = list(csv.DictReader(args.sheet.open("r", encoding="utf-8")))
    complete = [
        r for r in rows
        if r.get("examiner_1_fluency_0_100") and r.get("examiner_2_fluency_0_100")
        and r.get("examiner_1_pronunciation_0_100") and r.get("examiner_2_pronunciation_0_100")
    ]
    if len(complete) < 5:
        print(json.dumps({
            "status": "PENDING_HUMAN_RATERS",
            "completed_rows": len(complete),
            "total_rows": len(rows),
            "message": "Populate both human examiner columns in annotation_sheet_30_recordings.csv to compute real Cohen's QWK and Pearson r.",
        }, indent=2))
        return

    out = {}
    for trait in ("fluency", "pronunciation"):
        e1 = np.array([float(r[f"examiner_1_{trait}_0_100"]) for r in complete])
        e2 = np.array([float(r[f"examiner_2_{trait}_0_100"]) for r in complete])
        r_val, p_val = pearsonr(e1, e2)
        qwk = cohen_kappa_score(np.rint(e1 / 10.0).astype(int), np.rint(e2 / 10.0).astype(int), weights="quadratic")
        out[trait] = {"n": len(complete), "pearson_r": round(float(r_val), 4), "p_value": round(float(p_val), 4), "qwk_10pt_bins": round(float(qwk), 4)}
    print(json.dumps({"status": "COMPUTED", "agreement": out}, indent=2))


if __name__ == "__main__":
    main()
