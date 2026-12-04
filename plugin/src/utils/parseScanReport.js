/** Guidance for known security headers — explains status, not fabricated scan data. */
export const SECURITY_HEADER_GUIDANCE = {
  "content-security-policy": {
    explanation: "Restricts which sources can load scripts, styles, and other assets.",
    remediation: "Define a Content-Security-Policy that allowlists trusted origins and blocks inline/unsafe scripts where possible.",
  },
  "strict-transport-security": {
    explanation: "Forces browsers to use HTTPS for subsequent requests to this host.",
    remediation: "Serve Strict-Transport-Security with a sufficient max-age (and includeSubDomains when appropriate).",
  },
  "x-frame-options": {
    explanation: "Helps prevent clickjacking by controlling whether the page can be framed.",
    remediation: "Set X-Frame-Options to DENY or SAMEORIGIN, or use a CSP frame-ancestors directive.",
  },
  "x-content-type-options": {
    explanation: "Stops MIME-type sniffing that can lead to content-type confusion attacks.",
    remediation: "Set X-Content-Type-Options to nosniff on all responses.",
  },
  "referrer-policy": {
    explanation: "Controls how much referrer information is sent with navigations and requests.",
    remediation: "Set a privacy-preserving Referrer-Policy such as strict-origin-when-cross-origin or no-referrer.",
  },
  "permissions-policy": {
    explanation: "Limits access to powerful browser features (camera, mic, geolocation, etc.).",
    remediation: "Publish a Permissions-Policy that disables unused powerful features by default.",
  },
  "x-xss-protection": {
    explanation: "Legacy XSS filter header; modern browsers prefer CSP instead.",
    remediation: "Prefer a strong CSP. If retained for older clients, set X-XSS-Protection carefully (often 0 or 1; mode=block).",
  },
};

const clean = (s) => String(s || "").replace(/\s+/g, " ").trim();

const stripEmojiStatus = (status) =>
  clean(status)
    .replace(/[✅❌🟢🟡🟠🔴]/g, "")
    .trim();

function collectUntil(startEl, shouldStop) {
  const parts = [];
  let node = startEl?.nextSibling || null;
  while (node) {
    if (node.nodeType === 1 && shouldStop(node)) break;
    if (node.nodeType === 1) {
      const t = clean(node.textContent);
      if (t) parts.push(t);
    } else if (node.nodeType === 3) {
      const t = clean(node.textContent);
      if (t) parts.push(t);
    }
    node = node.nextSibling;
  }
  return clean(parts.join(" "));
}

function findHeading(doc, tag, re) {
  return Array.from(doc.querySelectorAll(tag)).find((el) => re.test(el.textContent || ""));
}

function parseSeverity(doc) {
  const counts = { Critical: 0, High: 0, Medium: 0, Low: 0, Info: 0 };
  const rows = Array.from(doc.querySelectorAll("tr"));
  rows.forEach((tr) => {
    const text = clean(tr.textContent);
    const m = text.match(/(Critical|High|Medium|Low|Info(?:rmational)?)\s*(?:Severity\s*Vulnerabilities)?\s*(\d+)/i);
    if (m) {
      const key = m[1].toLowerCase().startsWith("info") ? "Info" : m[1][0].toUpperCase() + m[1].slice(1).toLowerCase();
      counts[key] = Number(m[2]);
    }
  });
  return counts;
}

function parseSecurityHeaders(doc) {
  const table = doc.querySelector("table.security-headers");
  if (!table) return { grade: null, rows: [] };
  const gradeCell = table.querySelector("thead th:last-child");
  const grade = clean((gradeCell?.textContent || "").replace(/^Status/i, ""));
  const rows = Array.from(table.querySelectorAll("tbody tr")).map((tr) => {
    const tds = tr.querySelectorAll("td");
    const name = clean(tds[0]?.textContent).toLowerCase();
    const statusRaw = clean(tds[1]?.textContent);
    const present = /present/i.test(statusRaw) && !/not present/i.test(statusRaw);
    const guide = SECURITY_HEADER_GUIDANCE[name] || {
      explanation: "HTTP response security header evaluated during the assessment.",
      remediation: "Review vendor guidance for this header and enable it with a secure configuration.",
    };
    return {
      name,
      present,
      status: stripEmojiStatus(statusRaw) || (present ? "Present" : "Not Present"),
      value: present ? "Detected in response" : "—",
      explanation: guide.explanation,
      remediation: guide.remediation,
    };
  });
  return { grade, rows };
}

