"""FastAPI server for Project 06.3 (serving built React frontend + REST API)."""

from __future__ import annotations

import json
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select, text
from sqlalchemy.orm import Session

from src.core.config import Settings, get_settings
from src.core.db import Base, build_engine, create_session_factory
from src.core.db_models import Recording, Score, Transcript
from src.core.errors import AppError, InvalidAudioError, ResourceNotFoundError
from src.core.security import safe_artifact_path
from src.services.oral_service import OralExamService

FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


class OverrideRequest(BaseModel):
    examiner_score: float = Field(ge=0.0, le=100.0)
    reason: str = ""
    examiner_id: str = Field(default="EXAMINER-01", max_length=64)


class SampleAssessRequest(BaseModel):
    clip_filename: str
    student_id: str = "STU-DEMO-01"
    exam_id: str = "ORAL-EXAM-01"


def create_app(settings: Settings | None = None, *, init_schema: bool = False) -> FastAPI:
    cfg = settings or get_settings()
    engine = build_engine(cfg.database_url)
    factory = create_session_factory(engine)
    svc = OralExamService(cfg)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if init_schema:
            Base.metadata.create_all(bind=engine)
        yield
        engine.dispose()

    app = FastAPI(title=cfg.app_name, version=cfg.app_version, lifespan=lifespan)
    app.state.settings = cfg; app.state.engine = engine; app.state.session_factory = factory; app.state.service = svc

    def get_db() -> Any:
        db = factory()
        try:
            yield db
        finally:
            db.close()

    @app.exception_handler(AppError)
    async def _app_err(_r: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content=exc.to_payload())

    @app.middleware("http")
    async def _sec(req: Request, call_next: Any) -> Any:
        resp = await call_next(req)
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "no-referrer"
        return resp

    @app.get("/api/v1/health")
    def health(db: Session = Depends(get_db)) -> dict[str, Any]:
        db.execute(text("SELECT 1"))
        return {
            "status": "ok",
            "db_connected": True,
            "recordings_count": int(db.scalar(select(func.count(Recording.id))) or 0),
            "asr_model": cfg.whisper_model_name,
        }

    @app.get("/api/v1/recordings")
    def list_recordings(db: Session = Depends(get_db)) -> dict[str, Any]:
        recs = db.scalars(select(Recording).order_by(desc(Recording.created_at)).limit(60)).all()
        out = []
        for r in recs:
            tr = db.scalar(select(Transcript).where(Transcript.recording_id == r.id))
            sc = db.scalar(select(Score).where(Score.recording_id == r.id))
            out.append({
                "id": r.id, "student_id": r.student_id, "exam_id": r.exam_id,
                "duration": r.duration, "accent_group": r.accent_group,
                "wer": tr.wer if tr else None,
                "fluency": sc.fluency if sc else None,
                "pronunciation": sc.pronunciation if sc else None,
                "examiner_score": sc.examiner_score if sc else None,
                "override_reason": sc.override_reason if sc else "",
            })
        return {"recordings": out}

    @app.get("/api/v1/recordings/{rec_id}")
    def get_recording(rec_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
        return svc.get_recording_detail(db, rec_id)

    @app.post("/api/v1/recordings/assess", status_code=201)
    async def assess_upload(
        audio: UploadFile = File(...),
        student_id: str = Form("STU-ANON"),
        exam_id: str = Form("ORAL-EXAM-01"),
        expected_text: str = Form(...),
        db: Session = Depends(get_db),
    ) -> dict[str, Any]:
        raw = await audio.read()
        if len(raw) < 100 or len(raw) > 25 * 1024 * 1024:
            raise InvalidAudioError("Uploaded audio must be between 100 bytes and 25 MB.")
        fname = f"upload_{uuid.uuid4().hex[:10]}.wav"
        dest = cfg.audio_storage_dir / fname
        dest.write_bytes(raw)
        return svc.assess_audio_file(db, dest, student_id=student_id, exam_id=exam_id, expected_text=expected_text, accent_group="uploaded_user")

    @app.patch("/api/v1/recordings/{rec_id}/override")
    def override(rec_id: str, payload: OverrideRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
        return svc.override_score(db, rec_id, payload.examiner_score, payload.reason, payload.examiner_id)

    @app.get("/api/v1/evaluation/latest")
    def eval_latest() -> dict[str, Any]:
        p = cfg.artifacts_dir / "eval_results.json"
        if not p.exists():
            raise ResourceNotFoundError("Evaluation not run yet.")
        return json.loads(p.read_text(encoding="utf-8"))

    @app.get("/api/v1/evaluation/artifacts/{filename}")
    def artifact(filename: str) -> FileResponse:
        target = safe_artifact_path(cfg.artifacts_dir, filename)
        if not target.exists():
            raise ResourceNotFoundError(f"Artifact '{filename}' missing.")
        return FileResponse(target, filename=target.name)

    if FRONTEND_DIST.exists():
        assets = FRONTEND_DIST / "assets"
        if assets.exists():
            app.mount("/assets", StaticFiles(directory=str(assets)), name="assets")

        @app.get("/")
        def index() -> FileResponse:
            return FileResponse(FRONTEND_DIST / "index.html")

    return app


app = create_app()
