import React, { useState as use, useEffect, useRef } from "react";
import { get, set } from "idb-keyval";
import {
  ScanLine,
  Layers3,
  Activity,
  History,
  Plus,
  Upload,
  ArrowRight,
  RotateCw,
  ZoomIn,
  ZoomOut,
  Download,
  Trash2,
  LibraryBig,
  FileCheck2,
  RefreshCw,
  X,
  ImagePlus,
  Info,
} from "lucide-react";
import {
  blankMeta,
  api,
  media,
  dataUrl,
  initial,
  analyse,
  assigned,
  toURL,
  key,
  suggest,
  units,
  findings,
  colors,
  label,
  download,
  sheet,
  blockers,
} from "./model";
const storeKey = "gradebench-2";
const fmt = (n) =>
  new Date(n).toLocaleString("en-GB", {
    dateStyle: "medium",
    timeStyle: "short",
  });
const tabs = ["Inspection", "Identity", "Decision"];
const pages = ["Studio", "Catalogue", "Decisions", "Performance"];
const names = {
  name: "Card title",
  series: "Set / series",
  number: "Card number",
  variant: "Variant",
  language: "Language",
};
function Tag({ children, hot = false }) {
  return <span className={hot ? "badge amber" : "badge"}>{children}</span>;
}
function Head({ children, right }) {
  return (
    <div className="row head">
      <h2>{children}</h2>
      {right}
    </div>
  );
}
function InfoBox({ children }) {
  return (
    <div className="info">
      <Info />
      {children}
    </div>
  );
}
function FileButton({ multiple = false, onFiles, children, cls = "" }) {
  return (
    <label className={"button " + cls}>
      <input
        type="file"
        accept="image/jpeg,image/png,image/webp"
        hidden
        multiple={multiple}
        onChange={(e) => {
          let files = [...e.target.files];
          e.target.value = "";
          if (files.length) onFiles(files);
        }}
      />
      {children}
    </label>
  );
}
async function localPhoto(file) {
  if (file.size > 8000000) throw Error("Choose files under 8 MB.");
  if (!["image/png", "image/jpeg", "image/webp"].includes(file.type))
    throw Error("Select JPEG, PNG or WebP.");
  return await toURL(file);
}
function App() {
  const [list, setList] = use([]),
    [history, setHistory] = use([]),
    [meta, setMeta] = use(null),
    [active, select] = use(""),
    [side, choose] = use("front"),
    [page, nav] = use(0),
    [tab, panel] = use(0),
    [busy, loading] = use(""),
    [error, fail] = use(""),
    [ready, init] = use(false),
    [modal, show] = use(null),
    [storage, warn] = use(false);
  const ref = useRef([]),
    lock = useRef(false),
    loaded = useRef(false);
  const current = list.find((i) => i.uid === active) || list[0];
  function update(fn) {
    ref.current = fn(ref.current);
    setList(ref.current);
  }
  function patch(uid, o) {
    update((a) =>
      a.map((i) =>
        i.uid === uid ? { ...i, ...(typeof o === "function" ? o(i) : o) } : i,
      ),
    );
  }
  function edit(o) {
    patch(current.uid, { ...o, reviewed: false });
  }
  function pick(i) {
    select(i.uid);
    choose("front");
    panel(0);
    nav(0);
    fail("");
  }
  function samples() {
    return meta.entries
      .slice(0, 6)
      .map((s) => initial(s.name, media(s.id, "front"), media(s.id, "back")));
  }
  useEffect(() => {
    if (loaded.current) return;
    loaded.current = true;
    (async () => {
      try {
        const data = await (await fetch(api + "/collection")).json();
        setMeta(data);
        let cached = await get(storeKey).catch(() => {
          warn(true);
          return null;
        });
        let rows =
          cached?.rows ??
          data.entries
            .slice(0, 6)
            .map((s) =>
              initial(s.name, media(s.id, "front"), media(s.id, "back")),
            );
        update(() => rows);
        setHistory(cached?.history || []);
        init(true);
        if (rows[0] && !rows[0].reports.front && !rows[0].fail.front)
          run([rows[0]], ["front", "back"]);
      } catch {
        fail("The desk could not start. Refresh to reconnect.");
      }
    })();
  }, []);
  useEffect(() => {
    if (ready) set(storeKey, { rows: list, history }).catch(() => warn(true));
  }, [list, history, ready]);
  async function run(rows, sides, params = {}) {
    if (lock.current) return;
    lock.current = true;
    fail("");
    try {
      for (const row of rows)
        for (const face of sides) {
          if (!row[face]) continue;
          loading(row.name + " · " + face);
          try {
            const r = await analyse(row[face], face, params);
            patch(row.uid, (i) => ({
              ...assigned(i, face, r),
              audit: [
                ...i.audit,
                {
                  date: new Date().toISOString(),
                  face,
                  ms: r.ms,
                  match: r.match.confident,
                  ocr: r.ocr.title,
                  flags: r.marks.length,
                  model: r.model,
                  adjusted: !!(params.points || params.guide),
                },
              ],
            }));
          } catch (e) {
            patch(row.uid, (i) => ({
              fail: { ...i.fail, [face]: e.message },
              reports: { ...i.reports, [face]: null },
              reviewed: false,
              audit: [
                ...i.audit,
                { date: new Date().toISOString(), face, error: e.message },
              ],
            }));
          }
        }
    } finally {
      loading("");
      lock.current = false;
    }
  }
  async function ingest(files, back) {
    try {
      if (!files.length) return;
      if (files.length > 12) throw Error("Add at most 12 fronts per batch.");
      const rows = [];
      for (let f of files)
        rows.push(
          initial(
            f.name,
            await localPhoto(f),
            back ? await localPhoto(back) : null,
          ),
        );
      update((a) => [...rows, ...a]);
      pick(rows[0]);
      show(null);
      run(rows, ["front", "back"]);
    } catch (e) {
      fail(e.message);
    }
  }
  function addSample(s, worn = false) {
    const atlas = s.id.startsWith("atlas");
    const i = initial(
      s.name,
      media(atlas ? s.id : s.id + (worn ? "-worn" : "-clean"), "front"),
      atlas ? media(s.id, "back") : null,
    );
    update((a) => [i, ...a]);
    pick(i);
    run([i], ["front", "back"]);
  }
  async function replace(face, file) {
    try {
      const value = file ? await localPhoto(file) : null;
      let row = {
        ...current,
        [face]: value,
        reports: { ...current.reports, [face]: null },
        fail: { ...current.fail, [face]: null },
        reviewed: false,
        flags: Object.fromEntries(
          Object.entries(current.flags).filter(([k]) => !k.startsWith(face)),
        ),
        manual: current.manual.filter((m) => m.side !== face),
      };
      patch(row.uid, row);
      choose(value ? face : "front");
      if (value) run([row], [face]);
    } catch (e) {
      fail(e.message);
    }
  }
  function commit() {
    if (blockers(current).length || current.reviewed || busy) return;
    let r = {
      ...current,
      date: new Date().toISOString(),
      rev:
        1 +
        Math.max(
          current.rev || 0,
          ...history.filter((x) => x.uid === current.uid).map((x) => x.rev),
        ),
      grade: suggest(current.scores),
      suggestion: suggest(current.reports.front.sub),
      dual: !!current.back,
    };
    setHistory([r, ...history]);
    patch(current.uid, { reviewed: true, rev: r.rev });
    show(r);
  }
  function remove(i) {
    if (
      !confirm(
        "Remove this item from the queue? Saved decisions remain in this browser.",
      )
    )
      return;
    update((a) => a.filter((x) => x.uid !== i.uid));
    if (i === current && ref.current.length) pick(ref.current[0]);
  }
  if (!ready)
    return <main className="empty">{error || "Opening GradeBench…"}</main>;
  const r = current?.reports[side];
  return (
    <>
      <header>
        <div className="brand">
          <ScanLine />
          GradeBench
        </div>
        <span className="version">02</span>
        <nav>
          {pages.map((s, i) => {
            const Icon = [Layers3, LibraryBig, History, Activity][i];
            return (
              <button
                key={s}
                className={page === i ? "active" : ""}
                onClick={() => nav(i)}
              >
                <Icon />
                {s}
              </button>
            );
          })}
        </nav>
        <button className="lime" disabled={!!busy} onClick={() => show("add")}>
          <Plus />
          New intake
        </button>
      </header>
      <main>
        {storage && (
          <InfoBox>
            Local storage unavailable. Download your decisions before leaving.
          </InfoBox>
        )}
        {error && (
          <div className="warning row">
            {error}
            <button onClick={() => fail("")}>Dismiss</button>
          </div>
        )}
        {page === 0 && (
          <>
            <div className="row title">
              <div>
                <div className="micro">
                  GRADING OPERATIONS　/　INSPECTION DESK
                </div>
                <h1>{current?.meta.name || current?.name || "Intake queue"}</h1>
              </div>
              <div className="flex">
                {busy ? (
                  <Tag hot>Inspecting {busy}</Tag>
                ) : (
                  current && (
                    <Tag hot={!current.reviewed}>
                      {current.reviewed ? "Decision saved" : "Awaiting review"}
                    </Tag>
                  )
                )}
                <button
                  disabled={!!busy || !list.length}
                  onClick={() =>
                    confirm(
                      "Reinspect all unsaved cards? This resets their region checks and subgrades.",
                    ) &&
                    run(
                      list.filter((i) => !i.reviewed),
                      ["front", "back"],
                    )
                  }
                  title="Reinspect unsaved items and reset their region checks and scores"
                >
                  <RefreshCw />
                  Run batch
                </button>
              </div>
            </div>
            <div className="desk">
              <section className="card queue">
                <Head right={<span className="count">{list.length}</span>}>
                  Intake
                </Head>
                <div className="queuebody">
                  {list.map((i, j) => (
                    <button
                      disabled={!!busy}
                      className={"item " + (current === i ? "selected" : "")}
                      key={i.uid}
                      onClick={() => {
                        pick(i);
                        if (!i.reports.front && !i.fail.front)
                          run([i], ["front", "back"]);
                      }}
                    >
                      <img src={i.front} alt="" />
                      <span>
                        <small>
                          #{String(j + 1).padStart(2, "0")}　
                          {i.back ? "F + B" : "FRONT"}
                        </small>
                        <strong>{i.meta.name || i.name}</strong>
                        <small className={i.reviewed ? "green" : ""}>
                          {i.reviewed
                            ? "Saved · " + suggest(i.scores)
                            : i.fail.front || i.fail.back
                              ? "Retake"
                              : i.reports.front
                                ? "In review"
                                : "Queued"}
                        </small>
                      </span>
                    </button>
                  ))}
                </div>
                <div className="pad stack">
                  <button
                    className="full"
                    disabled={!!busy}
                    onClick={() => show("add")}
                  >
                    <ImagePlus />
                    Add photos
                  </button>
                  <button
                    className="quiet full"
                    disabled={!!busy}
                    onClick={() => {
                      let rows = samples();
                      update((a) => [...rows, ...a]);
                      pick(rows[0]);
                      run([rows[0]], ["front", "back"]);
                    }}
                  >
                    Load sample tray
                  </button>
                  <small>
                    {list.filter((i) => i.reviewed).length} of {list.length}{" "}
                    saved · local to this browser
                  </small>
                </div>
              </section>
              {current ? (
                <>
                  <Viewer
                    key={current.uid + side + current.audit.length}
                    {...{
                      current,
                      side,
                      choose,
                      r,
                      busy,
                      replace,
                      edit,
                      remove,
                    }}
                    measure={(params) => run([current], [side], params)}
                  />
                  <section className="card controls">
                    <div className="tabs">
                      {tabs.map((x, i) => (
                        <button
                          key={x}
                          className={tab === i ? "active" : ""}
                          onClick={() => panel(i)}
                        >
                          {x}
                        </button>
                      ))}
                    </div>
                    <fieldset disabled={!!busy} className="pad">
                      {tab === 0 ? (
                        <Condition
                          {...{ r, current, side, edit, panel, busy }}
                        />
                      ) : tab === 1 ? (
                        <Identity {...{ current, edit, panel, meta }} />
                      ) : (
                        <Decision
                          key={current.uid}
                          {...{ current, edit, commit, choose, panel }}
                        />
                      )}
                    </fieldset>
                  </section>
                </>
              ) : (
                <div className="card empty">
                  <h2>Start with a photograph</h2>
                  <p>Add front and back images, or choose a sample print.</p>
                  <button onClick={() => show("add")}>New intake</button>
                </div>
              )}
            </div>
          </>
        )}
        {page === 1 && <Catalogue {...{ meta, addSample, busy }} />}
        {page === 2 && (
          <Records
            {...{ history, show, busy }}
            discard={(r) => {
              if (confirm("Remove this saved revision from this browser?")) {
                setHistory(history.filter((x) => x !== r));
                patch(r.uid, { reviewed: false });
              }
            }}
            reopen={(r) => {
              let row = { ...r, reviewed: false };
              update((a) => [row, ...a.filter((i) => i.uid !== row.uid)]);
              pick(row);
            }}
          />
        )}
        {page === 3 && <Metrics {...{ list, history, meta }} />}
        <footer className="row">
          <span>GradeBench　/　Independent prototype by Waqas Ahmad</span>
          <span>
            Original synthetic samples · Grader review required · No Ace
            certification
          </span>
        </footer>
      </main>
      {modal && (
        <div className="shade">
          <div role="dialog" aria-modal="true" className="card modal">
            <Head
              right={
                <button
                  onClick={() => {
                    show(null);
                    fail("");
                  }}
                >
                  <X />
                  Close
                </button>
              }
            >
              {modal === "add"
                ? "New intake"
                : "Decision saved · R" + modal.rev}
            </Head>
            <div className="pad stack">
              {modal === "add" ? (
                <Intake {...{ ingest, error }} />
              ) : (
                <>
                  <Label record={modal} />
                  <Exports r={modal} />
                  <button
                    onClick={() => {
                      show(null);
                      nav(2);
                    }}
                  >
                    View decisions <ArrowRight />
                  </button>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </>
  );
}
function Intake({ ingest, error }) {
  const [files, front] = use([]),
    [back, setBack] = use(null);
  return (
    <>
      <p>
        Use upright photos on a contrasting surface. Keep all four corners
        visible. Select one pair or queue up to 12 fronts.
      </p>
      <label className="drop">
        <Upload />
        Front photos · JPEG, PNG or WebP
        <input
          type="file"
          accept="image/jpeg,image/png,image/webp"
          multiple
          onChange={(e) => {
            front([...e.target.files]);
            setBack(null);
          }}
        />
      </label>
      {files.length === 1 && (
        <label>
          Reverse side · optional
          <input
            type="file"
            accept="image/jpeg,image/png,image/webp"
            onChange={(e) => setBack(e.target.files[0])}
          />
        </label>
      )}
      <InfoBox>
        Only upload non-confidential images you have permission to use. Photos
        go to the server for analysis. The app retains the queue and decisions
        in this browser. Up to 8 MB and 20 megapixels per image.
      </InfoBox>
      {error && <p className="warning">{error}</p>}
      <button
        className="primary full"
        disabled={!files.length}
        onClick={() => ingest(files, back)}
      >
        Inspect {files.length || ""} {files.length === 1 ? "card" : "cards"}
        <ArrowRight />
      </button>
    </>
  );
}
function Viewer({
  current,
  side,
  choose,
  r,
  busy,
  replace,
  edit,
  remove,
  measure,
}) {
  const [mode, set] = use(r ? "Squared" : "Original"),
    [zoom, z] = use(1),
    [points, pts] = use(
      r?.quad || [
        [0.13, 0.1],
        [0.87, 0.1],
        [0.87, 0.9],
        [0.13, 0.9],
      ],
    ),
    [guide, g] = use(r?.margins?.px || [50, 50, 60, 60]),
    [kind, k] = use("surface"),
    [hover, move] = use("50% 50%");
  const drag = useRef(-1);
  const src = current[side],
    original = mode === "Original" || mode === "Corners" || !r,
    fix = mode === "Corners",
    mark = mode === "Mark",
    lines = mode === "Margins";
  function coord(e) {
    const b = e.currentTarget.getBoundingClientRect();
    return [
      Math.min(1, Math.max(0, (e.clientX - b.left) / b.width)),
      Math.min(1, Math.max(0, (e.clientY - b.top) / b.height)),
    ];
  }
  function pointer(e) {
    let [x, y] = coord(e);
    if (fix && drag.current >= 0)
      pts(points.map((p, i) => (i === drag.current ? [x, y] : p)));
    else if (zoom > 1) move(x * 100 + "% " + y * 100 + "%");
  }
  function annotate(e) {
    if (!mark) return;
    let [x, y] = coord(e);
    edit({
      manual: [
        ...current.manual,
        {
          side,
          kind,
          id: side + key(),
          label: "Manual " + kind,
          box: [
            Math.max(0, Math.min(580, Math.round(x * 630 - 25))),
            Math.max(0, Math.min(830, Math.round(y * 880 - 25))),
            50,
            50,
          ],
        },
      ],
    });
  }
  async function rotate() {
    const im = new Image();
    im.src = src;
    await im.decode();
    let c = document.createElement("canvas");
    c.width = im.height;
    c.height = im.width;
    let ctx = c.getContext("2d");
    ctx.translate(c.width, 0);
    ctx.rotate(Math.PI / 2);
    ctx.drawImage(im, 0, 0);
    c.toBlob((blob) => replace(side, blob), "image/jpeg", 0.94);
  }
  return (
    <section className="card viewer">
      <div className="row head">
        <div className="segment">
          {["front", "back"].map((s) => (
            <button
              disabled={!!busy}
              key={s}
              className={s === side ? "active" : ""}
              onClick={() => choose(s)}
            >
              {s === "front" ? "Front" : "Back"}
            </button>
          ))}
        </div>
        <div className="flex">
          {src && (
            <button disabled={!!busy} title="Rotate clockwise" onClick={rotate}>
              <RotateCw />
            </button>
          )}
          <button
            title="Magnify"
            disabled={fix || mark || lines}
            onClick={() => z(zoom === 1 ? 2.4 : 1)}
          >
            {zoom === 1 ? <ZoomIn /> : <ZoomOut />}
          </button>
          <button
            disabled={!!busy}
            title="Remove from queue"
            onClick={() => remove(current)}
          >
            <Trash2 />
          </button>
        </div>
      </div>
      <div className="stage">
        {src ? (
          <div
            className="plane"
            onPointerUp={() => (drag.current = -1)}
            onPointerCancel={() => (drag.current = -1)}
            onPointerMove={pointer}
            onClick={annotate}
            style={{
              transform: "scale(" + zoom + ")",
              transformOrigin: hover,
              touchAction: fix ? "none" : "auto",
              cursor: mark ? "crosshair" : zoom > 1 ? "zoom-out" : "default",
            }}
          >
            <img
              draggable="false"
              alt={side + " photograph"}
              src={original ? src : dataUrl(r)}
            />
            {fix && (
              <>
                <svg
                  className="layer"
                  viewBox="0 0 100 100"
                  preserveAspectRatio="none"
                >
                  <polygon
                    points={points
                      .map(([x, y]) => x * 100 + "," + y * 100)
                      .join(" ")}
                    fill="#77ffd222"
                    stroke="#70ffcb"
                    strokeWidth=".55"
                  />
                </svg>
                {points.map(([x, y], i) => (
                  <button
                    key={i}
                    className="handle"
                    style={{ left: x * 100 + "%", top: y * 100 + "%" }}
                    onPointerDown={(e) => {
                      drag.current = i;
                      e.target.setPointerCapture(e.pointerId);
                    }}
                  >
                    {i + 1}
                  </button>
                ))}
              </>
            )}
            {!original && (
              <svg className="layer" viewBox="0 0 630 880">
                {(lines || (mode === "Squared" && r.margins)) && (
                  <rect
                    x={guide[0]}
                    y={guide[2]}
                    width={630 - guide[0] - guide[1]}
                    height={880 - guide[2] - guide[3]}
                    stroke="#63f9cf"
                    fill="none"
                    strokeWidth="2"
                    strokeDasharray="8 6"
                  />
                )}
                {mode === "OCR"
                  ? r.ocr.words.map(({ box: [x, y, w, h] }, i) => (
                      <rect
                        key={i}
                        x={x}
                        y={y}
                        width={w}
                        height={h}
                        fill="#9df9ed22"
                        stroke="#72e5fb"
                        strokeWidth="3"
                      />
                    ))
                  : mode !== "Clean" &&
                    findings(current, side).map(
                      ({ box: [x, y, w, h], id }, i) => (
                        <g
                          key={id}
                          opacity={current.flags[id] === "Dismissed" ? 0.3 : 1}
                        >
                          <rect
                            x={x}
                            y={y}
                            width={w}
                            height={h}
                            fill="#ff7d263a"
                            stroke="#ffac49"
                            strokeWidth="4"
                          />
                          <circle
                            cx={Math.min(x + 20, 610)}
                            cy={Math.max(y, 20)}
                            r="17"
                            fill="#ffaf51"
                          />
                          <text
                            x={Math.min(x + 20, 610)}
                            y={Math.max(y, 20) + 7}
                            fontSize="21"
                            fontWeight="bold"
                            textAnchor="middle"
                          >
                            {i + 1}
                          </text>
                        </g>
                      ),
                    )}
              </svg>
            )}
          </div>
        ) : (
          <FileButton onFiles={(fs) => replace(side, fs[0])}>
            <Upload />
            Attach reverse
          </FileButton>
        )}
        {busy && <span className="processing">Analysing · {busy}</span>}
      </div>
      <fieldset className="pad stack" disabled={!!busy}>
        {current.fail[side] && (
          <div className="warning">
            {current.fail[side]}{" "}
            <button onClick={() => measure({})}>Retry</button>
          </div>
        )}
        {src && (
          <div className="tools">
            {(r
              ? [
                  "Squared",
                  "Clean",
                  "Original",
                  "OCR",
                  "Corners",
                  "Margins",
                  "Mark",
                ]
              : ["Original", "Corners"]
            ).map((s) => (
              <button
                key={s}
                className={s === mode ? "on" : ""}
                onClick={() => {
                  set(s);
                  z(1);
                }}
              >
                {s}
              </button>
            ))}
          </div>
        )}
        {fix && (
          <>
            <small>
              Drag handles clockwise from top left. Reinspection resets
              automated proposals and regions.
            </small>
            <button className="primary" onClick={() => measure({ points })}>
              Apply corners
            </button>
          </>
        )}
        {lines && (
          <>
            <div className="four">
              {["Left", "Right", "Top", "Bottom"].map((label, i) => (
                <label key={i}>
                  {label} px
                  <input
                    type="number"
                    value={guide[i]}
                    min="2"
                    max="190"
                    onChange={(e) =>
                      g(
                        guide.map((x, j) =>
                          i === j ? Number(e.target.value) : x,
                        ),
                      )
                    }
                  />
                </label>
              ))}
            </div>
            <button
              className="primary"
              onClick={() => measure({ points: r.quad, guide })}
            >
              Apply margins
            </button>
          </>
        )}
        {mark && (
          <label>
            Click the card to mark a region
            <select value={kind} onChange={(e) => k(e.target.value)}>
              {[
                "surface",
                "edges",
                "corners",
                "scratch",
                "dent",
                "print line",
              ].map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
          </label>
        )}
        <div className="row">
          <small>{r ? r.ms + " ms · " + r.model : "Source photo"}</small>
          <div className="flex">
            {src && (
              <FileButton onFiles={(fs) => replace(side, fs[0])} cls="small">
                Replace {side}
              </FileButton>
            )}
            {src && side === "back" && (
              <button className="small" onClick={() => replace(side, null)}>
                Remove back
              </button>
            )}
          </div>
        </div>
      </fieldset>
    </section>
  );
}
function Split({ name, v }) {
  return (
    <div className="split">
      <div className="row">
        <small>{name}</small>
        <strong>
          {v} / {+(100 - v).toFixed(1)}
        </strong>
      </div>
      <div className="track">
        <div style={{ width: v + "%" }} />
      </div>
    </div>
  );
}
function Condition({ r, current, side, edit, panel, busy }) {
  if (!r)
    return (
      <p>
        {busy
          ? "Analysing photographs…"
          : current.fail[side]
            ? "No grade issued. Use the correction tools or replace the photograph."
            : "Attach a photo to inspect this side."}
      </p>
    );
  const marks = findings(current, side);
  return (
    <div className="stack">
      <div className="row">
        <h2>{side === "front" ? "Front" : "Reverse"} centring</h2>
        {r.sub.centring ? (
          <Tag>Band {r.sub.centring}</Tag>
        ) : (
          <Tag hot>Measure only</Tag>
        )}
      </div>
      {r.margins && (
        <>
          <Split name="Left / right" v={r.margins.left} />
          <Split name="Top / bottom" v={r.margins.top} />
          <small>
            Margins L/R/T/B · {r.margins.px.join(" / ")} px on 630 × 880
          </small>
        </>
      )}
      {r.warnings.length > 0 && (
        <div className="warning">{r.warnings.join(" ")}</div>
      )}
      <hr />
      <div className="row">
        <h2>Review regions</h2>
        <Tag hot={marks.some((x) => !current.flags[x.id])}>
          {marks.filter((x) => current.flags[x.id]).length} / {marks.length}{" "}
          checked
        </Tag>
      </div>
      {!marks.length && (
        <p>
          No candidate regions detected. Check the image manually for wear and
          print defects.
        </p>
      )}
      {marks.map((m, i) => (
        <div className="region" key={m.id}>
          <div className="row">
            <b>
              <em>{i + 1}</em>
              {m.label}
            </b>
            <small>
              {m.score
                ? (m.score < 0.5 ? "Pixel rule · " : "Model ") +
                  Math.round(m.score * 100) +
                  "%"
                : m.score === null
                  ? "Rule"
                  : "Grader"}
            </small>
          </div>
          <div className="flex">
            {["Confirmed", "Dismissed"].map((v, j) => (
              <button
                className={"small " + (current.flags[m.id] === v ? "on" : "")}
                key={v}
                onClick={() => edit({ flags: { ...current.flags, [m.id]: v } })}
              >
                {j ? "Dismiss" : "Confirm"}
              </button>
            ))}
          </div>
        </div>
      ))}
      <small>
        Scores are synthetic model outputs. Check pale artwork and reflections.
        Use Mark to flag anything missed.
      </small>
      <button className="primary full" onClick={() => panel(1)}>
        Review identity <ArrowRight />
      </button>
    </div>
  );
}
function Identity({ current, edit, panel, meta }) {
  const [query, search] = use("");
  const r = current.reports.front;
  if (!r) return <p>Inspect the front first.</p>;
  const candidates = query
    ? meta.entries
        .filter((x) =>
          (x.name + " " + x.series + " " + x.number)
            .toLowerCase()
            .includes(query.toLowerCase()),
        )
        .map((x) => ({ ...x, card_id: x.id, meta: x }))
    : r.match.candidates;
  return (
    <div className="stack">
      <div className="row">
        <h2>Front identity</h2>
        <Tag hot={!r.agreed}>
          {r.agreed ? "OCR + visual match" : "Confirm manually"}
        </Tag>
      </div>
      <details>
        <summary>OCR · {r.ocr.title || "No title read"}</summary>
        {r.ocr.words.map((w, i) => (
          <div className="row" key={i}>
            <span>{w.text}</span>
            <small>{Math.round(w.score * 100)}%</small>
          </div>
        ))}
      </details>
      <input
        value={query}
        onChange={(e) => search(e.target.value)}
        placeholder="Find another print or set"
        aria-label="Find a print"
      />
      <div className="candidates">
        {candidates.map((x) => (
          <button
            key={x.card_id}
            className={
              "candidate " + (current.identity === x.card_id ? "selected" : "")
            }
            onClick={() =>
              edit({
                identity: x.card_id,
                custom: true,
                meta: {
                  name: x.name,
                  series: x.meta.series,
                  number: x.meta.number,
                  language: x.meta.language,
                  variant: x.meta.variant,
                },
              })
            }
          >
            <img src={media(x.card_id, "reference")} alt="" />
            <strong>{x.name}</strong>
            <small>
              {x.good_matches !== undefined
                ? x.good_matches + " matches"
                : x.number}
            </small>
          </button>
        ))}
      </div>
      <button
        className="small"
        onClick={() =>
          edit({
            identity: null,
            custom: true,
            meta: { ...blankMeta(), name: r.ocr.title, number: r.ocr.number },
          })
        }
      >
        None of these · use OCR
      </button>
      <div className="two">
        {Object.entries(names).map(([k, n]) => (
          <label key={k}>
            {n}
            <input
              maxLength={k === "name" ? 54 : 32}
              value={current.meta[k]}
              onChange={(e) =>
                edit({
                  meta: { ...current.meta, [k]: e.target.value },
                  custom: true,
                  identity: null,
                })
              }
            />
          </label>
        ))}
      </div>
      <small>
        Ranked by ORB feature matches. Confirm all metadata against the
        original. No authentication implied.
      </small>
      <button className="full primary" onClick={() => panel(2)}>
        Review grade <ArrowRight />
      </button>
    </div>
  );
}
function record(i, rev = 1) {
  return {
    ...i,
    date: new Date().toISOString(),
    rev,
    grade: suggest(i.scores) || "—",
    suggestion: suggest(i.reports.front?.sub || {}),
    dual: !!i.back,
  };
}
function Label({ record: r }) {
  return (
    <img
      className="label"
      alt="Draft grade label"
      src={"data:image/svg+xml;charset=utf-8," + encodeURIComponent(label(r))}
    />
  );
}
function Decision({ current: i, edit, commit, panel, choose }) {
  const [ack, tick] = use(false);
  useEffect(() => {
    tick(false);
  }, [i]);
  const r = i.reports.front;
  if (!r) return <p>Inspect the front to start a decision.</p>;
  const remaining = blockers(i);
  const propose = suggest(r.sub);
  function modify(o) {
    edit(o);
    tick(false);
  }
  return (
    <div className="stack">
      <div className="grade row">
        <div>
          <small>Grader decision</small>
          <h2>{suggest(i.scores) || "Pending"}</h2>
        </div>
        <span>
          Front proposal
          <br />
          <b>{propose || "Manual only"}</b>
        </span>
      </div>
      <small>
        Illustrative front bands and wear heuristics. Rear findings are for your
        review. Adjust scores for both sides. Region decisions do not change
        your scores.
      </small>
      <div className="four">
        {units.map((k) => (
          <label key={k}>
            {k}
            <select
              value={i.scores[k] || ""}
              onChange={(e) =>
                modify({ scores: { ...i.scores, [k]: +e.target.value } })
              }
            >
              <option value="">—</option>
              {Array.from({ length: 10 }, (_, j) => (
                <option key={j}>{10 - j}</option>
              ))}
            </select>
          </label>
        ))}
      </div>
      <label>
        Decision note · {i.note.length}/144
        <textarea
          placeholder="Explain any overrides or missing evidence"
          maxLength={144}
          value={i.note}
          onChange={(e) => modify({ note: e.target.value })}
        />
      </label>
      <div className="row">
        <strong>Draft label</strong>
        <div className="flex">
          {Object.entries(colors).map(([n, c]) => (
            <button
              key={n}
              aria-label={n}
              onClick={() => modify({ color: n })}
              className={"swatch " + (n === i.color ? "picked" : "")}
              style={{ background: c }}
            />
          ))}
        </div>
      </div>
      <Label record={record(i)} />
      {remaining.length > 0 && (
        <div className="warning">
          {remaining.map((x) => (
            <div key={x}>{x}</div>
          ))}
          <button
            className="small"
            onClick={() => {
              choose(
                findings(i, "back").some((x) => !i.flags[x.id])
                  ? "back"
                  : "front",
              );
              panel(0);
            }}
          >
            Inspect
          </button>
        </div>
      )}
      <label className="check">
        <input
          type="checkbox"
          checked={ack}
          onChange={(e) => tick(e.target.checked)}
        />
        I checked the available images, identity, flags and final scores.
      </label>
      <button
        disabled={!!remaining.length || !ack || i.reviewed}
        onClick={commit}
        className="full primary"
      >
        <FileCheck2 />
        {i.reviewed ? "Decision saved" : "Save decision"}
      </button>
    </div>
  );
}
function Catalogue({ meta, addSample, busy }) {
  const [query, set] = use("");
  return (
    <>
      <div className="title row">
        <div>
          <div className="micro">REFERENCE LIBRARY</div>
          <h1>Print catalogue</h1>
        </div>
        <input
          className="search"
          placeholder="Search title or number"
          value={query}
          onChange={(e) => set(e.target.value)}
        />
      </div>
      <p>
        Original synthetic prints. The Atlas series includes a reverse. Studio
        studies include separate clean and worn examples.
      </p>
      <div className="gallery">
        {meta.entries
          .filter((s) =>
            (s.name + s.number + s.series)
              .toLowerCase()
              .includes(query.toLowerCase()),
          )
          .map((s) => (
            <section key={s.id} className="card pad stack">
              <img loading="lazy" alt={s.name} src={media(s.id, "reference")} />
              <h3>{s.name}</h3>
              <small>
                {s.series} · {s.number}
              </small>
              <div className="flex">
                <button
                  disabled={busy}
                  className="small"
                  onClick={() => addSample(s)}
                >
                  Inspect
                </button>
                {s.id.startsWith("card") && (
                  <button
                    disabled={busy}
                    className="small"
                    onClick={() => addSample(s, true)}
                  >
                    Worn
                  </button>
                )}
              </div>
            </section>
          ))}
      </div>
    </>
  );
}
function Exports({ r }) {
  return (
    <div className="flex">
      <button
        className="primary"
        onClick={() =>
          download(
            "GradeBench-" + r.uid.slice(0, 8) + "-R" + r.rev + ".svg",
            label(r),
            "image/svg+xml",
          )
        }
      >
        <Download />
        Label SVG
      </button>
      <button
        onClick={() =>
          download(
            "GradeBench-" + r.uid.slice(0, 8) + ".json",
            JSON.stringify(r, null, 2),
          )
        }
      >
        Evidence JSON
      </button>
    </div>
  );
}
function Records({ history, reopen, discard, busy }) {
  return (
    <>
      <div className="title row">
        <h1>Decisions</h1>
        <button disabled={!history.length} onClick={() => sheet(history)}>
          <Download />
          Export CSV
        </button>
      </div>
      <InfoBox>
        Local to this browser. Evidence exports include images. Reopening a
        revision replaces unsaved edits on that card.
      </InfoBox>
      {!history.length && (
        <div className="empty card">
          Your first saved decision will appear here.
        </div>
      )}
      <div className="history">
        {history.map((r) => (
          <section className="card pad stack" key={r.uid + r.date}>
            <div className="row">
              <b>{r.meta.name}</b>
              <small>{fmt(r.date)}</small>
            </div>
            <Label record={r} />
            <div className="row">
              <small>
                Proposed {r.suggestion || "manual"} → Saved {r.grade}
              </small>
              <button disabled={busy} onClick={() => reopen(r)}>
                Reopen
              </button>
            </div>
            <Exports r={r} />
            <button className="quiet small" onClick={() => discard(r)}>
              Remove revision
            </button>
          </section>
        ))}
      </div>
    </>
  );
}
function Metrics({ list, history, meta }) {
  const events = list.flatMap((i) => i.audit),
    good = events.filter((x) => !x.error),
    front = good.filter((x) => x.face === "front");
  const model = meta.model,
    proposed = history.filter((x) => x.suggestion);
  const ratio = (a, b) => (b ? Math.round((100 * a) / b) + "%" : "—");
  return (
    <>
      <div className="title">
        <div className="micro">QUALITY CONTROL</div>
        <h1>Inspection performance</h1>
      </div>
      <p>
        Current queue, including repeated measurements. These are workflow
        indicators. A visual match is not a verified identification.
      </p>
      <div className="metrics">
        {[
          ["Inspections", events.length],
          ["Failed reads", events.length - good.length],
          [
            "Mean inference",
            good.length
              ? Math.round(good.reduce((n, e) => n + e.ms, 0) / good.length) +
                " ms"
              : "—",
          ],
          [
            "Front title read",
            ratio(front.filter((e) => e.ocr).length, front.length),
          ],
          [
            "Grade overrides",
            ratio(
              proposed.filter((r) => r.grade !== r.suggestion).length,
              proposed.length,
            ),
          ],
        ].map(([s, v]) => (
          <div key={s} className="card pad">
            <small>{s}</small>
            <h1>{v}</h1>
          </div>
        ))}
      </div>
      <div className="history">
        <section className="card pad stack">
          <div className="row">
            <h2>Border model</h2>
            <Tag>{model.version}</Tag>
          </div>
          <p>
            Logistic regression on {model.training} synthetic dark-border
            patches. The {model.test} independent test patches include stronger
            blur. Scores describe simulated whitening only.
          </p>
          {Object.entries({
            "Detected scuffs": model.tp,
            "Missed scuffs": model.fn,
            "False alerts": model.fp,
            "Correct clean calls": model.tn,
          }).map(([l, n]) => (
            <div key={l}>
              <div className="row">
                <span>{l}</span>
                <b>{n}</b>
              </div>
              <div className="track">
                <div style={{ width: n + "%" }} />
              </div>
            </div>
          ))}
          <small>
            Precision {ratio(model.tp, model.tp + model.fp)} · Recall{" "}
            {ratio(model.tp, model.tp + model.fn)}. No accuracy claim on real
            cards.
          </small>
        </section>
        <section className="card pad stack">
          <h2>Review protocol</h2>
          <p>
            1. Capture both sides in even light. Check the corner and frame
            guides before trusting the splits.
          </p>
          <p>
            2. Check highlighted candidates. The model looks for whitening on
            dark borders. Compact pale patches use colour rules. Add scratches,
            dents or other marks manually.
          </p>
          <p>
            3. Compare the three closest catalogue prints. Unknown or disputed
            identities require manual scoring. Verify text and number against
            the scan.
          </p>
          <p>
            4. Review both sides. The front proposal uses a centring band and
            deducts two points per flagged region in each wear category, with a
            floor of five. OC applies when centring is at least two points below
            the weakest other score.
          </p>
          <p>
            5. Record the reasoning and export the draft. No calibrated size
            measurements, authentication or official grades.
          </p>
          <a
            href="https://github.com/malikwaqas077/gradebench"
            target="_blank"
            rel="noreferrer"
          >
            Source, methods and limitations ↗
          </a>
        </section>
      </div>
    </>
  );
}
export default App;