function parseCookieSecurity(doc) {
  const table = doc.querySelector("table.cookie-security");
  if (!table) {
    const empty = doc.querySelector(".cookie-security-empty");
    if (empty) {
      return { summary: clean(empty.textContent), rows: [], issueCount: 0 };
    }
    return { summary: null, rows: [], issueCount: 0 };
  }
  const head = clean(table.querySelector("thead th:last-child")?.textContent || "");
  const summary = head.replace(/^Issues/i, "").trim() || null;
  const rows = Array.from(table.querySelectorAll("tbody tr")).map((tr) => {
    const tds = Array.from(tr.querySelectorAll("td")).map((td) => clean(td.textContent));
    const name = clean((tds[0] || "").replace(/\(session\)|\(other\)/gi, ""));
    const secure = /✅/.test(tds[1] || "");
    const httponly = /✅/.test(tds[2] || "");
    const samesite = stripEmojiStatus(tds[3] || "") || "missing";
    const issues = stripEmojiStatus(tds[4] || "");
    return { name, secure, httponly, samesite, issues };
  });
  const issueCount = rows.filter((r) => r.issues && !/^none$/i.test(r.issues)).length;
  return { summary, rows, issueCount };
}

function parseDns(doc) {
  const sections = [];
  Array.from(doc.querySelectorAll("h3")).forEach((h) => {
    if (!/records/i.test(h.textContent || "")) return;
    const title = clean(h.textContent);
    const records = [];
    let node = h.nextElementSibling;
    while (node && node.tagName !== "H3" && node.tagName !== "H2") {
      if (node.tagName === "TABLE") {
        Array.from(node.querySelectorAll("tbody tr")).forEach((tr) => {
          const cells = Array.from(tr.querySelectorAll("td")).map((td) => clean(td.textContent));
          if (!cells.length) return;
          const joined = cells.join(" · ");
          if (/no .+ records found/i.test(joined)) {
            records.push({ label: "None found", detail: joined, configured: false });
          } else if (cells.length >= 2) {
            records.push({
              label: cells[0] || title,
              detail: cells.slice(1).join(" · "),
              configured: /yes|✅/i.test(joined),
            });
          }
        });
      }
      node = node.nextElementSibling;
    }
    if (records.length) sections.push({ title, records });
  });
  return sections;
}

function parsePorts(doc) {
  const ul = doc.querySelector(".open-ports-list");
  if (!ul) return { checked: false, ports: [] };
  const text = clean(ul.textContent.replace(/\.port-hidden[\s\S]*?\}/g, ""));
  if (!text || /no open ports/i.test(text)) return { checked: true, ports: [] };
  return {
    checked: true,
    ports: text
      .split(/,/)
      .map((p) => clean(p))
      .filter((p) => p && !/style|background|pointer/i.test(p)),
  };
}

function parseAssets(doc) {
  const grid = doc.querySelector(".asset-grid");
  if (!grid) return [];
  const items = Array.from(grid.querySelectorAll("div, span, li, p, a"))
    .map((el) => clean(el.textContent))
    .filter(Boolean);
  const unique = [...new Set(items)].filter(
    (t) =>
      t.length > 2 &&
      t.length < 120 &&
      !/upgrade to premium|not recognized|operable program|batch file|assetfinder/i.test(t)
  );
  return unique;
}

function parseFindingsFromReport(doc) {
  return Array.from(doc.querySelectorAll("h3"))
    .filter((h) => /^CVE-\d{4}-\d+/i.test(clean(h.textContent)))
    .map((h) => {
      const title = clean(h.textContent);
      const severityMatch = title.match(/\((?:Severity:\s*)?([^)]+)\)/i);
      let description = "";
      let remediation = "";
      let impact = "";
      let evidence = "";
      let node = h.nextElementSibling;
      while (node && node.tagName !== "H3" && node.tagName !== "H2") {
        const t = clean(node.textContent);
        if (/^description/i.test(t)) description = t.replace(/^description\s*:?\s*/i, "");
        else if (/^remediation|^recommendation/i.test(t)) remediation = t.replace(/^(remediation|recommendation)\s*:?\s*/i, "");
        else if (/^impact/i.test(t)) impact = t.replace(/^impact\s*:?\s*/i, "");
        else if (/^evidence|^proof/i.test(t)) evidence = t.replace(/^(evidence|proof)\s*:?\s*/i, "");
        else if (!description && t.length > 40) description = t;
        node = node.nextElementSibling;
      }
      return {
        name: title.replace(/\s*\(.*\)\s*$/, ""),
        severity: severityMatch?.[1] || "Info",
        description,
        remediation,
        impact,
        evidence,
        url: "",
      };
    });
}

