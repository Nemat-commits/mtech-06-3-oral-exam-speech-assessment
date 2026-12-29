"""Orchestration service for Project 06.3 (F1-F4 assessment + mandatory-reason override)."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from src.core.config import Settings
from src.core.db_models import Recording, Score, Transcript
from src.core.errors import InvalidAudioError, OverrideReasonRequiredError, ResourceNotFoundError
from src.speech.asr_align import align_words_wer, transcribe_audio_whisper
from src.speech.feedback import build_weakest_two_feedback
from src.speech.fluency_vad import extract_fluency_features
from src.speech.pronunciation_gop import score_pronunciation_gop


class OralExamService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.audio_dir = settings.audio_storage_dir
        self.audio_dir.mkdir(parents=True, exist_ok=True)

    def assess_audio_file(
        self,
        session: Session,
        audio_path: Path,
        student_id: str,
        exam_id: str,
        expected_text: str,
        accent_group: str = "tts_en_us",
        override_transcript: str | None = None,
    ) -> dict[str, Any]:
        if not audio_path.exists() or audio_path.stat().st_size < 100:
            raise InvalidAudioError("Audio file is missing, empty, or too small to analyze.")
        if not expected_text.strip():
            raise InvalidAudioError("expected_text must not be empty.")

        if override_transcript is not None:
            hyp_text = override_transcript
            import soundfile as sf
            info = sf.info(str(audio_path))
            duration_s = round(float(info.duration), 3)
            asr_label = "provided_transcript"
        else:
            try:
                hyp_text, duration_s = transcribe_audio_whisper(audio_path, self.settings.whisper_model_name)
                asr_label = self.settings.whisper_model_name
            except Exception as exc:
                raise InvalidAudioError(f"Could not decode/transcribe audio file: {exc}") from exc

        wer, alignment = align_words_wer(expected_text, hyp_text)
        fluency_feats = extract_fluency_features(audio_path, hyp_text or expected_text)
        pron_rep = score_pronunciation_gop(expected_text, hyp_text)
        weakest_two, feedback = build_weakest_two_feedback(fluency_feats, pron_rep)

        rec_id = f"REC-{uuid.uuid4().hex[:8].upper()}"
        session.add(
            Recording(
                id=rec_id,
                student_id=student_id.strip()[:64],
                exam_id=exam_id.strip()[:48],
                audio_ref=audio_path.name,
                duration=duration_s,
                expected_text=expected_text.strip(),
                accent_group=accent_group,
            )
        )
        session.flush()
        session.add(
            Transcript(
                recording_id=rec_id,
                text=hyp_text,
                wer=wer,
                alignment_json=alignment,
                asr_model=asr_label,
            )
        )
        session.add(
            Score(
                recording_id=rec_id,
                fluency=fluency_feats["fluency_score"],
                pronunciation=pron_rep["pronunciation_score"],
                examiner_score=None,
                feedback=feedback,
                override_reason="",
                examiner_id="",
                weakest_features_json=weakest_two,
                fluency_features_json=fluency_feats,
                phoneme_report_json=pron_rep,
            )
        )
        session.commit()
        return self.get_recording_detail(session, rec_id)

    def get_recording_detail(self, session: Session, rec_id: str) -> dict[str, Any]:
        rec = session.get(Recording, rec_id)
        if not rec:
            raise ResourceNotFoundError(f"Recording '{rec_id}' not found.")
        tr = session.scalar(select(Transcript).where(Transcript.recording_id == rec_id))
        sc = session.scalar(select(Score).where(Score.recording_id == rec_id))
        return {
            "id": rec.id,
            "student_id": rec.student_id,
            "exam_id": rec.exam_id,
            "audio_ref": rec.audio_ref,
            "duration": rec.duration,
            "expected_text": rec.expected_text,
            "accent_group": rec.accent_group,
            "transcript": {"text": tr.text, "wer": tr.wer, "alignment": tr.alignment_json, "asr_model": tr.asr_model} if tr else None,
            "scores": {
                "fluency": sc.fluency,
                "pronunciation": sc.pronunciation,
                "examiner_score": sc.examiner_score,
                "override_reason": sc.override_reason,
                "examiner_id": sc.examiner_id,
                "feedback": sc.feedback,
                "weakest_two": sc.weakest_features_json,
                "fluency_features": sc.fluency_features_json,
                "phoneme_report": sc.phoneme_report_json,
            } if sc else None,
        }

    def override_score(self, session: Session, rec_id: str, examiner_score: float, reason: str, examiner_id: str) -> dict[str, Any]:
        cleaned_reason = (reason or "").strip()
        if len(cleaned_reason) < 5:
            raise OverrideReasonRequiredError(
                "Examiner override requires a written reason (minimum 5 characters).",
                details={"recording_id": rec_id, "reason_length": len(cleaned_reason), "min_length": 5},
            )
        sc = session.scalar(select(Score).where(Score.recording_id == rec_id))
        if not sc:
            raise ResourceNotFoundError(f"Score record for recording '{rec_id}' not found.")
        sc.examiner_score = round(float(examiner_score), 2)
        sc.override_reason = cleaned_reason
        sc.examiner_id = examiner_id.strip()[:64] or "EXAMINER-01"
        sc.updated_at = datetime.now(timezone.utc)
        session.commit()
        return self.get_recording_detail(session, rec_id)
