"""ORM models preserving exact Brief Section 6 columns: recordings, transcripts, scores."""

from __future__ import annotations
from datetime import datetime, timezone
from typing import Any
from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from src.core.db import Base

JSON_TYPE = JSON().with_variant(JSONB(), "postgresql")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Recording(Base):
    """Brief Table 1: recordings(id, student_id, exam_id, audio_ref, duration)."""

    __tablename__ = "recordings"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    student_id: Mapped[str] = mapped_column(String(64), nullable=False)
    exam_id: Mapped[str] = mapped_column(String(48), nullable=False)
    audio_ref: Mapped[str] = mapped_column(String(255), nullable=False)
    duration: Mapped[float] = mapped_column(Float, nullable=False)
    expected_text: Mapped[str] = mapped_column(Text, nullable=False)
    accent_group: Mapped[str] = mapped_column(String(40), nullable=False, default="tts_en_us")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class Transcript(Base):
    """Brief Table 2: transcripts(recording_id, text, wer)."""

    __tablename__ = "transcripts"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recording_id: Mapped[str] = mapped_column(ForeignKey("recordings.id", ondelete="CASCADE"), nullable=False, unique=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    wer: Mapped[float] = mapped_column(Float, nullable=False)
    alignment_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON_TYPE, nullable=False, default=list)
    asr_model: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)


class Score(Base):
    """Brief Table 3: scores(recording_id, fluency, pronunciation, examiner_score, feedback)."""

    __tablename__ = "scores"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recording_id: Mapped[str] = mapped_column(ForeignKey("recordings.id", ondelete="CASCADE"), nullable=False, unique=True)
    fluency: Mapped[float] = mapped_column(Float, nullable=False)
    pronunciation: Mapped[float] = mapped_column(Float, nullable=False)
    examiner_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    feedback: Mapped[str] = mapped_column(Text, nullable=False, default="")
    override_reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    examiner_id: Mapped[str] = mapped_column(String(64), nullable=False, default="")
    weakest_features_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON_TYPE, nullable=False, default=list)
    fluency_features_json: Mapped[dict[str, Any]] = mapped_column(JSON_TYPE, nullable=False, default=dict)
    phoneme_report_json: Mapped[dict[str, Any]] = mapped_column(JSON_TYPE, nullable=False, default=dict)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_utcnow)
