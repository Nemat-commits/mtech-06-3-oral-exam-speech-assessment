"""F1: Pretrained Whisper tiny.en transcription + exact Levenshtein word alignment & WER."""

from __future__ import annotations

import re
import threading
from pathlib import Path
from typing import Any

import librosa
import numpy as np
import torch
from transformers import AutoModelForSpeechSeq2Seq, AutoProcessor

_LOCK = threading.RLock()
_CACHE: dict[str, tuple[Any, Any]] = {}


def normalize_words(text: str) -> list[str]:
    return [w for w in re.sub(r"[^a-z0-9'\s]", " ", text.lower()).split() if w]


def align_words_wer(reference: str, hypothesis: str) -> tuple[float, list[dict[str, str]]]:
    """Compute exact Word Error Rate (S+D+I)/N and word-level edit alignment."""
    ref = normalize_words(reference)
    hyp = normalize_words(hypothesis)
    n, m = len(ref), len(hyp)
    if n == 0:
        return (0.0 if m == 0 else 1.0), [{"op": "ins", "ref": "", "hyp": w} for w in hyp]

    dp = [[0] * (m + 1) for _ in range(n + 1)]
    bt: list[list[str]] = [[""] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0] = i
        bt[i][0] = "del"
    for j in range(1, m + 1):
        dp[0][j] = j
        bt[0][j] = "ins"

    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if ref[i - 1] == hyp[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]
                bt[i][j] = "eq"
            else:
                choices = [
                    (dp[i - 1][j - 1] + 1, "sub"),
                    (dp[i - 1][j] + 1, "del"),
                    (dp[i][j - 1] + 1, "ins"),
                ]
                cost, op = min(choices, key=lambda c: c[0])
                dp[i][j] = cost
                bt[i][j] = op

    ops: list[dict[str, str]] = []
    i, j = n, m
    while i > 0 or j > 0:
        op = bt[i][j]
        if op in ("eq", "sub"):
            ops.append({"op": op, "ref": ref[i - 1], "hyp": hyp[j - 1]})
            i -= 1; j -= 1
        elif op == "del":
            ops.append({"op": "del", "ref": ref[i - 1], "hyp": ""})
            i -= 1
        else:
            ops.append({"op": "ins", "ref": "", "hyp": hyp[j - 1]})
            j -= 1
    ops.reverse()
    wer = dp[n][m] / float(n)
    return round(float(wer), 4), ops


def _get_whisper(model_name: str) -> tuple[Any, Any]:
    with _LOCK:
        if model_name not in _CACHE:
            proc = AutoProcessor.from_pretrained(model_name)
            model = AutoModelForSpeechSeq2Seq.from_pretrained(model_name)
            model.eval()
            _CACHE[model_name] = (proc, model)
        return _CACHE[model_name]


def transcribe_audio_whisper(audio_path: Path, model_name: str = "openai/whisper-tiny.en") -> tuple[str, float]:
    """Load audio resampled to 16 kHz mono and transcribe with Whisper CPU."""
    audio, sr = librosa.load(str(audio_path), sr=16000, mono=True)
    duration_s = float(len(audio)) / float(sr) if sr > 0 else 0.0
    if duration_s < 0.25 or float(np.max(np.abs(audio))) < 1e-4:
        return "", round(duration_s, 3)
    proc, model = _get_whisper(model_name)
    inputs = proc(audio, sampling_rate=16000, return_tensors="pt")
    with torch.no_grad():
        gen_ids = model.generate(inputs.input_features, max_new_tokens=160)
    text = proc.batch_decode(gen_ids, skip_special_tokens=True)[0].strip()
    return text, round(duration_s, 3)
