"""F4: Weakest-two-features feedback generator for students."""

from __future__ import annotations

from typing import Any


def build_weakest_two_feedback(fluency_feats: dict[str, Any], pron_report: dict[str, Any]) -> tuple[list[dict[str, Any]], str]:
    """Score four core speaking dimensions (0-100), pick the weakest two, and write coaching tips."""
    wpm = float(fluency_feats.get("speech_rate_wpm", 0.0))
    pace_s = 100.0 if 110 <= wpm <= 165 else max(15.0, 100.0 - abs(wpm - 135.0) * 0.9)

    sil_ratio = float(fluency_feats.get("silence_ratio", 0.0))
    pause_cnt = int(fluency_feats.get("pause_count", 0))
    pause_s = max(10.0, 100.0 - sil_ratio * 140.0 - pause_cnt * 4.5)

    fillers = int(fluency_feats.get("filled_pause_count", 0))
    filler_s = max(10.0, 100.0 - fillers * 22.0)

    pron_s = float(pron_report.get("pronunciation_score", 0.0))
    devs = pron_report.get("deviations", [])
    sample_ph = ", ".join(sorted({d["expected"] for d in devs if d.get("expected") and d["expected"] != "—"})[:4])

    dimensions = [
        {
            "feature": "speech_rate",
            "score": round(pace_s, 1),
            "observed": f"{wpm:.1f} WPM",
            "tip": "Aim for a steady exam speaking pace between 110 and 160 words per minute using short practice recordings.",
        },
        {
            "feature": "pause_control",
            "score": round(pause_s, 1),
            "observed": f"{pause_cnt} pauses ({sil_ratio*100:.1f}% silence)",
            "tip": "Group thoughts into clauses and pause briefly only at punctuation rather than mid-sentence.",
        },
        {
            "feature": "filled_pauses",
            "score": round(filler_s, 1),
            "observed": f"{fillers} filler(s)",
            "tip": "Replace hesitation words ('um', 'uh', 'er') with a calm half-second silent breath.",
        },
        {
            "feature": "pronunciation_gop",
            "score": round(pron_s, 1),
            "observed": f"{pron_s:.1f}/100 (PER={pron_report.get('per', 0):.2f})",
            "tip": (
                f"Practice minimal pairs targeting expected phonemes: {sample_ph}."
                if sample_ph
                else "Keep articulating final consonants and stressed vowels clearly."
            ),
        },
    ]
    dimensions.sort(key=lambda d: d["score"])
    weakest_two = dimensions[:2]
    feedback_text = (
        f"Focus areas (weakest two features): "
        f"1) {weakest_two[0]['feature']} ({weakest_two[0]['observed']}, score {weakest_two[0]['score']}/100) — {weakest_two[0]['tip']} "
        f"2) {weakest_two[1]['feature']} ({weakest_two[1]['observed']}, score {weakest_two[1]['score']}/100) — {weakest_two[1]['tip']}"
    )
    return weakest_two, feedback_text
