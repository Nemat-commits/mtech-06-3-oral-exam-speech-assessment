"""F2: Adaptive RMS/ZCR voice activity detection and fluency feature extraction."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import librosa
import numpy as np

FILLED_PAUSE_WORDS: frozenset[str] = frozenset({"uh", "um", "erm", "er", "ah", "hmm", "uhm", "mm"})


def extract_fluency_features(
    audio_path: Path,
    transcript: str,
    frame_ms: float = 25.0,
    hop_ms: float = 10.0,
    min_pause_s: float = 0.25,
) -> dict[str, Any]:
    """Extract speech rate (WPM), articulation rate, pause distribution, and filled pauses via VAD."""
    y, sr = librosa.load(str(audio_path), sr=16000, mono=True)
    total_duration_s = float(len(y)) / float(sr) if sr > 0 else 0.0
    if total_duration_s <= 0.0:
        return {
            "duration_s": 0.0,
            "speech_duration_s": 0.0,
            "silence_ratio": 1.0,
            "speech_rate_wpm": 0.0,
            "articulation_rate_wpm": 0.0,
            "pause_count": 0,
            "total_pause_s": 0.0,
            "mean_pause_s": 0.0,
            "max_pause_s": 0.0,
            "filled_pause_count": 0,
            "filled_pauses": [],
            "pause_durations_s": [],
            "fluency_score": 0.0,
        }

    frame_len = max(1, int(sr * frame_ms / 1000.0))
    hop_len = max(1, int(sr * hop_ms / 1000.0))
    rms = librosa.feature.rms(y=y, frame_length=frame_len, hop_length=hop_len)[0]
    noise_floor = float(np.percentile(rms, 15))
    peak_rms = float(np.percentile(rms, 95))
    threshold = max(noise_floor * 2.2, peak_rms * 0.08, 0.004)
    is_speech = rms >= threshold

    # Smooth isolated single-frame glitches
    padded = np.pad(is_speech.astype(np.int32), (1, 1))
    smoothed = (padded[:-2] + padded[1:-1] + padded[2:]) >= 2

    hop_s = hop_len / float(sr)
    # Trim leading/trailing silence when measuring internal speaking pauses
    speech_idx = np.where(smoothed)[0]
    if speech_idx.size == 0:
        speech_dur_s = 0.0
        pause_durations: list[float] = []
    else:
        first_s, last_s = int(speech_idx[0]), int(speech_idx[-1])
        internal = smoothed[first_s : last_s + 1]
        speech_dur_s = float(np.sum(internal)) * hop_s
        pause_durations = []
        run_len = 0
        for flag in internal:
            if not flag:
                run_len += 1
            elif run_len > 0:
                dur = run_len * hop_s
                if dur >= min_pause_s:
                    pause_durations.append(round(dur, 3))
                run_len = 0

    words = [w for w in re.sub(r"[^a-z'\s]", " ", transcript.lower()).split() if w]
    fillers = [w for w in words if w in FILLED_PAUSE_WORDS]
    n_words = len(words)
    speech_rate_wpm = (n_words / total_duration_s) * 60.0 if total_duration_s > 0 else 0.0
    articulation_rate_wpm = (n_words / speech_dur_s) * 60.0 if speech_dur_s > 0.5 else 0.0
    total_pause_s = float(sum(pause_durations))
    silence_ratio = total_pause_s / max(total_duration_s, 1e-6)

    # Transparent rubric fluency score (0-100): ideal English exam pace 110-160 WPM, low pauses & fillers.
    rate_score = 100.0 if 110 <= speech_rate_wpm <= 165 else max(25.0, 100.0 - abs(speech_rate_wpm - 135.0) * 0.85)
    pause_penalty = min(40.0, silence_ratio * 90.0 + len(pause_durations) * 2.2)
    filler_penalty = min(25.0, len(fillers) * 6.5)
    fluency_score = float(np.clip(rate_score - 0.55 * pause_penalty - 0.65 * filler_penalty, 0.0, 100.0))

    return {
        "duration_s": round(total_duration_s, 3),
        "speech_duration_s": round(speech_dur_s, 3),
        "silence_ratio": round(silence_ratio, 4),
        "speech_rate_wpm": round(speech_rate_wpm, 2),
        "articulation_rate_wpm": round(articulation_rate_wpm, 2),
        "pause_count": len(pause_durations),
        "total_pause_s": round(total_pause_s, 3),
        "mean_pause_s": round(float(np.mean(pause_durations)), 3) if pause_durations else 0.0,
        "max_pause_s": round(float(np.max(pause_durations)), 3) if pause_durations else 0.0,
        "filled_pause_count": len(fillers),
        "filled_pauses": fillers,
        "pause_durations_s": pause_durations,
        "fluency_score": round(fluency_score, 2),
    }
