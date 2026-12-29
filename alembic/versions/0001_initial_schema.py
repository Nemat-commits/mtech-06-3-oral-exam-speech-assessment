"""Initial schema for Project 06.3."""
from __future__ import annotations
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None
JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "recordings",
        sa.Column("id", sa.String(40), primary_key=True),
        sa.Column("student_id", sa.String(64), nullable=False),
        sa.Column("exam_id", sa.String(48), nullable=False),
        sa.Column("audio_ref", sa.String(255), nullable=False),
        sa.Column("duration", sa.Float(), nullable=False),
        sa.Column("expected_text", sa.Text(), nullable=False),
        sa.Column("accent_group", sa.String(40), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "transcripts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("recording_id", sa.String(40), sa.ForeignKey("recordings.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("wer", sa.Float(), nullable=False),
        sa.Column("alignment_json", JSON_TYPE, nullable=False),
        sa.Column("asr_model", sa.String(64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "scores",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("recording_id", sa.String(40), sa.ForeignKey("recordings.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("fluency", sa.Float(), nullable=False),
        sa.Column("pronunciation", sa.Float(), nullable=False),
        sa.Column("examiner_score", sa.Float(), nullable=True),
        sa.Column("feedback", sa.Text(), nullable=False),
        sa.Column("override_reason", sa.Text(), nullable=False),
        sa.Column("examiner_id", sa.String(64), nullable=False),
        sa.Column("weakest_features_json", JSON_TYPE, nullable=False),
        sa.Column("fluency_features_json", JSON_TYPE, nullable=False),
        sa.Column("phoneme_report_json", JSON_TYPE, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("scores")
    op.drop_table("transcripts")
    op.drop_table("recordings")
