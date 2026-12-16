export const api = "/gradebench/api";
export const units = ["centring", "corners", "edges", "surface"];
export const colors = {
  Ocean: "#075b73",
  Forest: "#076c53",
  Plum: "#703c77",
  Graphite: "#213143",
  Carmine: "#a13845",
};
export function suggest(g) {
  if (!units.every((k) => g[k] >= 1 && g[k] <= 10)) return null;
  const rest = Math.min(g.corners, g.edges, g.surface);
  return g.centring <= rest - 2
    ? rest + " OC"
    : String(Math.min(rest, g.centring));
}
export const key = () => crypto.randomUUID();
export const dataUrl = (r) => "data:image/jpeg;base64," + r.photo;
export const media = (id, side) => api + "/image/" + id + "/" + side;
export const blankMeta = () => ({
  name: "",
  series: "",
  number: "",
  variant: "",
  language: "",
});
export const initial = (name, front, back = null) => ({
  uid: key(),
  name,
  front,
  back,
  reports: {},
  fail: {},
  scores: {},
  meta: blankMeta(),
  actions: [],
  audit: [],
  note: "",
  color: "Ocean",
  reviewed: false,
  manual: [],
  flags: {},
});
export const toURL = (blob) =>
  new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result);
    reader.onerror = reject;
    reader.readAsDataURL(blob);
  });
export async function analyse(source, side, params = {}) {
  const file = await (await fetch(source)).blob();
  const form = new FormData();
  form.append("file", file, "photo.jpg");
  form.append("controls", JSON.stringify({ ...params, back: side === "back" }));
  const response = await fetch(api + "/inspect", {
    method: "POST",
    body: form,
    signal: AbortSignal.timeout(60000),
  });
  if (!response.ok)
    throw new Error(
      (await response.json().catch(() => null))?.detail ||
        "Inspection failed. Retry with a smaller photo.",
    );
  return response.json();
}
export function assigned(item, side, report) {
  let updates = {};
  if (side === "front") {
    const hit = report.match.confident ? report.match.candidates[0] : null;
    const read = hit
      ? { name: hit.name, ...hit.meta }
      : { ...blankMeta(), name: report.ocr.title, number: report.ocr.number };
    updates = {
      meta: item.custom ? item.meta : read,
      scores: { ...report.sub },
      identity: hit?.card_id || null,
    };
  }
  const flags = Object.fromEntries(
    Object.entries(item.flags).filter(([k]) => !k.startsWith(side)),
  );
  return {
    ...item,
    ...updates,
    flags,
    manual: item.manual.filter((m) => m.side !== side),
    reports: { ...item.reports, [side]: report },
    fail: { ...item.fail, [side]: null },
    reviewed: false,
  };
}
export const findings = (item, side) => [
  ...(item.reports[side]?.marks || []).map((x, i) => ({
    ...x,
    id: side + "-" + i,
  })),
  ...item.manual.filter((x) => x.side === side),
];
export function blockers(item) {
  const out = [];
  if (!item.reports.front || item.fail.front)
    out.push("Inspect a front photograph.");
  if (item.back && (!item.reports.back || item.fail.back))
    out.push("Inspect or remove the reverse.");
  if (!item.meta.name.trim()) out.push("Confirm a title in Identity.");
  if (!suggest(item.scores)) out.push("Set all four subgrades.");
  if (
    ["front", "back"].some((s) =>
      findings(item, s).some((x) => !item.flags[x.id]),
    )
  )
    out.push("Review each highlighted region on both sides.");
  if (
    (item.reports.front?.warnings.length ||
      item.reports.back?.warnings.length ||
      !item.identity ||
      !item.back ||
      suggest(item.scores) !== suggest(item.reports.front?.sub || {})) &&
    !item.note.trim()
  )
    out.push(
      "Explain overrides, limited evidence or missing sides in the note.",
    );
  return out;
}
function xml(s) {
  return String(s)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
}
export function label(r) {
  const color = colors[r.color];
  let text = (s, x, y, size, bold = false, ink = "#1c2e42", max = 540) =>
    '<text font-family="Arial,sans-serif" x="' +
    x +
    '" y="' +
    y +
    '" font-size="' +
    size +
    '" font-weight="' +
    (bold ? 700 : 400) +
    '" fill="' +
    ink +
    '" ' +
    (s.length * size * 0.62 > max
      ? ' textLength="' + max + '" lengthAdjust="spacingAndGlyphs"'
      : "") +
    ">" +
    xml(s) +
    "</text>";
  const parts =
    r.note.replace(/\s+/g, " ").match(/.{1,57}(?:\s|$)|.{1,57}/g) || [];
  return (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 356" width="800" height="356"><rect width="800" height="356" rx="18" fill="#fcfcf8"/><path d="M0 0H800V59H0Z" fill="' +
    color +
    '"/>' +
    text("GRADEBENCH    /    DRAFT", 26, 38, 22, true, "#ffffff") +
    text(
      r.uid.slice(0, 8).toUpperCase() + "   •   R" + r.rev,
      593,
      38,
      19,
      true,
      "#ffffff",
      186,
    ) +
    text(r.meta.name, 26, 110, 34, true) +
    text(
      [r.meta.series, r.meta.number].filter(Boolean).join("   /   "),
      26,
      145,
      20,
    ) +
    text(
      [r.meta.language, r.meta.variant, r.dual ? "Both sides" : "Front only"]
        .filter(Boolean)
        .join("   ·   "),
      26,
      177,
      18,
    ) +
    text(r.grade, 598, 143, 55, true, color, 173) +
    text(
      units.map((k) => k.toUpperCase() + " " + r.scores[k]).join("     /     "),
      26,
      219,
      19,
      true,
      color,
      734,
    ) +
    parts
      .slice(0, 3)
      .map((s, i) => text(s, 26, 251 + i * 22, 17, false, "#263a50", 742))
      .join("") +
    text(
      "Independent study   •   Not an Ace certification   •   " +
        r.date.slice(0, 10),
      26,
      333,
      16,
      false,
      "#56667a",
      745,
    ) +
    "</svg>"
  );
}
export function download(filename, data, type = "application/json") {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([data], { type }));
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 5000);
}
export function sheet(history) {
  const header = [
    "ID",
    "Revision",
    "Date",
    "Print",
    "Set",
    "No.",
    "Variant",
    "Language",
    "Grade",
    ...units,
    "Suggested",
    "Note",
  ];
  const rows = history.map((r) => [
    r.uid,
    r.rev,
    r.date,
    r.meta.name,
    r.meta.series,
    r.meta.number,
    r.meta.variant,
    r.meta.language,
    r.grade,
    ...units.map((k) => r.scores[k]),
    r.suggestion,
    r.note,
  ]);
  download(
    "GradeBench-reviews.csv",
    [header, ...rows]
      .map((row) =>
        row
          .map(
            (v) =>
              '"' +
              String(v ?? "")
                .replace(/^\s*[=+@\-]/, "'$&")
                .replaceAll('"', '""') +
              '"',
          )
          .join(","),
      )
      .join("\r\n"),
    "text/csv",
  );
}
