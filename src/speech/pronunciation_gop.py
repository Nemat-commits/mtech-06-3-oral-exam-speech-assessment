"""F3: Phoneme alignment (CMUdict ARPAbet + Needleman-Wunsch) and GOP proxy scoring."""

from __future__ import annotations

import re
from typing import Any

import cmudict

_CMU: dict[str, list[list[str]]] | None = None


def _get_cmu() -> dict[str, list[list[str]]]:
    global _CMU
    if _CMU is None:
        _CMU = cmudict.dict()
    return _CMU


def _strip_stress(phoneme: str) -> str:
    return re.sub(r"[0-9]", "", phoneme)


def text_to_phonemes(text: str) -> list[str]:
    """Convert English text into stress-stripped ARPAbet phoneme sequence via CMUdict + fallback."""
    cmu = _get_cmu()
    words = [w for w in re.sub(r"[^a-z'\s]", " ", text.lower()).split() if w]
    phones: list[str] = []
    for w in words:
        entries = cmu.get(w)
        if entries:
            phones.extend(_strip_stress(p) for p in entries[0])
        else:
            # Simple grapheme fallback for OOV words (kept explicit & marked).
            for ch in w:
                if ch in "aeiou":
                    phones.append("AH")
                elif ch.isalpha():
                    phones.append(ch.upper())
    return phones


def score_pronunciation_gop(reference_text: str, hypothesis_text: str) -> dict[str, Any]:
    """Align recognised vs. reference phonemes and compute Goodness-of-Pronunciation (GOP) proxy.

    Note: Uses CMUdict + Needleman-Wunsch phoneme edit alignment (transparent CPU-friendly proxy).
    Upgrading to frame-level acoustic log-posterior GOP via wav2vec2 forced alignment is noted in ADR-003.
    """
    ref_p = text_to_phonemes(reference_text)
    hyp_p = text_to_phonemes(hypothesis_text)
    n, m = len(ref_p), len(hyp_p)
    if n == 0:
        return {"pronunciation_score": 0.0, "per": 1.0, "ref_phoneme_count": 0, "deviations": [], "method": "cmudict_nw_gop_proxy"}

    dp = [[0] * (m + 1) for _ in range(n + 1)]
    bt = [[""] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0] = i; bt[i][0] = "del"
    for j in range(1, m + 1):
        dp[0][j] = j; bt[0][j] = "ins"
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if ref_p[i - 1] == hyp_p[j - 1]:
                dp[i][j] = dp[i - 1][j - 1]; bt[i][j] = "eq"
            else:
                cost, op = min(
                    [(dp[i - 1][j - 1] + 1, "sub"), (dp[i - 1][j] + 1, "del"), (dp[i][j - 1] + 1, "ins")],
                    key=lambda x: x[0],
                )
                dp[i][j] = cost; bt[i][j] = op

    deviations: list[dict[str, str]] = []
    i, j = n, m
    matches = 0
    while i > 0 or j > 0:
        op = bt[i][j]
        if op == "eq":
            matches += 1; i -= 1; j -= 1
        elif op == "sub":
            deviations.append({"op": "sub", "expected": ref_p[i - 1], "observed": hyp_p[j - 1]})
            i -= 1; j -= 1
        elif op == "del":
            deviations.append({"op": "del", "expected": ref_p[i - 1], "observed": "—"})
            i -= 1
        else:
            deviations.append({"op": "ins", "expected": "—", "observed": hyp_p[j - 1]})
            j -= 1
    deviations.reverse()

    per = dp[n][m] / float(n)
    gop_score = max(0.0, min(100.0, (1.0 - min(per, 1.0)) * 100.0))
    return {
        "pronunciation_score": round(gop_score, 2),
        "per": round(float(per), 4),
        "match_rate": round(matches / float(n), 4),
        "ref_phoneme_count": n,
        "hyp_phoneme_count": m,
        "deviations": deviations[:30],
        "method": "cmudict_needleman_wunsch_gop_proxy",
    }
