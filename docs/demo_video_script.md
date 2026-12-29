# Demonstration Video Script — Project 06.3 (5–8 Min)

**Order:** `F1 → F2 → F3 → F4 → HTTP 422 Failure Case → Tests`

| Time | Segment | Action | Talking Points |
| --- | --- | --- | --- |
| `0:00–0:40` | Intro | Open built React Console (`http://localhost:8000`) | Intern 06 (Nemat Ullah), oral exam bottleneck, why consistent coaching matters. |
| `0:40–1:50` | **F1 Transcription** | Tab 1: Upload WAV + expected answer, click **Transcribe & Score**; inspect word-level alignment & WER | Pretrained Whisper `tiny.en` + exact Levenshtein word alignment & WER. |
| `1:50–2:55` | **F2 Fluency** | Tab 2: Show WPM, articulation rate, pause count/duration, filled pauses + 30-clip ground-truth MAE card | Adaptive RMS VAD validated against 30 controlled clips with exact injected pauses. |
| `2:55–4:00` | **F3 Pronunciation GOP** | Tab 3: Show CMUdict ARPAbet phoneme diffs (`sub`/`del`/`ins`) & GOP proxy score | Transparent Needleman–Wunsch phoneme alignment; note GPU `wav2vec2` CTC upgrade path. |
| `4:00–5:10` | **F4 Feedback & Override** | Tab 4: Read weakest-two coaching box; save valid examiner override with reason | Actionable student coaching + permanent audit trail. |
| `5:10–5:55` | **Failure Case (Mandatory)** | Click **Test Empty Reason (422)** | Live HTTP `422 OVERRIDE_REASON_REQUIRED`, previous score preserved intact. |
| `5:55–6:45` | Tests & Honesty Recap | Terminal showing `pytest` output + `annotation_sheet_30_recordings.csv` | Real human examiner agreement explicitly pending; Docker unverified note if pre-Docker. |
