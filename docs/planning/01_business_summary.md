# Business Summary — Project 06.3: Speech-Based Oral Exam Assessment with Pronunciation and Fluency Scoring

**Intern:** Nemat Ullah (Intern 06, AI / Machine Learning, Semester 7, COMSATS Abbottabad)  
**Brief Reference:** M-Tech Student Project Book v1.0, pp. 48–50 | **Stage 1 One-Page Summary** | **Date:** 2026-12-29

---

## Who Uses the System
1. **Language & oral exam instructors** who need faster, consistent draft assessments of spoken responses while retaining full override authority.
2. **Students** seeking actionable feedback on their **weakest two** speaking features (e.g., excessive pauses, low speech rate, specific mispronounced phonemes) rather than a single opaque grade.
3. **Exam coordinators & auditors** tracking transcription Word Error Rate (WER) across accents, fluency annotation accuracy, and examiner override audit trails.

## The Problem It Solves
Oral English exams are slow to grade and vulnerable to examiner fatigue and subjective inconsistency. Students often leave with only a number and no concrete guidance on which pronunciation or fluency issue held them back.

## Proposed Solution
- **ASR transcription & reference alignment (`F1`):** Transcribes uploaded/recorded speech using pretrained **Whisper (`tiny.en`)**, computes exact Levenshtein **Word Error Rate (WER)**, and aligns recognised words to the expected answer.
- **VAD fluency feature extraction (`F2`):** Measures **speech rate (WPM)**, **articulation rate**, **pause distribution** (count, mean/max/total duration, silence ratio), and **filled pauses** (`uh`, `um`, `erm`, `ah`, `er`, `hmm`) via adaptive RMS/ZCR voice activity detection.
- **Phoneme-level pronunciation scoring (`F3`):** Converts both expected answer and recognised transcript into ARPAbet phonemes (CMUdict/`g2p`), aligns them via Needleman–Wunsch, and computes a **Goodness-of-Pronunciation (GOP) proxy score** with per-phoneme deviation flags (plus documented upgrade path to `wav2vec2` CTC posterior GOP on GPU).
- **Student feedback & examiner override (`F4`):** Surfaces the student's **weakest two features** with targeted coaching tips, and lets the examiner record a final adjusted score **only with a mandatory written override reason** stored permanently in PostgreSQL.

## Scope & Mandatory Honesty Note
- Real **two-examiner human agreement** and **manual Praat annotation on 30 human-spoken recordings** cannot be automated honestly without human raters. This package ships the **exact evaluation script and 30-clip annotation template** plus real automated verification on 30 controlled multi-voice audio clips with mathematically known silence/rate ground truth — explicitly marking real human examiner scoring as pending.
- Zero real student exam recordings are bundled; synthetic/consented sample clips only.
