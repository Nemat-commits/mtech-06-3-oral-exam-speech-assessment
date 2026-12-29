"""Bootstrap 06.3 DB + assess all 30 controlled TTS clips with real Whisper tiny.en & export metrics/plots."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from alembic import command
from alembic.config import Config
from sqlalchemy import func, select

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.core.config import get_settings  # noqa: E402
from src.core.db import build_engine, create_session_factory  # noqa: E402
from src.core.db_models import Recording  # noqa: E402
from src.services.oral_service import OralExamService  # noqa: E402


def main() -> None:
    cfg = get_settings()
    ac = Config(str(ROOT / "alembic.ini"))
    ac.set_main_option("script_location", str(ROOT / "alembic"))
    ac.set_main_option("sqlalchemy.url", cfg.database_url)
    command.upgrade(ac, "head")

    manifest_path = Path("data/sample/clips_manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    engine = build_engine(cfg.database_url)
    factory = create_session_factory(engine)
    svc = OralExamService(cfg)

    results_rows: list[dict[str, object]] = []
    with factory() as db:
        already = int(db.scalar(select(func.count(Recording.id))) or 0)
        if already == 0:
            for item in manifest:
                wav = Path("data/sample/audio") / item["filename"]
                det = svc.assess_audio_file(
                    db,
                    audio_path=wav,
                    student_id=f"SYN-{item['clip_id']}",
                    exam_id="ORAL-BENCH-30",
                    expected_text=item["expected_text"],
                    accent_group=item["accent_group"],
                )
                ff = det["scores"]["fluency_features"]
                results_rows.append({
                    "clip_id": item["clip_id"],
                    "accent_group": item["accent_group"],
                    "duration_s": det["duration"],
                    "wer": det["transcript"]["wer"],
                    "transcript": det["transcript"]["text"],
                    "true_pause_count": item["injected_pause_count"],
                    "pred_pause_count": ff["pause_count"],
                    "true_pause_total_s": item["injected_pause_total_s"],
                    "pred_pause_total_s": ff["total_pause_s"],
                    "speech_rate_wpm": ff["speech_rate_wpm"],
                    "fluency_score": det["scores"]["fluency"],
                    "pronunciation_score": det["scores"]["pronunciation"],
                })
    engine.dispose()

    if not results_rows:
        print("DB already populated; skipping re-run.")
        return

    cfg.artifacts_dir.mkdir(parents=True, exist_ok=True)
    csv_path = cfg.artifacts_dir / "eval_30_clips.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(results_rows[0].keys()))
        w.writeheader()
        w.writerows(results_rows)

    wers = [float(r["wer"]) for r in results_rows]
    wer_m = [float(r["wer"]) for r in results_rows if r["accent_group"] == "tts_en_us_male"]
    wer_f = [float(r["wer"]) for r in results_rows if r["accent_group"] == "tts_en_us_female"]
    p_cnt_err = [abs(float(r["pred_pause_count"]) - float(r["true_pause_count"])) for r in results_rows]
    p_dur_err = [abs(float(r["pred_pause_total_s"]) - float(r["true_pause_total_s"])) for r in results_rows]
    true_pd = np.array([float(r["true_pause_total_s"]) for r in results_rows])
    pred_pd = np.array([float(r["pred_pause_total_s"]) for r in results_rows])
    corr_pd = float(np.corrcoef(true_pd, pred_pd)[0, 1]) if np.std(true_pd) > 0 and np.std(pred_pd) > 0 else 0.0

    summary = {
        "clips_evaluated": len(results_rows),
        "asr_model": cfg.whisper_model_name,
        "asr_wer_summary": {
            "mean_wer": round(float(np.mean(wers)), 4),
            "median_wer": round(float(np.median(wers)), 4),
            "male_voice_mean_wer": round(float(np.mean(wer_m)), 4) if wer_m else None,
            "female_voice_mean_wer": round(float(np.mean(wer_f)), 4) if wer_f else None,
        },
        "fluency_validation_30": {
            "pause_count_mae": round(float(np.mean(p_cnt_err)), 3),
            "pause_duration_mae_s": round(float(np.mean(p_dur_err)), 3),
            "pause_duration_pearson_r": round(corr_pd, 4),
            "ground_truth_type": "Exact programmatically injected silence gaps on 30 TTS clips (manual human Praat annotation still pending).",
        },
        "human_examiner_agreement": {
            "status": "PENDING_HUMAN_RATERS",
            "sheet": "data/sample/annotation_sheet_30_recordings.csv",
            "script": "scripts/compute_examiner_agreement.py",
        },
    }
    (cfg.artifacts_dir / "eval_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Export clean evaluation PNG
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.0), dpi=160)
    fig.patch.set_facecolor("#F5F7FA")
    ax1 = axes[0]; ax1.set_facecolor("#FFFFFF")
    ax1.scatter(true_pd, pred_pd, color="#0F5C5C", alpha=0.8, s=42, label="30 clips")
    mx = max(float(np.max(true_pd)), float(np.max(pred_pd)), 1.0) + 0.2
    ax1.plot([0, mx], [0, mx], linestyle="--", color="#486581", label="y = x (exact)")
    ax1.set_xlabel("Injected Ground-Truth Pause (s)"); ax1.set_ylabel("VAD Detected Pause (s)")
    ax1.set_title(f"F2 — Pause Duration (MAE={summary['fluency_validation_30']['pause_duration_mae_s']}s, r={corr_pd:.2f})", fontweight="bold", fontsize=10)
    ax1.grid(True, linestyle=":", color="#CBD2D9"); ax1.legend(fontsize=8)

    ax2 = axes[1]; ax2.set_facecolor("#FFFFFF")
    ax2.bar(["All 30", "Male (David)", "Female (Zira)"], [np.mean(wers)*100, np.mean(wer_m)*100, np.mean(wer_f)*100], color=["#0F5C5C", "#2F6690", "#C47D18"], width=0.52)
    ax2.set_ylabel("Whisper tiny.en WER (%)")
    ax2.set_title("F1 — Word Error Rate by Voice (en-US TTS)", fontweight="bold", fontsize=10)
    ax2.grid(axis="y", linestyle=":", color="#CBD2D9")
    for idx, v in enumerate([np.mean(wers)*100, np.mean(wer_m)*100, np.mean(wer_f)*100]):
        ax2.text(idx, v + 0.4, f"{v:.1f}%", ha="center", fontsize=8.5, fontweight="bold")
    fig.suptitle("Project 06.3 — 30-Clip Oral Exam Automated Evaluation", fontweight="bold", color="#102A43")
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(cfg.artifacts_dir / "eval_summary.png", bbox_inches="tight")
    plt.close(fig)

    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
