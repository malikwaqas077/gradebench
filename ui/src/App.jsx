import { useEffect, useState } from "react";

const API = "/gradebench/api";

function decided(grades) {
  const others = Math.min(grades.corners, grades.edges, grades.surface);
  if (grades.centring <= others - 2) {
    return { grade: others, qualifier: "OC" };
  }
  return {
    grade: Math.min(grades.centring, grades.corners, grades.edges, grades.surface),
    qualifier: "",
  };
}

export default function App() {
  const [view, setView] = useState("tray");
  const [samples, setSamples] = useState([]);
  const [report, setReport] = useState(null);
  const [grades, setGrades] = useState(null);
  const [note, setNote] = useState("");
  const [saved, setSaved] = useState(null);
  const [reviews, setReviews] = useState([]);
  const [limits, setLimits] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [squared, setSquared] = useState(true);
  const [graderNote, setGraderNote] = useState("");

  useEffect(() => {
    fetch(`${API}/samples`)
      .then((response) => response.json())
      .then((body) => setSamples(body.samples))
      .catch(() => setError("The tray did not load."));
  }, []);

  async function openSample(id) {
    setView("desk");
    setBusy(true);
    setError("");
    setSaved(null);
    setGraderNote("");
    setSquared(true);
    try {
      const response = await fetch(`${API}/grade/${id}`, { method: "POST" });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || "The card could not be measured.");
      setReport(body);
      setGrades({ ...body.subgrades });
      setNote("");
    } catch (err) {
      setReport(null);
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function openFile(file) {
    setView("desk");
    setBusy(true);
    setError("");
    setSaved(null);
    setGraderNote("");
    const data = new FormData();
    data.append("file", file);
    try {
      const response = await fetch(`${API}/grade`, { method: "POST", body: data });
      const body = await response.json();
      if (!response.ok) throw new Error(body.detail || "That photograph could not be read.");
      setReport(body);
      setGrades({ ...body.subgrades });
      setNote("");
      setSquared(true);
    } catch (err) {
      setReport(null);
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function save() {
    const verdict = decided(grades);
    const response = await fetch(`${API}/reviews`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        sample_id: report.sample_id || "",
        name: report.match?.name || "Unmatched card",
        ...grades,
        note,
        suggestion: { grade: report.suggested_grade, qualifier: report.qualifier },
      }),
    });
    const body = await response.json();
    if (!response.ok) {
      setError(body.detail || "The decision was not saved.");
      return;
    }
    setSaved({ ...body, verdict });
    setView("label");
  }

  async function askNote() {
    setGraderNote("Writing the note from the measurement…");
    const response = await fetch(`${API}/explain`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(report),
    });
    const body = await response.json();
    setGraderNote(body.text || "No note.");
  }

  async function loadReviews() {
    setView("log");
    const body = await (await fetch(`${API}/reviews`)).json();
    setReviews(body.reviews);
  }

  async function loadLimits() {
    setView("limits");
    const body = await (await fetch(`${API}/limits`)).json();
    setLimits(body);
  }

  return (
    <>
      <header className="top">
        <div>
          <p className="mark">GradeBench</p>
          <p className="sub">A grading desk for the Ace Grading KTP. The grade stays with the grader.</p>
        </div>
        <nav>
          <button type="button" className={view === "tray" ? "on" : ""} onClick={() => setView("tray")}>Tray</button>
          <button type="button" className={view === "log" ? "on" : ""} onClick={loadReviews}>Decisions</button>
          <button type="button" className={view === "limits" ? "on" : ""} onClick={loadLimits}>Limits</button>
        </nav>
      </header>
      {error && <p className="error" role="alert">{error}</p>}
      {view === "tray" && (
        <Tray samples={samples} onOpen={openSample} onFile={openFile} />
      )}
      {view === "desk" && (
        <Desk
          busy={busy}
          report={report}
          grades={grades}
          setGrades={setGrades}
          note={note}
          setNote={setNote}
          squared={squared}
          setSquared={setSquared}
          onSave={save}
          onNote={askNote}
          graderNote={graderNote}
        />
      )}
      {view === "label" && saved && <Label saved={saved} onBack={() => setView("desk")} />}
      {view === "log" && <Log reviews={reviews} />}
      {view === "limits" && limits && <Limits limits={limits} />}
    </>
  );
}

