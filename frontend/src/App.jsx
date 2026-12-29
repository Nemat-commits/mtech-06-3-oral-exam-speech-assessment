import React, { useEffect, useState } from "react";

export default function App() {
  const [tab, setTab] = useState("upload");
  const [recordings, setRecordings] = useState([]);
  const [active, setActive] = useState(null);
  const [evalData, setEvalData] = useState(null);
  const [studentId, setStudentId] = useState("STU-ANON-01");
  const [examId, setExamId] = useState("ORAL-MID-01");
  const [expectedText, setExpectedText] = useState(
    "Renewable energy lowers carbon emissions and creates sustainable engineering jobs across growing cities."
  );
  const [file, setFile] = useState(null);
  const [ovScore, setOvScore] = useState("85");
  const [ovReason, setOvReason] = useState("");
  const [errorBox, setErrorBox] = useState(null);
  const [busy, setBusy] = useState(false);

  async function refreshAll() {
    const r = await fetch("/api/v1/recordings").then((x) => x.json()).catch(() => ({ recordings: [] }));
    setRecordings(r.recordings || []);
    const ev = await fetch("/api/v1/evaluation/latest").then((x) => (x.ok ? x.json() : null)).catch(() => null);
    setEvalData(ev);
    if (!active && r.recordings && r.recordings.length > 0) {
      loadDetail(r.recordings[0].id);
    }
  }

  async function loadDetail(id) {
    const d = await fetch(`/api/v1/recordings/${encodeURIComponent(id)}`).then((x) => x.json());
    setActive(d);
    setErrorBox(null);
  }

  useEffect(() => {
    refreshAll();
  }, []);

  async function submitUpload(e) {
    e.preventDefault();
    if (!file) { setErrorBox({ error_code: "NO_FILE", message: "Choose a WAV audio recording first." }); return; }
    setBusy(true); setErrorBox(null);
    const fd = new FormData();
    fd.append("audio", file);
    fd.append("student_id", studentId);
    fd.append("exam_id", examId);
    fd.append("expected_text", expectedText);
    const resp = await fetch("/api/v1/recordings/assess", { method: "POST", body: fd });
    const data = await resp.json();
    setBusy(false);
    if (!resp.ok) { setErrorBox(data); return; }
    setActive(data);
    await refreshAll();
    setTab("review");
  }

  async function submitOverride(reasonOverride = null) {
    if (!active) return;
    setErrorBox(null);
    const rsn = reasonOverride !== null ? reasonOverride : ovReason;
    const resp = await fetch(`/api/v1/recordings/${encodeURIComponent(active.id)}/override`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ examiner_score: Number(ovScore), reason: rsn, examiner_id: "EXAMINER-01" })
    });
    const data = await resp.json();
    if (!resp.ok) { setErrorBox({ status: resp.status, ...data }); return; }
    setActive(data);
    await refreshAll();
  }

  const ff = active?.scores?.fluency_features;
  const pr = active?.scores?.phoneme_report;

  return (
    <>
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <div className="badge-id">06.3</div>
            <div>
              <h1>Oral Exam Speech Assessment (React Console)</h1>
              <p className="sub">Whisper tiny.en · VAD Fluency · CMUdict Phoneme GOP · Mandatory-Reason Override</p>
            </div>
          </div>
          <span className="pill">Synthetic TTS Demo · Human Raters Pending</span>
        </div>
        <nav className="tabs">
          <button className={`tab ${tab === "upload" ? "active" : ""}`} onClick={() => setTab("upload")}>1. Recorder &amp; F1 ASR</button>
          <button className={`tab ${tab === "fluency" ? "active" : ""}`} onClick={() => setTab("fluency")}>2. Fluency (F2)</button>
          <button className={`tab ${tab === "pron" ? "active" : ""}`} onClick={() => setTab("pron")}>3. Pronunciation GOP (F3)</button>
          <button className={`tab ${tab === "review" ? "active" : ""}`} onClick={() => setTab("review")}>4. Feedback &amp; Override (F4)</button>
        </nav>
      </header>

      <main className="container">
        {tab === "upload" && (
          <section className="card">
            <h2>F1 — Upload / Assess Oral Response &amp; Word Alignment</h2>
            <form onSubmit={submitUpload}>
              <div className="row">
                <label>Student Token <input value={studentId} onChange={(e) => setStudentId(e.target.value)} /></label>
                <label>Exam ID <input value={examId} onChange={(e) => setExamId(e.target.value)} /></label>
                <label>WAV Audio <input type="file" accept=".wav,audio/wav" onChange={(e) => setFile(e.target.files?.[0] || null)} /></label>
              </div>
              <label>Expected Reference Answer<textarea rows="3" value={expectedText} onChange={(e) => setExpectedText(e.target.value)} /></label>
              <div className="row">
                <button className="btn btn-primary" disabled={busy}>{busy ? "Transcribing..." : "Transcribe & Score"}</button>
              </div>
            </form>
            {errorBox && <div className="err"><strong>{errorBox.error_code}</strong>: {errorBox.message}</div>}
            <h3 style={{ marginTop: 14 }}>Assessed Recordings</h3>
            <table>
              <thead><tr><th>ID</th><th>Student</th><th>Duration</th><th>WER</th><th>Fluency</th><th>Pronunciation</th><th>Examiner</th><th></th></tr></thead>
              <tbody>
                {recordings.map((r) => (
                  <tr key={r.id}>
                    <td><code>{r.id}</code></td><td>{r.student_id}</td><td>{r.duration}s</td><td>{r.wer}</td>
                    <td>{r.fluency}</td><td>{r.pronunciation}</td><td>{r.examiner_score ?? "—"}</td>
                    <td><button className="btn btn-secondary" onClick={() => { loadDetail(r.id); setTab("review"); }}>Inspect</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        )}

        {tab === "fluency" && (
          <section className="card">
            <h2>F2 — VAD Fluency Features {active ? `(${active.id})` : ""}</h2>
            {ff ? (
              <div className="kpis">
                <div className="kpi"><span>Speech Rate</span><strong>{ff.speech_rate_wpm} WPM</strong></div>
                <div className="kpi"><span>Articulation Rate</span><strong>{ff.articulation_rate_wpm} WPM</strong></div>
                <div className="kpi"><span>Pause Count</span><strong>{ff.pause_count}</strong></div>
                <div className="kpi"><span>Total Pause</span><strong>{ff.total_pause_s}s</strong></div>
                <div className="kpi"><span>Filled Pauses</span><strong>{ff.filled_pause_count}</strong></div>
                <div className="kpi"><span>Fluency Score</span><strong>{ff.fluency_score}/100</strong></div>
              </div>
            ) : <p>Select an assessed recording first.</p>}
            {evalData && (
              <div className="ok-box">
                <strong>30-Clip Ground-Truth VAD Benchmark:</strong> Pause Count MAE = {evalData.fluency_validation_30.pause_count_mae} | Pause Duration MAE = {evalData.fluency_validation_30.pause_duration_mae_s}s | Mean Whisper WER = {evalData.asr_wer_summary.mean_wer} | <em>Human examiner rater sheet ready (pending real raters).</em>
              </div>
            )}
          </section>
        )}

        {tab === "pron" && (
          <section className="card">
            <h2>F3 — Phoneme Alignment &amp; Goodness-of-Pronunciation Proxy</h2>
            {pr ? (
              <>
                <div className="kpis">
                  <div className="kpi"><span>GOP Proxy Score</span><strong>{pr.pronunciation_score}/100</strong></div>
                  <div className="kpi"><span>Phoneme Error Rate</span><strong>{pr.per}</strong></div>
                  <div className="kpi"><span>Ref Phonemes</span><strong>{pr.ref_phoneme_count}</strong></div>
                </div>
                <p><strong>Word Alignment (WER={active.transcript.wer}):</strong>{" "}
                  {(active.transcript.alignment || []).map((a, i) => (
                    <span key={i} className={`word-${a.op}`} style={{ marginRight: 5 }}>
                      {a.op === "eq" ? a.ref : `${a.ref || "∅"}→${a.hyp || "∅"}`}
                    </span>
                  ))}
                </p>
                <table><thead><tr><th>Op</th><th>Expected</th><th>Observed</th></tr></thead>
                  <tbody>{(pr.deviations || []).map((d, i) => <tr key={i}><td>{d.op}</td><td><code>{d.expected}</code></td><td><code>{d.observed}</code></td></tr>)}</tbody>
                </table>
              </>
            ) : <p>Select a recording first.</p>}
          </section>
        )}

        {tab === "review" && (
          <section className="card">
            <h2>F4 — Weakest Two Features Coaching &amp; Examiner Override</h2>
            {active ? (
              <>
                <p><strong>Recording:</strong> <code>{active.id}</code> | Fluency: <strong>{active.scores.fluency}</strong> | Pronunciation: <strong>{active.scores.pronunciation}</strong> | Examiner Score: <strong>{active.scores.examiner_score ?? "Not overridden"}</strong></p>
                <div className="ok-box">{active.scores.feedback}</div>
                <h3 style={{ marginTop: 14 }}>Examiner Score Override (Reason Mandatory)</h3>
                <div className="row">
                  <label>Adjusted Score (0–100) <input type="number" min="0" max="100" value={ovScore} onChange={(e) => setOvScore(e.target.value)} /></label>
                  <label style={{ flex: 1 }}>Override Reason (min 5 chars) <input value={ovReason} onChange={(e) => setOvReason(e.target.value)} placeholder="e.g. Clear stress pattern despite accent" /></label>
                  <button className="btn btn-primary" onClick={() => submitOverride(null)}>Save Override</button>
                  <button className="btn btn-danger" onClick={() => submitOverride("")}>Test Empty Reason (422)</button>
                </div>
                {active.scores.override_reason && <p>Saved reason: <em>"{active.scores.override_reason}"</em> by {active.scores.examiner_id}</p>}
                {errorBox && <div className="err"><strong>HTTP {errorBox.status} — {errorBox.error_code}</strong>: {errorBox.message}<pre>{JSON.stringify(errorBox, null, 2)}</pre></div>}
              </>
            ) : <p>Select a recording from Tab 1.</p>}
          </section>
        )}
      </main>
      <footer className="footer"><span>Intern 06 — Nemat Ullah · M-Tech Batch 2 (2026) · Project 06.3</span><a href="/docs" target="_blank" rel="noreferrer">OpenAPI Docs</a></footer>
    </>
  );
}
