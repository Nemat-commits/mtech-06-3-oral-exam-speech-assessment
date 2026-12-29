# F1–F4 Implementation Plan — Project 06.3

1. Create **30 reproducible `.wav` oral exam clips** (using Windows Speech API / `System.Speech` multi-voice English TTS + controlled injected pauses & speaking rates + filled pauses — **clearly labelled as synthetic/controlled TTS clips, zero real student voices!**) so real Whisper ASR transcription, WER, and exact VAD pause/rate ground truth run end-to-end offline/locally.
2. Implement `src/speech/asr_align.py` (`F1`: Whisper `tiny.en` + DP Levenshtein WER & word diff).
3. Implement `src/speech/fluency_vad.py` (`F2`: adaptive energy VAD, WPM, articulation rate, pause distribution, filled pauses).
4. Implement `src/speech/pronunciation_gop.py` (`F3`: ARPAbet phoneme lookup + Needleman–Wunsch alignment + GOP score & per-phoneme feedback).
5. Implement `src/speech/feedback.py` (`F4`: ranks weakest 2 features + actionable coaching text + mandatory-reason override audit).
6. Build FastAPI API + React (Vite) Recorder & Examiner Console (`frontend/` built to `frontend/dist/`).
7. Run real 30-clip evaluation + `pytest` + build 11p Technical PDF + demo script + clean-extract ZIP (`< 500 MB`) + clearly disclose pending real human raters & Docker verification!