function Tray({ samples, onOpen, onFile }) {
  const featured = samples.filter((row) => row.featured);
  const rest = samples.filter((row) => !row.featured);
  return (
    <main className="wrap">
      <section className="start">
        <h1>Start with these two</h1>
        <p>An even card, then an off-centre one. Both are stand-ins, with the wear painted on.</p>
        <div className="grid featured">
          {featured.map((row) => (
            <CardTile key={row.id} row={row} onOpen={onOpen} />
          ))}
        </div>
      </section>
      <section>
        <div className="rowhead">
          <h2>The rest of the tray</h2>
          <label className="upload">
            Your photograph
            <input
              type="file"
              accept="image/*"
              onChange={(event) => event.target.files[0] && onFile(event.target.files[0])}
            />
          </label>
        </div>
        <div className="grid">
          {rest.map((row) => (
            <CardTile key={row.id} row={row} onOpen={onOpen} />
          ))}
        </div>
      </section>
    </main>
  );
}

function CardTile({ row, onOpen }) {
  return (
    <button type="button" className="tile" onClick={() => onOpen(row.id)}>
      <img src={`${API}/media/${row.id}.jpg`} alt="" />
      <span className="tile-name">{row.name}</span>
      <span className="tile-blurb">{row.blurb}</span>
    </button>
  );
}

function Desk({ busy, report, grades, setGrades, note, setNote, squared, setSquared, onSave, onNote, graderNote }) {
  if (busy || !report || !grades) {
    return <main className="wrap"><p className="waiting">Measuring the card…</p></main>;
  }
  const verdict = decided(grades);
  const margins = report.margins;
  const photo = report.sample_id ? `${API}/media/${report.sample_id}.jpg` : null;
  const overlay = `data:image/png;base64,${report.overlay_png}`;
  return (
    <main className="desk">
      <section className="stage">
        <div className="stage-bar">
          <button type="button" className={squared ? "on" : ""} onClick={() => setSquared(true)}>Squared card</button>
          {photo && <button type="button" className={!squared ? "on" : ""} onClick={() => setSquared(false)}>Bench photo</button>}
        </div>
        <img className="card" src={squared ? overlay : photo} alt="The card on the desk" />
        {report.stand_in && <p className="standin">{report.stand_in.blurb}. {report.stand_in.split} stand-in.</p>}
      </section>
      <section className="sheet">
        <h1>{report.match?.name || "No confident match"}</h1>
        <p className="meta">
          {report.match?.confident
            ? `${report.match.good_matches} feature matches, next best ${report.match.second_matches}.`
            : "The catalogue match is not confident enough to name the card."}
        </p>
        <p className="meta">
          Title read: {report.ocr.text || "nothing"}{report.ocr.agrees_with_match ? ", and it agrees with the match." : "."}
        </p>
        <h2>Front centring</h2>
        <p className="meta">{report.centring_note}</p>
        <Bar label="Left" value={margins.left_pct} pair={margins.right_pct} />
        <Bar label="Top" value={margins.top_pct} pair={margins.bottom_pct} />
        <p className="scale">{margins.left_mm} mm left, {margins.right_mm} mm right, {margins.top_mm} mm top, {margins.bottom_mm} mm bottom. {margins.scale}</p>
        <h2>Subgrades</h2>
        <div className="steps">
          {["centring", "corners", "edges", "surface"].map((key) => (
            <Stepper
              key={key}
              label={key}
              value={grades[key]}
              onChange={(value) => setGrades({ ...grades, [key]: value })}
            />
          ))}
        </div>
        <p className="verdict">
          Your grade <strong>{verdict.grade}{verdict.qualifier ? ` ${verdict.qualifier}` : ""}</strong>
          <span> Desk suggestion was {report.suggested_grade}{report.qualifier ? ` ${report.qualifier}` : ""}.</span>
        </p>
        <label className="note">
          Note for the label
          <textarea value={note} onChange={(event) => setNote(event.target.value)} maxLength={500} rows={3} />
        </label>
        <div className="actions">
          <button type="button" className="primary" onClick={onSave}>Save decision</button>
          <button type="button" onClick={onNote}>Note from the figures</button>
        </div>
        {graderNote && <p className="grader-note">{graderNote}</p>}
        {report.defects.flagged_corners.length > 0 && (
          <p className="meta">Whitening flagged on corners: {report.defects.flagged_corners.join(", ")}.</p>
        )}
        {report.defects.flagged_edges.length > 0 && (
          <p className="meta">Whitening flagged on edges: {report.defects.flagged_edges.join(", ")}.</p>
        )}
        {report.defects.surface_flag && <p className="meta">A pale mark is flagged on the print.</p>}
      </section>
    </main>
  );
}

