/** Escape text for safe HTML embedding. */
const esc = (value) =>
  String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");

const statusTone = (status) => {
  if (status === "bad") return { bg: "#fef2f2", fg: "#b91c1c", label: "Attention" };
  if (status === "warn") return { bg: "#fffbeb", fg: "#92400e", label: "Review" };
  if (status === "ok") return { bg: "#ecfdf5", fg: "#047857", label: "OK" };
  return { bg: "#f3f1ec", fg: "#66706a", label: "Info" };
};

const severityTone = (severity = "") => {
  const s = String(severity).toLowerCase();
  if (s.includes("critical")) return { bg: "#fef2f2", fg: "#b91c1c" };
  if (s.includes("high")) return { bg: "#fff7ed", fg: "#9a3412" };
  if (s.includes("medium") || s.includes("elevated")) return { bg: "#fffbeb", fg: "#92400e" };
  if (s.includes("low")) return { bg: "#ecfdf5", fg: "#047857" };
  return { bg: "#f3f1ec", fg: "#66706a" };
};

const renderTable = (table) => {
  if (!table?.rows?.length) return "";
  const colCount = Math.max(table.headers?.length || 0, ...table.rows.map((r) => r.length));
  const headers =
    table.headers?.length === colCount
      ? table.headers
      : Array.from({ length: colCount }, (_, i) => table.headers?.[i] || "");

  const head =
    headers.some(Boolean)
      ? `<thead><tr>${headers
          .map(
            (h) =>
              `<th>${esc(h || "—")}</th>`
          )
          .join("")}</tr></thead>`
      : "";

  const body = table.rows
    .map((row) => {
      const cells = Array.from({ length: colCount }, (_, ci) => {
        const cell = row[ci] || { text: "", tone: "neutral" };
        const cls =
          cell.tone === "ok" ? "tone-ok" : cell.tone === "bad" ? "tone-bad" : "";
        return `<td class="${cls}">${esc(cell.text || "—")}</td>`;
      }).join("");
      return `<tr>${cells}</tr>`;
    })
    .join("");

  return `<div class="table-wrap"><table>${head}<tbody>${body}</tbody></table></div>`;
};

const renderSectionCard = (section, index) => {
  const tone = statusTone(section.status);
  const paragraphs = (section.paragraphs || [])
    .map((p) => `<p class="body">${esc(p)}</p>`)
    .join("");
  const tables = (section.tables || []).map(renderTable).join("");
  const subs = (section.subsections || [])
    .map((sub) => {
      const subPs = (sub.paragraphs || []).map((p) => `<p class="muted">${esc(p)}</p>`).join("");
      const subTables = (sub.tables || []).map(renderTable).join("");
      return `<div class="subcard"><h4>${esc(sub.title)}</h4>${subPs}${subTables}</div>`;
    })
    .join("");

  return `
  <details class="card" ${index < 2 ? "open" : ""}>
    <summary>
      <span class="pill" style="background:${tone.bg};color:${tone.fg}">${esc(tone.label)}</span>
      <span class="summary-main">
        <span class="summary-title">${esc(section.title)}</span>
        ${section.preview ? `<span class="summary-preview">${esc(section.preview)}</span>` : ""}
      </span>
    </summary>
    <div class="card-body">
      ${paragraphs || ""}${tables || ""}${subs || ""}
      ${!paragraphs && !tables && !subs ? `<p class="muted">No additional detail in this section.</p>` : ""}
    </div>
  </details>`;
};

const renderFindingCard = (finding) => {
  const tone = severityTone(finding.severity);
  return `
  <details class="card">
    <summary>
      <span class="pill" style="background:${tone.bg};color:${tone.fg}">${esc(finding.severity || "Info")}</span>
      <span class="summary-main">
        <span class="summary-title">${esc(finding.name)}</span>
        ${finding.description ? `<span class="summary-preview">${esc(finding.description)}</span>` : ""}
      </span>
    </summary>
    <div class="card-body">
      ${finding.description ? `<p class="label">Description</p><p class="body">${esc(finding.description)}</p>` : ""}
      ${finding.impact ? `<p class="label">Impact</p><p class="body">${esc(finding.impact)}</p>` : ""}
      ${finding.evidence ? `<p class="label">Evidence</p><pre class="evidence">${esc(finding.evidence)}</pre>` : ""}
      ${finding.remediation ? `<p class="label">Remediation</p><p class="body">${esc(finding.remediation)}</p>` : ""}
    </div>
  </details>`;
};

