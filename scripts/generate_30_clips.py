"""Generate 30 controlled oral-exam WAV recordings (TTS + exact injected silence pauses).

Uses installed Windows SAPI en-US voices (David Male, Zira Female). Clearly labelled as
synthetic TTS benchmark audio (zero real student voices). Inserts mathematically exact
silence gaps between sentence clauses so F2 VAD fluency metrics can be verified against
exact ground truth, AND writes a blank annotation sheet for real human examiner review.
"""

from __future__ import annotations

import csv
import json
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

EXAM_PROMPTS = [
    ["Renewable energy lowers carbon emissions", "and creates sustainable engineering jobs across growing cities."],
    ["Software testing catches defects early", "so teams deliver reliable systems on schedule."],
    ["Public libraries provide equal access", "to educational resources for every neighborhood."],
    ["Clear communication helps engineers", "explain complex tradeoffs to nontechnical managers."],
    ["Climate adaptation requires resilient water storage", "and smarter urban planning near rivers."],
    ["Machine learning models need careful validation", "um", "before serving decisions in education."],
    ["Cybersecurity starts with strong passwords", "regular software updates and user awareness."],
    ["Modern agriculture saves fresh water", "using soil moisture sensors and drip irrigation."],
    ["Student collaboration builds confidence", "uh", "while exposing hidden gaps in reasoning."],
    ["Algorithmic fairness audits reveal", "when automated systems penalize minority groups."],
]


def _synth_segment_wav(text: str, voice: str, rate: int, out_wav: Path) -> None:
    safe_txt = text.replace("'", "''")
    ps = (
        f"Add-Type -AssemblyName System.Speech; "
        f"$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        f"$s.SelectVoice('{voice}'); "
        f"$s.Rate = {rate}; "
        f"$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono); "
        f"$s.SetOutputToWaveFile('{str(out_wav)}', $fmt); "
        f"$s.Speak('{safe_txt}'); "
        f"$s.Dispose();"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)


def _trim_silence(y: np.ndarray, thresh: float = 0.008) -> np.ndarray:
    idx = np.where(np.abs(y) > thresh)[0]
    if idx.size == 0:
        return y
    return y[int(idx[0]) : int(idx[-1]) + 1]


def generate_30_clips(out_dir: Path) -> dict[str, object]:
    audio_dir = out_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = out_dir / "_tmp_seg"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    voices = [("Microsoft David Desktop", "tts_en_us_male"), ("Microsoft Zira Desktop", "tts_en_us_female")]
    manifest: list[dict[str, object]] = []
    sr = 16000

    for i in range(30):
        voice_name, accent_lbl = voices[i % 2]
        rate = [-1, 0, 1][i % 3]
        parts = EXAM_PROMPTS[i % len(EXAM_PROMPTS)]
        # Vary injected pause durations across clips: 0, 1, or 2 internal pauses of 0.55s–1.4s
        pause_choices = [0.6, 0.9, 1.25] if (i % 3 != 0) else [0.0]
        injected_pauses: list[float] = []
        chunks: list[np.ndarray] = [np.zeros(int(0.15 * sr), dtype=np.float32)]

        for p_idx, seg_txt in enumerate(parts):
            seg_wav = tmp_dir / f"seg_{i}_{p_idx}.wav"
            _synth_segment_wav(seg_txt, voice_name, rate, seg_wav)
            y, _ = sf.read(str(seg_wav), dtype="float32")
            y = _trim_silence(y)
            chunks.append(y)
            if p_idx < len(parts) - 1:
                p_dur = pause_choices[(i + p_idx) % len(pause_choices)]
                if p_dur > 0.0:
                    chunks.append(np.zeros(int(p_dur * sr), dtype=np.float32))
                    injected_pauses.append(p_dur)
                else:
                    chunks.append(np.zeros(int(0.08 * sr), dtype=np.float32))

        chunks.append(np.zeros(int(0.15 * sr), dtype=np.float32))
        combined = np.concatenate(chunks)
        fname = f"clip_{i + 1:02d}_{'m' if i % 2 == 0 else 'f'}.wav"
        dest = audio_dir / fname
        sf.write(str(dest), combined, sr, subtype="PCM_16")

        expected_text = " ".join(parts)
        manifest.append(
            {
                "clip_id": f"CLIP-{i + 1:02d}",
                "filename": fname,
                "voice": voice_name,
                "accent_group": accent_lbl,
                "sapi_rate": rate,
                "duration_s": round(len(combined) / float(sr), 3),
                "expected_text": expected_text,
                "injected_pause_count": len(injected_pauses),
                "injected_pause_total_s": round(sum(injected_pauses), 3),
                "injected_pause_durations_s": injected_pauses,
                "expected_filled_pauses": sum(1 for p in parts if p.lower() in ("um", "uh", "er", "erm")),
            }
        )

    # Clean temp segments
    for f in tmp_dir.glob("*.wav"):
        f.unlink()
    tmp_dir.rmdir()

    (out_dir / "clips_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # Write ready-to-fill blank human annotation & 2-examiner scoring sheet (zero fabricated human scores!)
    sheet = out_dir / "annotation_sheet_30_recordings.csv"
    with sheet.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow([
            "clip_id", "filename", "expected_text",
            "manual_pause_count", "manual_total_pause_s", "manual_filled_pauses",
            "examiner_1_fluency_0_100", "examiner_1_pronunciation_0_100",
            "examiner_2_fluency_0_100", "examiner_2_pronunciation_0_100",
            "annotator_notes",
        ])
        for m in manifest:
            w.writerow([m["clip_id"], m["filename"], m["expected_text"], "", "", "", "", "", "", "", ""])

    return {"clips_generated": len(manifest), "manifest": str(out_dir / "clips_manifest.json"), "annotation_sheet": str(sheet)}


if __name__ == "__main__":
    print(json.dumps(generate_30_clips(Path("data/sample")), indent=2))
