# Database Schema — Project 06.3

Exact Brief Section 6 tables & columns preserved (p. 49):

| Brief Table | Exact Required Columns (Bold) & Extras | Notes |
| --- | --- | --- |
| `recordings` | **`id`, `student_id`, `exam_id`, `audio_ref`, `duration`**, `expected_text`, `accent_group`, `created_at` | `student_id` is anonymised token; `audio_ref` stores relative sanitized filename inside safe uploads dir. |
| `transcripts` | **`recording_id`, `text`, `wer`**, `id`, `alignment_json`, `asr_model`, `created_at` | Stores aligned word ops (`equal`/`sub`/`del`/`ins`) and exact WER. |
| `scores` | **`recording_id`, `fluency`, `pronunciation`, `examiner_score`, `feedback`**, `id`, `override_reason`, `examiner_id`, `weakest_features_json`, `fluency_features_json`, `phoneme_report_json`, `updated_at` | Check: `examiner_score IS NOT NULL` requires non-empty `override_reason`. |