function parseWaf(doc, reportText) {
  const wafH = findHeading(doc, "h3", /waf/i);
  if (wafH) {
    const text = collectUntil(wafH, (n) => n.tagName === "H2" || n.tagName === "H3");
    if (text) return text;
  }
  if (/web application firewall \(waf\) was detected/i.test(reportText)) {
    return "A Web Application Firewall (WAF) was detected during the assessment.";
  }
  if (/no waf/i.test(reportText)) {
    return "No Web Application Firewall (WAF) was detected.";
  }
  const m = reportText.match(/WAF[^.]*\./i);
  return m ? clean(m[0]) : "";
}

/**
 * Parse generated HTML report into structured dashboard data.
 * Uses the same report string as HTML/PDF export — no second analysis pipeline.
 */
export function parseScanReport(reportHtml = "") {
  const html = String(reportHtml || "");
  if (!html.trim()) {
    return {
      target: null,
      scanDate: null,
      summary: "",
      conclusion: "",
      severity: { Critical: 0, High: 0, Medium: 0, Low: 0, Info: 0 },
      securityHeaders: { grade: null, rows: [] },
      cookieSecurity: { summary: null, rows: [], issueCount: 0 },
      ports: [],
      portsChecked: false,
      subdomains: [],
      dns: [],
      waf: "",
      findings: [],
      hasReport: false,
    };
  }

  const doc = new DOMParser().parseFromString(html, "text/html");
  const target =
    clean((html.match(/<strong>\s*Target:\s*<\/strong>\s*([^<]+)/i) || [])[1]) || null;
  const scanDate =
    clean((html.match(/<strong>\s*Scan Date:\s*<\/strong>\s*([^<]+)/i) || [])[1]) || null;

  const summaryH = findHeading(doc, "h2", /^summary$/i);
  let summary = summaryH
    ? collectUntil(summaryH, (n) => n.tagName === "H2" || (n.classList && n.classList.contains("sev-table")))
    : "";
  // Drop leftover template commentary if still present
  summary = summary
    .replace(/Vulnerability Assessment and Penetration Testing \(VAPT\)[\s\S]*?impact\./i, "")
    .replace(/The purpose of this vulnerability assessment[\s\S]*?attention\./i, "")
    .trim();

  const conclusionH = findHeading(doc, "h2", /conclusion/i);
  const conclusion = conclusionH
    ? collectUntil(
        conclusionH,
        (n) => n.tagName === "H2" || (n.classList && n.classList.contains("footer-container"))
      )
    : "";

  return {
    target,
    scanDate,
    summary,
    conclusion,
    severity: parseSeverity(doc),
    securityHeaders: parseSecurityHeaders(doc),
    cookieSecurity: parseCookieSecurity(doc),
    ...(() => {
      const p = parsePorts(doc);
      return { ports: p.ports, portsChecked: p.checked };
    })(),
    subdomains: parseAssets(doc),
    dns: parseDns(doc),
    waf: parseWaf(doc, html),
    findings: parseFindingsFromReport(doc),
    hasReport: true,
  };
}

export function normalizeApiFindings(raw) {
  if (Array.isArray(raw)) {
    return raw
      .filter((v) => v && typeof v === "object" && (v.name || v.title || v.vulnerability || v.cve))
      .map((v) => ({
        name: v.name || v.title || v.vulnerability || v.cve,
        severity: v.severity || "Info",
        description: v.description || "",
        remediation: v.remediation || v.recommendation || v.solution || "",
        impact: v.impact || "",
        evidence: v.evidence || v.proof || "",
        url: v.url || v.endpoint || v.affected_url || "",
      }));
  }
  return [];
}

export function deriveRiskLevel(severity, headers) {
  const c = severity.Critical || 0;
  const h = severity.High || 0;
  const m = severity.Medium || 0;
  const missingHeaders = (headers?.rows || []).filter((r) => !r.present).length;
  if (c > 0) return { label: "Critical", tone: "text-red-700 bg-red-50 border-red-200" };
  if (h > 0) return { label: "High", tone: "text-orange-800 bg-orange-50 border-orange-200" };
  if (m > 0 || missingHeaders >= 5) return { label: "Elevated", tone: "text-amber-800 bg-amber-50 border-amber-200" };
  if (missingHeaders > 0) return { label: "Moderate", tone: "text-amber-800 bg-amber-50 border-amber-100" };
  return { label: "Low", tone: "text-emerald-800 bg-emerald-50 border-emerald-200" };
}
