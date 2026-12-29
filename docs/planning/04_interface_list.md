# Interface List — Project 06.3

REST API (`/api/v1`):
- `GET /health` — DB status, recordings count, ASR model status.
- `POST /recordings/assess` — Upload `.wav` (or select sample clip) + `student_id`, `exam_id`, `expected_text` → runs F1–F4 pipeline and persists `recordings`, `transcripts`, `scores`.
- `GET /recordings` — List assessed recordings with summary scores & WER.
- `GET /recordings/{id}` — Full transcript alignment, fluency metrics, phoneme GOP deviations, weakest 2 features & coaching feedback.
- `PATCH /recordings/{id}/override` — Adjust `examiner_score` (0–100) with **mandatory `reason` (>= 5 chars)** (`HTTP 422 OVERRIDE_REASON_REQUIRED` if blank!).
- `GET /evaluation/latest` — 30-clip fluency validation MAE/Pearson vs. controlled ground truth + multi-voice WER summary + human-rater pending flag.
- `GET /evaluation/artifacts/{filename}` — Allowlisted PNG/CSV/JSON downloads.

React Web UI (`frontend/` — Vite + React, built static served at `/`):
1. **Recorder & Upload (`F1`):** Browser `MediaRecorder` / WAV file upload + expected answer box + sample clip launcher + aligned word diff view & WER badge.
2. **Fluency Metrics (`F2`):** WPM, articulation rate, pause histogram, filled-pause highlights.
3. **Pronunciation GOP (`F3`):** Expected vs. recognised ARPAbet phoneme diff with highlighted substitutions/deletions/insertions & GOP score.
4. **Feedback & Examiner Review (`F4` + Sec. 16):** Weakest 2 features coaching cards + examiner score override form (includes **"Test Override Without Reason (422)"** button) + 30-clip evaluation summary.
