# Architecture — Project 06.3: Speech-Based Oral Exam Assessment

**Stage:** Stage 2 | **Date:** 2026-12-29 | **Brief Ref:** pp. 48–50

```mermaid
flowchart TB
    REC["React Web Recorder & Examiner Console\n(frontend/ -> built to dist/, served by FastAPI)"]
    API["FastAPI Service (src/api/main.py)"]
    F1["F1: ASR & Word Alignment\nWhisper tiny.en (CPU) + Levenshtein WER"]
    F2["F2: VAD Fluency Extractor\nSpeech rate (WPM), pauses, filled pauses"]
    F3["F3: Phoneme Alignment & GOP\nCMUdict/G2P + Needleman-Wunsch + phoneme GOP"]
    F4["F4: Feedback & Examiner Review\nWeakest 2 features + mandatory-reason override"]
    DB[("PostgreSQL 16 / SQLite parity\nrecordings, transcripts, scores, audit_overrides")]
    REC --> API --> F1 --> F2 --> F3 --> F4 --> DB
```

- **Failure Case (Section 16):** Submitting an **examiner score override without a reason** (or an empty/corrupt audio upload) returns **HTTP `422`** (`OVERRIDE_REASON_REQUIRED` / `INVALID_AUDIO_FILE`), preserving existing scores intact.
