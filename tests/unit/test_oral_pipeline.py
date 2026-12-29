"""Unit & integration tests for Project 06.3 (WER, VAD, GOP, feedback, mandatory-reason override)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient

from src.api.main import create_app
from src.core.config import Settings
from src.core.db import Base
from src.speech.asr_align import align_words_wer
from src.speech.feedback import build_weakest_two_feedback
from src.speech.fluency_vad import extract_fluency_features
from src.speech.pronunciation_gop import score_pronunciation_gop


def test_wer_and_phoneme_gop_exactness() -> None:
    wer, ops = align_words_wer("the quick brown fox", "the fast brown fox")
    assert wer == pytest.approx(0.25)
    assert any(o["op"] == "sub" for o in ops)

    perfect = score_pronunciation_gop("renewable energy", "renewable energy")
    assert perfect["pronunciation_score"] == 100.0
    assert perfect["per"] == 0.0

    imperfect = score_pronunciation_gop("renewable energy", "readable energy")
    assert imperfect["pronunciation_score"] < 100.0
    assert len(imperfect["deviations"]) >= 1


def test_vad_detects_injected_pause_and_feedback_picks_weakest_two(tmp_path: Path) -> None:
    sr = 16000
    t = np.linspace(0, 1.0, sr, endpoint=False)
    speech = 0.25 * np.sin(2 * np.pi * 220 * t)
    pause = np.zeros(int(0.8 * sr))
    wav = tmp_path / "vad_test.wav"
    sf.write(str(wav), np.concatenate([speech, pause, speech]).astype(np.float32), sr)

    feats = extract_fluency_features(wav, "one two um three four five")
    assert feats["pause_count"] == 1
    assert 0.65 <= feats["total_pause_s"] <= 0.95
    assert feats["filled_pause_count"] == 1

    weak2, text = build_weakest_two_feedback(feats, {"pronunciation_score": 52.0, "per": 0.48, "deviations": [{"expected": "TH"}]})
    assert len(weak2) == 2
    assert "weakest two features" in text.lower()


def test_api_override_requires_reason_422_and_persists_valid_override(tmp_path: Path) -> None:
    sr = 16000
    t = np.linspace(0, 1.2, int(1.2 * sr), endpoint=False)
    wav = tmp_path / "dummy.wav"
    sf.write(str(wav), (0.2 * np.sin(2 * np.pi * 260 * t)).astype(np.float32), sr)

    cfg = Settings(
        app_env="test",
        database_url=f"sqlite:///{(tmp_path / 'oral.db').as_posix()}",
        audio_storage_dir=tmp_path / "audio",
        artifacts_dir=tmp_path / "artifacts",
    )
    app = create_app(settings=cfg, init_schema=True)
    Base.metadata.create_all(bind=app.state.engine)
    with app.state.session_factory() as db:
        det = app.state.service.assess_audio_file(
            db, wav, "STU-1", "EXAM-1", "renewable energy works", override_transcript="renewable energy works"
        )
        rec_id = det["id"]

    with TestClient(app) as client:
        assert client.get("/api/v1/health").status_code == 200
        # Failure case (Section 16): empty override reason -> HTTP 422
        bad = client.patch(f"/api/v1/recordings/{rec_id}/override", json={"examiner_score": 90, "reason": "  "})
        assert bad.status_code == 422
        assert bad.json()["error_code"] == "OVERRIDE_REASON_REQUIRED"

        # Valid override stored with reason
        ok = client.patch(
            f"/api/v1/recordings/{rec_id}/override",
            json={"examiner_score": 88.5, "reason": "Clear intonation and accurate stress", "examiner_id": "EX-02"},
        )
        assert ok.status_code == 200
        assert ok.json()["scores"]["examiner_score"] == 88.5
        assert ok.json()["scores"]["override_reason"] == "Clear intonation and accurate stress"

        # Path traversal blocked
        assert client.get("/api/v1/evaluation/artifacts/config.py").status_code == 400