function Bar({ label, value, pair }) {
  return (
    <div className="bar">
      <span>{label} {value.toFixed(0)} / {pair.toFixed(0)}</span>
      <i><b style={{ width: `${value}%` }} /></i>
    </div>
  );
}

function Stepper({ label, value, onChange }) {
  return (
    <div className="step">
      <span>{label}</span>
      <button type="button" aria-label={`Lower ${label}`} onClick={() => onChange(Math.max(1, value - 1))}>−</button>
      <strong>{value}</strong>
      <button type="button" aria-label={`Raise ${label}`} onClick={() => onChange(Math.min(10, value + 1))}>+</button>
    </div>
  );
}

function Label({ saved, onBack }) {
  const qualifier = saved.qualifier ? ` ${saved.qualifier}` : "";
  return (
    <main className="wrap label-page">
      <button type="button" onClick={onBack}>Back to the card</button>
      <img className="slab" alt="Draft label" src={`${API}/reviews/${saved.id}/label.svg`} />
      <p>Saved as {saved.overall}{qualifier}. This label is a draft. It is not an Ace certification.</p>
    </main>
  );
}

function Log({ reviews }) {
  return (
    <main className="wrap">
      <h1>Decisions</h1>
      {reviews.length === 0 && <p>Nothing saved on this desk yet.</p>}
      <ul className="log">
        {reviews.map((row) => (
          <li key={row.id}>
            <img src={`${API}/reviews/${row.id}/label.svg`} alt="" />
            <div>
              <strong>{row.name}</strong>
              <p>{row.overall}{row.qualifier ? ` ${row.qualifier}` : ""} · {row.created}</p>
              {row.note && <p>{row.note}</p>}
            </div>
          </li>
        ))}
      </ul>
    </main>
  );
}

function Limits({ limits }) {
  const holdout = limits.metrics?.holdout;
  return (
    <main className="wrap">
      <h1>What this desk is</h1>
      <ul className="limits">
        {limits.limits.map((line) => <li key={line}>{line}</li>)}
      </ul>
      {holdout && (
        <>
          <h2>Hold-out stand-ins</h2>
          <p>
            Centring error {holdout.centring_mae_pct} percentage points, against {holdout.fifty_fifty_mae_pct} for a 50/50 guess.
            Identification {holdout.identification}. Title read agrees {holdout.ocr_agrees}.
            Corner F1 {holdout.corner_f1}, edge F1 {holdout.edge_f1}, surface F1 {holdout.surface_f1}.
          </p>
          <p className="meta">{limits.metrics.note}</p>
        </>
      )}
    </main>
  );
}
