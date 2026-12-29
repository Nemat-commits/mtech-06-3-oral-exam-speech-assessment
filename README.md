# README — Project 06.3: Speech-Based Oral Exam Assessment

**Intern:** Nemat Ullah (Intern 06 — AI / Machine Learning, Semester 7, COMSATS Abbottabad)  
**Brief:** `M-Tech_Intern_Projects_Book_FINAL.pdf` v1.0, pp. 48–50

## Quick Start (Docker Compose Primary — PostgreSQL 16 + Built React + FastAPI)

```bash
cp .env.example .env
docker compose up --build
```

> **Verification Honesty Note:** Docker/WSL2 is **not** runnable on the initial Windows development PC (BIOS `SVM Mode` disabled, non-elevated shell, reboot required). **`docker compose up --build` is NOT yet verified locally.**

## Local Non-Docker Run (Verified on Windows Python 3.11.9 + Node 22)

```powershell
# 1. Build React UI (already built in frontend/dist when running from repo/ZIP)
cd frontend && npm install && npm run build && cd ..

# 2. Install Python dependencies
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

# 3. Run idempotent bootstrap (migrate + assess 30 controlled clips with Whisper tiny.en)
$env:DATABASE_URL = "sqlite:///./data/oral_exam.db"
python scripts/bootstrap.py

# 4. Serve FastAPI + built React Console
uvicorn src.api.main:app --host 127.0.0.1 --port 8000
```

## Honesty Note on Human Raters & Accented Speech

- The 30 bundled `.wav` clips (`data/sample/audio/`) are **synthetic en-US TTS clips** with exact injected silence gaps (`0.6s–1.25s`) so F1 Whisper WER and F2 VAD pause metrics are verifiable deterministically without real student voices.
- **Pending manual academic work:** Real **non-native accented speech WER**, **manual Praat annotation on 30 human recordings**, and **two-examiner agreement** require human raters. Fill `data/sample/annotation_sheet_30_recordings.csv` and run `python scripts/compute_examiner_agreement.py` — no fake human scores are fabricated.

## Tests & Clean Packaging

```powershell
.\.venv\Scripts\python.exe -m pytest -v --cov=src --cov-report=term-missing
.\.venv\Scripts\python.exe scripts\package_zip.py --ref HEAD --out dist\06.3-oral-exam-speech-assessment-candidate.zip
```