/**
 * Build a standalone HTML preview that mirrors the PentestAI portal Results UI
 * (dark shell + soft cards), instead of dumping the legacy report template.
 */
export function buildPortalPreviewHtml({
  scanName,
  scanType,
  statusLabel,
  target,
  startedLabel,
  summary,
  conclusion,
  risk,
  counts,
  totalFindings,
  reportSections = [],
  findings = [],
  logoUrl = "",
}) {
  const metric = (label, value, color) =>
    `<div class="metric"><p class="metric-label">${esc(label)}</p><p class="metric-value" style="color:${color}">${esc(
      String(value ?? 0)
    )}</p></div>`;

  const sectionsHtml = reportSections.map(renderSectionCard).join("");
  const findingsHtml = findings.length
    ? findings.map(renderFindingCard).join("")
    : `<div class="empty"><p class="empty-title">No priority findings</p><p class="muted">No severity-flagged items for this assessment.</p></div>`;

  return `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>${esc(scanName || "PentestAI report")} · Preview</title>
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;500;600;700&family=Sora:wght@400;500;600;700&display=swap" rel="stylesheet" />
  <style>
    :root {
      --ink: #152018;
      --mute: #66706a;
      --line: #ddd8cf;
      --canvas: #f3f1ec;
      --panel: #fffcf7;
      --accent: #0b6e4f;
      --shell: #070b09;
      --shell-heading: #f8fafc;
      --shell-sub: #cbd5e1;
      --shell-muted: #94a3b8;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      color: var(--ink);
      font-family: "Instrument Sans", ui-sans-serif, system-ui, sans-serif;
      background:
        radial-gradient(1200px 600px at 20% -10%, rgba(11,110,79,0.18), transparent 55%),
        radial-gradient(900px 500px at 90% 0%, rgba(196,92,38,0.12), transparent 50%),
        linear-gradient(180deg, #0a100d 0%, #070b09 40%, #050807 100%);
      min-height: 100vh;
    }
    .shell {
      max-width: 980px;
      margin: 0 auto;
      padding: 28px 18px 64px;
    }
    .topbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      margin-bottom: 28px;
    }
    .brand {
      display: flex;
      align-items: center;
      gap: 10px;
      color: var(--shell-heading);
      font-family: "Sora", sans-serif;
      font-weight: 600;
      font-size: 1.05rem;
    }
    .brand img { width: 36px; height: 36px; border-radius: 10px; }
    .brand small {
      display: block;
      font-family: "Instrument Sans", sans-serif;
      font-size: 10px;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: var(--shell-muted);
      font-weight: 600;
    }
    .actions { display: flex; gap: 8px; }
    .btn {
      border: 1px solid rgba(255,255,255,0.16);
      background: rgba(255,255,255,0.06);
      color: #e2e8f0;
      border-radius: 999px;
      padding: 0.55rem 1rem;
      font: 600 13px/1 "Instrument Sans", sans-serif;
      cursor: pointer;
    }
    .btn:hover { background: rgba(255,255,255,0.12); }
    .btn-primary {
      background: #fffcf7;
      color: var(--ink);
      border-color: transparent;
    }
    .hero {
      margin-bottom: 22px;
      color: var(--shell-heading);
    }
    .kicker {
      font-size: 11px;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: #34d399;
      font-weight: 700;
      margin: 0 0 8px;
    }
    .hero h1 {
      font-family: "Sora", sans-serif;
      font-size: clamp(1.7rem, 3vw, 2.35rem);
      margin: 0;
      letter-spacing: -0.02em;
    }
    .hero .sub {
      margin-top: 10px;
      color: var(--shell-sub);
      font-size: 0.95rem;
      line-height: 1.5;
      word-break: break-word;
    }
    .panel {
      background:
        linear-gradient(135deg, rgba(255,252,247,0.98), rgba(243,241,236,0.94));
      border: 1px solid rgba(221,216,207,0.9);
      border-radius: 24px;
      padding: 22px 22px;
      margin-bottom: 18px;
      box-shadow: 0 18px 50px rgba(0,0,0,0.22);
    }
    .section-title {
      font-family: "Sora", sans-serif;
      font-size: 1.15rem;
      font-weight: 600;
      color: var(--shell-heading);
      margin: 28px 0 6px;
    }
    .section-sub {
      color: var(--shell-muted);
      font-size: 0.9rem;
      margin: 0 0 12px;
    }
    .label {
      font-size: 11px;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: var(--mute);
      font-weight: 700;
      margin: 0 0 6px;
    }
    .display {
      font-family: "Sora", sans-serif;
      font-size: 1.45rem;
      font-weight: 600;
      margin: 0 0 12px;
      color: var(--ink);
    }
    .body { color: #3f4650; line-height: 1.6; margin: 0 0 10px; white-space: pre-wrap; }
    .muted { color: var(--mute); line-height: 1.55; margin: 0; }
    .risk {
      display: inline-flex;
      flex-direction: column;
      border-radius: 16px;
      border: 1px solid currentColor;
      padding: 12px 14px;
      min-width: 140px;
    }
    .summary-grid {
      display: flex;
      flex-wrap: wrap;
      gap: 18px;
      justify-content: space-between;
      align-items: flex-start;
    }
    .metrics {
      display: grid;
      grid-template-columns: repeat(6, minmax(0, 1fr));
      gap: 0;
      overflow: hidden;
    }
    .metric {
      padding: 16px 14px;
      border-right: 1px solid var(--line);
    }
    .metric:last-child { border-right: none; }
    .metric-label {
      font-size: 11px;
      letter-spacing: 0.14em;
      text-transform: uppercase;
      color: var(--mute);
      margin: 0;
    }
    .metric-value {
      font-family: "Sora", sans-serif;
      font-size: 1.85rem;
      font-weight: 600;
      margin: 8px 0 0;
      letter-spacing: -0.03em;
    }
    .stack { display: grid; gap: 0; }
    .card {
      background: var(--panel);
      border: 1px solid var(--line);
      border-bottom: none;
    }
    .card:first-child { border-radius: 24px 24px 0 0; }
    .card:last-child { border-radius: 0 0 24px 24px; border-bottom: 1px solid var(--line); }
    .card:only-child { border-radius: 24px; border-bottom: 1px solid var(--line); }
    .card summary {
      list-style: none;
      cursor: pointer;
      display: flex;
      gap: 14px;
      align-items: flex-start;
      padding: 16px 18px;
    }
    .card summary::-webkit-details-marker { display: none; }
    .card summary:hover { background: rgba(243,241,236,0.65); }
    .pill {
      display: inline-flex;
      border-radius: 999px;
      padding: 4px 10px;
      font-size: 12px;
      font-weight: 700;
      flex-shrink: 0;
    }
    .summary-main { min-width: 0; flex: 1; display: grid; gap: 4px; }
    .summary-title { font-weight: 700; color: var(--ink); font-size: 0.95rem; }
    .summary-preview {
      color: var(--mute);
      font-size: 0.9rem;
      line-height: 1.45;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }
    details[open] .summary-preview { display: none; }
    .card-body { padding: 0 18px 18px 18px; display: grid; gap: 12px; }
    .subcard {
      border: 1px solid var(--line);
      background: rgba(255,255,255,0.55);
      border-radius: 16px;
      padding: 14px;
      display: grid;
      gap: 10px;
    }
    .subcard h4 {
      margin: 0;
      font-family: "Sora", sans-serif;
      font-size: 0.98rem;
    }
    .table-wrap {
      overflow-x: auto;
      border: 1px solid var(--line);
      border-radius: 14px;
    }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 0.9rem;
    }
    th {
      text-align: left;
      font-size: 11px;
      letter-spacing: 0.12em;
      text-transform: uppercase;
      color: var(--mute);
      background: rgba(243,241,236,0.7);
      padding: 10px 12px;
      border-bottom: 1px solid var(--line);
    }
    td {
      padding: 10px 12px;
      border-top: 1px solid rgba(221,216,207,0.7);
      vertical-align: top;
      color: var(--ink);
    }
    td.tone-ok { color: #047857; font-weight: 700; }
    td.tone-bad { color: #b91c1c; font-weight: 700; }
    .evidence {
      margin: 0;
      white-space: pre-wrap;
      background: var(--canvas);
      border: 1px solid var(--line);
      border-radius: 12px;
      padding: 12px;
      font-size: 12px;
      overflow-x: auto;
    }
    .meta-grid {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 14px;
    }
    .meta-grid dt { color: var(--mute); font-size: 0.85rem; }
    .meta-grid dd { margin: 4px 0 0; font-weight: 700; word-break: break-word; }
    .empty { text-align: center; padding: 36px 16px; }
    .empty-title { font-family: "Sora", sans-serif; font-weight: 600; margin: 0 0 6px; }
    @media (max-width: 860px) {
      .metrics { grid-template-columns: repeat(3, minmax(0, 1fr)); }
      .metric { border-bottom: 1px solid var(--line); }
      .meta-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    @media (max-width: 560px) {
      .metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .meta-grid { grid-template-columns: 1fr; }
    }
    @media print {
      body { background: white; }
      .actions { display: none; }
      .panel, .card { box-shadow: none; break-inside: avoid; }
      details { open: true; }
      details[open] .summary-preview, .summary-preview { display: block !important; -webkit-line-clamp: unset; }
    }
  </style>
</head>
<body>
  <div class="shell">
    <div class="topbar">
      <div class="brand">
        ${logoUrl ? `<img src="${esc(logoUrl)}" alt="PentestAI" />` : ""}
        <div>
          <div>PentestAI</div>
          <small>Scan console</small>
        </div>
      </div>
      <div class="actions">
        <button class="btn" onclick="window.print()">Print / PDF</button>
        <button class="btn btn-primary" onclick="window.close()">Close</button>
      </div>
    </div>

    <header class="hero">
      <p class="kicker">Security assessment</p>
      <h1>${esc(scanName || "Scan report")}</h1>
      <p class="sub">
        ${target && target !== "—" ? `Target · ${esc(target)} · ` : ""}${esc(scanType || "Scan")} · ${esc(
          statusLabel || "Completed"
        )}${startedLabel ? ` · ${esc(startedLabel)}` : ""}
      </p>
    </header>

    <section class="panel">
      <div class="summary-grid">
        <div style="flex:1;min-width:240px">
          <p class="label">Executive summary</p>
          <h2 class="display">Overall security posture</h2>
          <p class="body">${esc(
            summary ||
              "Assessment completed. Review severity metrics and technical sections below for the full posture."
          )}</p>
          ${
            conclusion
              ? `<p class="label" style="margin-top:16px">Recommendations</p><p class="body">${esc(conclusion)}</p>`
              : ""
          }
        </div>
        <div class="risk" style="color:${esc(risk?.fg || "#92400e")};background:${esc(
          risk?.bg || "#fffbeb"
        )}">
          <span class="label" style="opacity:.7">Risk level</span>
          <strong style="font-family:Sora,sans-serif;font-size:1.25rem;margin-top:4px">${esc(
            risk?.label || "—"
          )}</strong>
        </div>
      </div>
    </section>

    <h2 class="section-title">Security metrics</h2>
    <p class="section-sub">Counts from the generated assessment report</p>
    <section class="panel metrics" style="padding:0">
      ${metric("Total", totalFindings, "var(--ink)")}
      ${metric("Critical", counts?.Critical, "#b91c1c")}
      ${metric("High", counts?.High, "#c2410c")}
      ${metric("Medium", counts?.Medium, "#b45309")}
      ${metric("Low", counts?.Low, "#047857")}
      ${metric("Info", counts?.Info, "#475569")}
    </section>

    ${
      reportSections.length
        ? `<h2 class="section-title">Assessment report</h2>
           <p class="section-sub">${reportSections.length} sections · same order as the portal dashboard</p>
           <div class="stack">${sectionsHtml}</div>`
        : ""
    }

    <h2 class="section-title">${reportSections.length ? "Priority findings" : "Vulnerability findings"}</h2>
    <p class="section-sub">${findings.length ? `${findings.length} items` : "No severity-flagged findings"}</p>
    <div class="stack">${findingsHtml}</div>

    <h2 class="section-title">Result metadata</h2>
    <section class="panel">
      <dl class="meta-grid">
        <div><dt>Type</dt><dd>${esc(scanType || "—")}</dd></div>
        <div><dt>Status</dt><dd>${esc(statusLabel || "—")}</dd></div>
        <div><dt>Started</dt><dd>${esc(startedLabel || "—")}</dd></div>
        <div><dt>Generated by</dt><dd>PentestAI</dd></div>
      </dl>
    </section>
  </div>
  <script>
    // Expand all sections when printing so nothing is hidden.
    window.addEventListener('beforeprint', () => {
      document.querySelectorAll('details').forEach((d) => { d.dataset.wasOpen = d.open ? '1' : '0'; d.open = true; });
    });
    window.addEventListener('afterprint', () => {
      document.querySelectorAll('details').forEach((d) => { d.open = d.dataset.wasOpen === '1'; });
    });
  </script>
</body>
</html>`;
}
