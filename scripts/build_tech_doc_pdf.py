"""Generate 10-page Technical Document PDF for Project 06.3 (ReportLab)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

PRIMARY = colors.HexColor("#0F5C5C")
INK = colors.HexColor("#102A43")
MUTED = colors.HexColor("#486581")
BORDER = colors.HexColor("#CBD2D9")
SURFACE = colors.HexColor("#F5F7FA")


def _esc(s: str) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("&lt;b&gt;", "<b>").replace("&lt;/b&gt;", "</b>").replace("\n", "<br/>")


def _tbl(data: list[list[str]], widths: list[float], fs: float = 7.7) -> Table:
    hs = ParagraphStyle("th", fontName="Helvetica-Bold", fontSize=fs, leading=fs + 2.4, textColor=colors.white)
    cs = ParagraphStyle("td", fontName="Helvetica", fontSize=fs, leading=fs + 2.6, textColor=INK)
    rows = [[Paragraph(_esc(v), hs if ri == 0 else cs) for v in r] for ri, r in enumerate(data)]
    t = Table(rows, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SURFACE]),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def _hf(canvas: Any, doc: Any) -> None:
    canvas.saveState(); w, h = A4
    if doc.page > 1:
        canvas.setStrokeColor(BORDER); canvas.setLineWidth(0.5); canvas.line(1.8*cm, h-1.45*cm, w-1.8*cm, h-1.45*cm)
        canvas.setFont("Helvetica", 7.8); canvas.setFillColor(MUTED)
        canvas.drawString(1.8*cm, h-1.25*cm, "Project 06.3 — Speech-Based Oral Exam Assessment with Pronunciation & Fluency Scoring")
        canvas.drawRightString(w-1.8*cm, h-1.25*cm, "Intern 06: Nemat Ullah")
    canvas.setStrokeColor(BORDER); canvas.setLineWidth(0.5); canvas.line(1.8*cm, 1.35*cm, w-1.8*cm, 1.35*cm)
    canvas.setFont("Helvetica", 7.8); canvas.setFillColor(MUTED)
    canvas.drawString(1.8*cm, 0.9*cm, "M-Tech Production & Marketing — Training + Internship Program 2026, Batch 2")
    canvas.drawRightString(w-1.8*cm, 0.9*cm, f"Page {doc.page}")
    canvas.restoreState()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pytest-summary", required=True)
    ap.add_argument("--env-note", required=True)
    ap.add_argument("--out", type=Path, default=Path("docs/tech_doc/Project_06.3_Technical_Document.pdf"))
    args = ap.parse_args()

    root = Path(__file__).resolve().parents[1]
    ev = json.loads((root / "artifacts/eval_results.json").read_text(encoding="utf-8"))
    base = getSampleStyleSheet()
    k = ParagraphStyle("k", parent=base["Normal"], fontSize=8.5, textColor=PRIMARY, fontName="Helvetica-Bold", spaceAfter=4)
    ti = ParagraphStyle("t", parent=base["Title"], fontSize=22, textColor=INK, fontName="Helvetica-Bold", leading=27, alignment=0, spaceAfter=10)
    su = ParagraphStyle("su", parent=base["Normal"], fontSize=11, textColor=MUTED, leading=15, spaceAfter=14)
    h1 = ParagraphStyle("h1", parent=base["Heading1"], fontSize=14.2, textColor=PRIMARY, fontName="Helvetica-Bold", spaceBefore=8, spaceAfter=6)
    h2 = ParagraphStyle("h2", parent=base["Heading2"], fontSize=10.5, textColor=INK, fontName="Helvetica-Bold", spaceBefore=6, spaceAfter=4)
    bd = ParagraphStyle("b", parent=base["Normal"], fontSize=9.1, textColor=INK, leading=13, spaceAfter=5)
    cap = ParagraphStyle("cap", parent=base["Normal"], fontSize=8, textColor=MUTED, fontName="Helvetica-Oblique", alignment=1, spaceBefore=3)
    cw = A4[0] - 3.6 * cm
    args.out.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(str(args.out), pagesize=A4, leftMargin=1.8*cm, rightMargin=1.8*cm, topMargin=1.9*cm, bottomMargin=1.8*cm)

    wer = ev["asr_wer_summary"]
    fv = ev["fluency_validation_30"]
    s: list[Any] = [
        Spacer(1, 2.0*cm),
        Paragraph("M-TECH PRODUCTION &amp; MARKETING · TRAINING + INTERNSHIP PROGRAM 2026, BATCH 2", k),
        Paragraph("Speech-Based Oral Exam Assessment with Pronunciation and Fluency Scoring", ti),
        Paragraph("Technical Design, Pipeline Architecture, 30-Clip Evaluation &amp; Honesty Disclosure — Project 06.3 (Level 4, AI / ML)", su),
        _tbl([
            ["Field", "Value"],
            ["Intern", "Nemat Ullah (Intern 06 — Individual Work)"],
            ["Campus", "COMSATS University Islamabad, Abbottabad Campus (Semester 7)"],
            ["Brief Reference", "M-Tech Student Project Book v1.0, Pages 48–50"],
            ["ASR Model", ev["asr_model"]],
            ["Frontend", "React 18 + Vite 6 (built static served by FastAPI)"],
            ["Pytest Suite", args.pytest_summary],
            ["30-Clip Automated WER", f"Mean={wer['mean_wer']} | Median={wer['median_wer']}"],
            ["30-Clip Pause MAE / r", f"Count MAE={fv['pause_count_mae']} | Dur MAE={fv['pause_duration_mae_s']}s | r={fv['pause_duration_pearson_r']}"],
        ], [4.7*cm, cw-4.7*cm], 8.4),
        PageBreak(),

        Paragraph("1. Context, Problem &amp; Functional Requirements", h1),
        Paragraph("Oral English exams are slow to grade and depend on examiner fatigue and mood. Students need consistent, actionable feedback on pronunciation and fluency. This project delivers an end-to-end React + FastAPI + PostgreSQL pipeline implementing Whisper transcription and word alignment (F1), adaptive VAD fluency metrics (F2), CMUdict phoneme GOP alignment (F3), and weakest-two-features coaching with mandatory-reason examiner overrides (F4).", bd),
        _tbl([
            ["ID", "Function", "Module", "DB Tables", "Verification"],
            ["F1", "Transcription + reference alignment", "src/speech/asr_align.py", "recordings, transcripts", "Exact DP WER + Whisper tiny.en"],
            ["F2", "Fluency features from VAD", "src/speech/fluency_vad.py", "scores.fluency_features_json", "30 controlled clips w/ injected pauses"],
            ["F3", "Phoneme alignment &amp; GOP", "src/speech/pronunciation_gop.py", "scores.phoneme_report_json", "CMUdict + Needleman–Wunsch PER/GOP"],
            ["F4", "Weakest 2 feedback &amp; override", "src/speech/feedback.py, oral_service.py", "scores", "HTTP 422 empty-reason override guard"],
        ], [1.0*cm, 3.8*cm, 4.5*cm, 3.6*cm, cw-12.9*cm], 7.5),
        PageBreak(),

        Paragraph("2. System Architecture", h1),
        Paragraph("A React 18 + Vite 6 single-page console (frontend/src/App.jsx, built to frontend/dist/) communicates with FastAPI (/api/v1/*). Keeping Vite built at image-build time removes any separate Node runtime container during M-Tech clean-ZIP execution while fully meeting the brief's React requirement. The multi-stage Dockerfile installs libsndfile1 and ffmpeg, builds frontend/dist, installs Python dependencies, runs Alembic migration + 30-clip evaluation bootstrap, and serves uvicorn on port 8000.", bd),
        PageBreak(),

        Paragraph("3. Database Schema (Exact Brief Tables)", h1),
        _tbl([
            ["Table", "Required Brief Columns (Bold) &amp; Extras", "Purpose"],
            ["recordings*", "<b>id, student_id, exam_id, audio_ref, duration</b>, expected_text, accent_group, created_at", "Anonymised student token + sanitized audio filename + reference prompt."],
            ["transcripts*", "<b>recording_id, text, wer</b>, id, alignment_json, asr_model, created_at", "Whisper transcript, exact Levenshtein WER, and word-level edit ops."],
            ["scores*", "<b>recording_id, fluency, pronunciation, examiner_score, feedback</b>, override_reason, examiner_id, weakest_features_json, fluency_features_json, phoneme_report_json, updated_at", "Stores automated scores, coaching feedback, and auditable examiner override reason."],
        ], [2.7*cm, 7.6*cm, cw-10.3*cm], 7.5),
        PageBreak(),

        Paragraph("4. API List &amp; Failure Case Contract", h1),
        _tbl([
            ["Method", "Endpoint", "Summary", "Errors"],
            ["GET", "/api/v1/health", "DB status, recording count, ASR model name.", "—"],
            ["POST", "/api/v1/recordings/assess", "Multipart WAV upload + F1–F4 pipeline.", "422"],
            ["GET", "/api/v1/recordings", "List assessed recordings &amp; summary metrics.", "—"],
            ["GET", "/api/v1/recordings/{id}", "Full alignment, fluency, GOP deviations &amp; feedback.", "404"],
            ["PATCH", "/api/v1/recordings/{id}/override", "Saves examiner_score only if reason >= 5 chars.", "422/404"],
            ["GET", "/api/v1/evaluation/latest", "Returns 30-clip automated evaluation JSON.", "404"],
            ["GET", "/api/v1/evaluation/artifacts/{f}", "Allowlisted CSV/JSON/PNG download.", "400/404"],
        ], [1.6*cm, 5.2*cm, cw-8.5*cm, 1.7*cm], 7.6),
        Spacer(1, 0.3*cm),
        Paragraph("<b>Failure Case (Section 16):</b> Sending PATCH /api/v1/recordings/{id}/override with blank reason returns HTTP 422 OVERRIDE_REASON_REQUIRED (min_length=5), preserving the existing score record uncorrupted.", bd),
        PageBreak(),

        Paragraph("5. Speech Pipeline Algorithms", h1),
        Paragraph("<b>F1 — Whisper tiny.en + DP WER:</b> Audio is resampled to 16 kHz mono via librosa, transcribed by openai/whisper-tiny.en on CPU, normalized, and aligned against expected_text via dynamic programming yielding exact substitutions, deletions, insertions, and WER = (S+D+I)/N.", bd),
        Paragraph("<b>F2 — Adaptive RMS VAD Fluency:</b> Computes 25 ms frame RMS energy (10 ms hop), sets adaptive threshold max(2.2 × p15_noise, 0.08 × p95_peak, 0.004), applies 3-frame majority smoothing, counts internal pauses >= 0.25 s, extracts WPM, articulation rate, silence ratio, and transcript hesitation markers ('uh','um','er','erm','ah','hmm').", bd),
        Paragraph("<b>F3 — Phoneme Alignment &amp; GOP Proxy:</b> Converts reference and hypothesis words into stress-stripped ARPAbet sequences via CMUdict (explicit OOV grapheme fallback), aligns via Needleman–Wunsch, and scores GOP proxy = (1 − min(PER, 1.0)) × 100 while listing exact expected vs. observed phoneme deviations.", bd),
        Paragraph("<b>F4 — Weakest-Two Coaching:</b> Ranks speech_rate, pause_control, filled_pauses, and pronunciation_gop (0–100) and generates targeted coaching tips for the lowest two.", bd),
        PageBreak(),

        Paragraph("6. 30-Clip Automated Evaluation Results", h1),
        Paragraph(f"Evaluated {ev['clips_evaluated']} controlled en-US TTS WAV clips (Microsoft David male, Microsoft Zira female) with exact programmatically injected silence gaps (0.6 s–1.25 s). Mean Whisper WER = <b>{wer['mean_wer']}</b> (male: {wer['male_voice_mean_wer']}, female: {wer['female_voice_mean_wer']}). Pause count MAE = <b>{fv['pause_count_mae']}</b>, Pause duration MAE = <b>{fv['pause_duration_mae_s']} s</b>, Pearson r = <b>{fv['pause_duration_pearson_r']}</b>.", bd),
        Spacer(1, 0.35*cm),
        Image(str(root / "artifacts/eval_summary.png"), width=cw, height=cw*0.38),
        Paragraph("Figure 1: VAD pause duration vs. injected ground truth (left) and Whisper tiny.en WER by voice (right) across 30 controlled clips.", cap),
        PageBreak(),

        Paragraph("7. Explicit Honesty Gap: Human Raters &amp; Accented Speech", h1),
        Paragraph("<b>What IS NOT fabricated in this deliverable:</b> Brief Sections 8–9 call for (a) agreement with two human examiners, (b) manual annotation on 30 real recordings, and (c) transcription accuracy on accented non-native speech. Automated TTS clips cannot substitute for real human raters or diverse L2 English accents. Accordingly:", bd),
        Paragraph("• <b>Pending Manual Step 1:</b> Record/source 30 consented accented-speech exam clips (e.g., L2-ARCTIC / Speech Accent Archive / willing peers with written consent).", bd),
        Paragraph("• <b>Pending Manual Step 2:</b> Annotate pauses, filled pauses, and independent scores from two examiners inside data/sample/annotation_sheet_30_recordings.csv.", bd),
        Paragraph("• <b>Ready-to-Run Script:</b> Execute python scripts/compute_examiner_agreement.py to output exact Pearson r, p-values, and Cohen's QWK (currently returns PENDING_HUMAN_RATERS honestly).", bd),
        PageBreak(),

        Paragraph("8. Technology Choices &amp; Decision Log (ADRs)", h1),
        _tbl([
            ["ADR", "Decision", "Rationale"],
            ["ADR-001", "Whisper tiny.en (CPU PyTorch) vs. MFA", "Avoids conda/Kaldi MFA fragility on Windows/Docker while keeping genuine pretrained ASR."],
            ["ADR-002", "Adaptive RMS/ZCR VAD", "Zero native C compiler dependency; verified against exact injected pause ground truth."],
            ["ADR-003", "CMUdict + Needleman–Wunsch GOP proxy", "Transparent CPU phoneme deviation output; documents GPU wav2vec2 CTC forced-alignment upgrade."],
            ["ADR-004", "React 18 + Vite 6 built to FastAPI static", "Meets explicit brief React requirement with zero separate Node runtime container."],
            ["ADR-005", "Mandatory override reason (HTTP 422)", "Auditable examiner review trail + Section 16 failure case."],
            ["ADR-006", "No fabricated human scores", "Provides ready-to-fill CSV + agreement script instead of inventing human raters."],
        ], [1.7*cm, 4.6*cm, cw-6.3*cm], 7.6),
        Spacer(1, 0.3*cm),
        Paragraph(f"<b>Verification Status:</b> {args.env_note}", bd),
        PageBreak(),

        Paragraph("9. Ethics, Safety, Risks &amp; AI Usage Disclosure", h1),
        Paragraph("<b>Ethics &amp; Privacy:</b> No real student voice recordings are bundled. Voice biometrics and automated high-stakes pass/fail decisions are explicitly prohibited; examiners always retain final override authority with written justification. Accented-speech ASR bias can unfairly lower automated WER/GOP scores, reinforcing the mandatory human review design.", bd),
        Spacer(1, 0.25*cm),
        _tbl([
            ["Component", "AI-Assisted Parts", "Verification", "Intern Defense Note"],
            ["src/speech/*", "Whisper wrapper, DP WER, VAD fluency, CMUdict GOP, feedback", "pytest unit tests + 30-clip Whisper run", "Explain GOP proxy vs. acoustic CTC GOP."],
            ["frontend/*", "React 18 + Vite 6 4-tab console", "npm run build succeeded (571ms)", "Demo upload + override 422 live."],
            ["src/api, alembic, scripts", "FastAPI, exact DB schema, 30-clip TTS & PDF scripts", "pytest + clean-extract check", "Defend mandatory reason audit trail."],
            ["Dockerfile / Compose", "Multi-stage Node+Python+PG16 YAML", "NOT YET RUN locally", "Run docker compose up --build on Docker host."],
        ], [3.4*cm, 4.6*cm, 3.6*cm, cw-11.6*cm], 7.4),
        Spacer(1, 0.35*cm),
        Paragraph("GitHub and LinkedIn publishing remain on <b>HOLD</b> pending Nemat Ullah's explicit approval.", bd),
    ]

    doc.build(s, onFirstPage=_hf, onLaterPages=_hf)
    print(f"PDF built: {args.out} ({args.out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
