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
  const cveFindings = Array.from(doc.querySelectorAll("h3"))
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

  // Endpoint / device reports: Finding Details table emitted by Device_generate_report
  const endpointRows = Array.from(doc.querySelectorAll("table.endpoint-findings tbody tr, table.endpoint-findings tr")).filter(
    (tr) => tr.querySelectorAll("td").length >= 2
  );
  const endpointFindings = endpointRows.map((tr) => {
    const tds = tr.querySelectorAll("td");
    const severity = clean(tds[0]?.textContent) || "Info";
    const blob = clean(tds[1]?.textContent);
    const remedMatch = blob.match(/Remediation:\s*(.+)$/i);
    const remediation = remedMatch ? clean(remedMatch[1]) : "";
    const withoutRemed = remedMatch ? clean(blob.slice(0, remedMatch.index)) : blob;
    // First line-ish chunk is title; remainder description
    const parts = withoutRemed.split(/(?<=\.)\s+/);
    const name = clean(parts[0] || withoutRemed).replace(/\.$/, "") || "Finding";
    const description = clean(parts.slice(1).join(" ")) || withoutRemed;
    return {
      name: name.length > 90 ? name.slice(0, 87) + "…" : name,
      severity,
      description: description === name ? "" : description,
      remediation,
      impact: "",
      evidence: "",
      url: "",
    };
  });

  return cveFindings.length ? cveFindings : endpointFindings;
}

function parseDeviceSections(lines = []) {
  const sections = {};
  let curNum = null;
  let curLines = [];
  const pat = /^===\s*(\d+)\.\s*(.+?)\s*===/;
  for (const raw of lines) {
    const line = String(raw || "").trim();
    const m = line.match(pat);
    if (m) {
      if (curNum != null) sections[curNum] = { lines: curLines };
      curNum = Number(m[1]);
      curLines = [];
    } else if (curNum != null) {
      curLines.push(line);
    }
  }
  if (curNum != null) sections[curNum] = { lines: curLines };
  return sections;
}

function deviceGet(lines, pattern, fallback = "") {
  const re = new RegExp(pattern, "i");
  for (const l of lines || []) {
    const m = String(l).match(re);
    if (m) return clean(m[1]);
  }
  return fallback;
}

/** Mirror backend collect_device_findings() so existing endpoint results show details. */
export function extractDeviceFindings(rawVulns) {
  if (!rawVulns || typeof rawVulns !== "object" || Array.isArray(rawVulns)) return [];
  const deviceLines = rawVulns["Device Scan"];
  if (!deviceLines) return [];
  const lines = Array.isArray(deviceLines) ? deviceLines : String(deviceLines).split(/\r?\n/);
  const sections = parseDeviceSections(lines);
  const findings = [];
  const add = (severity, name, description, remediation = "") => {
    findings.push({ name, severity, description, remediation, impact: "", evidence: "", url: "" });
  };

  const malware = rawVulns["Malware Scan"];
  const malwareLines = Array.isArray(malware) ? malware : String(malware || "").split(/\r?\n/);
  const unsafe = [];
  for (const l of malwareLines) {
    const parts = String(l).split("|").map((p) => p.trim());
    if (parts.length >= 3 && parts[2].toLowerCase() !== "safe") unsafe.push(parts[0]);
  }
  if (unsafe.length) {
    add("High", "Endpoint Malware Scan", `${unsafe.length} unsafe file(s) detected: ${unsafe.join(", ")}`, "Quarantine or remove the flagged files and re-run a full antivirus scan.");
  }

  const s1 = sections[1]?.lines || [];
  const timeStatus = deviceGet(s1, String.raw`Status\s*:\s*(.+)`);
  if (timeStatus && timeStatus.toUpperCase() !== "OK") {
    add("Medium", "System Time Validation", `Status is '${timeStatus}' (expected OK).`, "Sync the system clock with a trusted NTP source and investigate unexpected time drift.");
  }

  const s2 = sections[2]?.lines || [];
  const serviceNames = s2.filter((l) => /^name:/i.test(l)).map((l) => deviceGet([l], String.raw`Name\s*:\s*(.+)`)).filter(Boolean);
  if (s2.length) {
    const preview = serviceNames.slice(0, 8).join(", ");
    const more = serviceNames.length > 8 ? ` (+${serviceNames.length - 8} more)` : "";
    add(
      "Medium",
      "Suspicious Auto-Start Services",
      `${serviceNames.length || s2.length} auto-start service(s) flagged${preview ? `: ${preview}${more}.` : "."}`,
      "Review each auto-start service, disable unused ones, and verify publisher/path integrity."
    );
  }

  const s8 = sections[8]?.lines || [];
  if (deviceGet(s8, String.raw`IsTamperProtected\s*:\s*(.+)`).toLowerCase() === "false") {
    add("Medium", "Microsoft Defender Tamper Protection", "Tamper Protection is disabled.", "Enable Tamper Protection in Windows Security → Virus & threat protection settings.");
  }

  const s11 = sections[11]?.lines || [];
  if (deviceGet(s11, String.raw`RealTimeProtectionEnabled\s*:\s*(.+)`).toLowerCase() === "false") {
    add("Medium", "Defender / Antivirus", "Real-Time Protection is disabled.", "Enable real-time protection and confirm antivirus signatures are up to date.");
  }

  const s12 = sections[12]?.lines || [];
  const edrProc = deviceGet(s12, String.raw`EDR_Processes\s*:\s*(.+)`);
  const msKeywords = ["microsoftwindows", "windows", "windefend", "sense", "mdcoresvc", "mddlpsvc"];
  if (edrProc && !["none", "not present", "n/a", ""].includes(edrProc.toLowerCase())) {
    const third = edrProc.split(",").map((p) => p.trim()).filter((p) => p && !msKeywords.some((k) => p.toLowerCase().includes(k)));
    if (third.length) {
      add("Low", "Outside EDR / XDR", `Third-party agent(s) present: ${third.join(", ")}`, "Confirm these agents are approved security tools; remove unknown EDR processes.");
    }
  }

  const s5 = sections[5]?.lines || [];
  const boot = deviceGet(s5, String.raw`BootMode\s*:\s*(.+)`);
  if (/legacy|bios/i.test(boot)) {
    add("Low", "Boot Mode & Secure Boot", `Legacy BIOS detected ('${boot}'). UEFI with Secure Boot is recommended.`, "Migrate the disk to GPT/UEFI and enable Secure Boot in firmware settings.");
  }

  const s10 = sections[10]?.lines || [];
  if (/mbr/i.test(deviceGet(s10, String.raw`PartitionStyle\s*:\s*(.+)`))) {
    add("Low", "Disk Partition Style", "MBR partition detected. GPT is recommended.", "Convert the system disk to GPT when hardware and recovery options allow.");
  }

  const s13 = sections[13]?.lines || [];
  const kbs = s13.map((l) => (String(l).match(/KB\d+/i) || [])[0]).filter(Boolean);
  if (!kbs.includes("KB5072033")) {
    add("Low", "Installed Hotfixes", "Latest recommended hotfix KB5072033 is not installed.", "Install Windows Update package KB5072033 (or the current cumulative update) and reboot.");
  }

  const s17 = sections[17]?.lines || [];
  let lic = "Unknown";
  for (const l of s17) {
    const m = String(l).match(/^Windows.*?\s{2,}(\d+)/);
    if (m) {
      lic = m[1];
      break;
    }
  }
  if (lic !== "1") {
    add("Low", "Windows License Status", `Unlicensed or non-standard activation (status code: ${lic}).`, "Activate Windows with a valid license and verify licensing health with `slmgr /dlv`.");
  }

  const s7 = sections[7]?.lines || [];
  const kernel = s7.find((l) => /^\d+\.\d+/.test(l)) || "";
  if (kernel) {
    const parts = kernel.split(".").map((n) => Number(n));
    const minK = [10, 0, 26100, 6899];
    let older = false;
    for (let i = 0; i < Math.max(parts.length, minK.length); i++) {
      const a = parts[i] || 0;
      const b = minK[i] || 0;
      if (a < b) {
        older = true;
        break;
      }
      if (a > b) break;
    }
    if (older) {
      add("Low", "Kernel Version", `${kernel} is below recommended minimum 10.0.26100.6899.`, "Install the latest Windows cumulative updates to raise the kernel build.");
    }
  }

  return findings;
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
 * Walk every H2 in document order and capture tables / notes / subsections
 * so the dashboard can mirror the PDF/HTML report layout.
 */
export function parseReportSections(doc) {
  const headings = Array.from(doc.querySelectorAll("h2"));
  const seenTitles = new Set();
  const sections = [];

  headings.forEach((h2, index) => {
    const title = clean(h2.textContent);
    if (!title) return;

    // Skip chrome / empty duplicates; keep Severity Breakdown + last Summary + Conclusion.
    if (/^endpoint scan report$/i.test(title)) return;
    if (/^finding details$/i.test(title)) return;
    if (/^summary$/i.test(title)) {
      // Prefer the later executive Summary over the template intro.
      const laterSummary = headings.slice(index + 1).some((h) => /^summary$/i.test(clean(h.textContent)));
      if (laterSummary) return;
    }

    const key = title.toLowerCase();
    if (seenTitles.has(key) && !/^summary$/i.test(title)) return;
    seenTitles.add(key);

    const paragraphs = [];
    const tables = [];
    const subsections = [];
    let status = null; // ok | warn | bad | null
    let currentSub = null;

    let node = h2.nextSibling;
    while (node) {
      if (node.nodeType === 1) {
        if (node.tagName === "H2") break;
        if (node.classList?.contains("footer-container")) break;

        if (node.tagName === "H3") {
          currentSub = { title: clean(node.textContent), paragraphs: [], tables: [] };
          subsections.push(currentSub);
          node = node.nextSibling;
          continue;
        }

        if (node.tagName === "P") {
          const t = clean(node.textContent);
          if (t) {
            if (currentSub) currentSub.paragraphs.push(t);
            else paragraphs.push(t);
            if (/recommended|attention|outdated|disabled|unlicensed|legacy|mbr|not installed|unsafe|high-risk/i.test(t)) {
              status = status === "bad" ? "bad" : "warn";
            }
            if (/\bOK\b|enabled|licensed|up-to-date|none found|no .+ found|fully activated/i.test(t) && status !== "bad" && status !== "warn") {
              status = "ok";
            }
          }
        } else if (node.tagName === "TABLE") {
          const headers = Array.from(node.querySelectorAll("thead th, tr:first-child th")).map((th) =>
            clean(th.textContent)
          );
          const bodyRows = Array.from(node.querySelectorAll("tbody tr, tr")).filter((tr) => tr.querySelector("td"));
          const rows = bodyRows.map((tr) => {
            const cells = Array.from(tr.querySelectorAll("td")).map((td) => {
              const text = clean(td.textContent);
              const style = (td.getAttribute("style") || "").toLowerCase();
              let tone = "neutral";
              if (/color\s*:\s*(green|#27ae60|#2ecc71)/i.test(style)) tone = "ok";
              if (/color\s*:\s*(red|#c0392b|#e74c3c|#e67e22)/i.test(style)) tone = "bad";
              if (tone === "bad") status = "bad";
              else if (tone === "ok" && status !== "bad") status = status || "ok";
              return { text, tone };
            });
            return cells;
          });
          const table = {
            headers: headers.length ? headers : [],
            rows,
          };
          if (currentSub) currentSub.tables.push(table);
          else tables.push(table);
        } else if (node.tagName === "UL" || node.tagName === "OL") {
          const items = Array.from(node.querySelectorAll("li"))
            .map((li) => clean(li.textContent))
            .filter(Boolean);
          if (items.length) {
            const block = items.map((item) => `• ${item}`).join("\n");
            if (currentSub) currentSub.paragraphs.push(block);
            else paragraphs.push(block);
          }
        } else if (node.tagName === "BR" || node.tagName === "STYLE" || node.tagName === "SCRIPT") {
          // ignore
        } else {
          // Nested wrappers sometimes hold tables/paragraphs
          const nestedPs = Array.from(node.querySelectorAll(":scope > p")).map((p) => clean(p.textContent)).filter(Boolean);
          nestedPs.forEach((t) => paragraphs.push(t));
        }
      }
      node = node.nextSibling;
    }

    const preview =
      paragraphs.find((p) => p.length > 8 && !/^\*/.test(p)) ||
      (tables[0]?.rows?.[0] || []).map((c) => c.text).filter(Boolean).join(" · ") ||
      subsections[0]?.title ||
      "";

    sections.push({
      title,
      status,
      preview: preview.slice(0, 220),
      paragraphs,
      tables,
      subsections,
    });
  });

  return sections;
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
      reportSections: [],
      hasReport: false,
    };
  }

  const doc = new DOMParser().parseFromString(html, "text/html");
  const target =
    clean((html.match(/<strong>\s*Target:\s*<\/strong>\s*([^<]+)/i) || [])[1]) || null;
  const scanDate =
    clean((html.match(/<strong>\s*Scan Date:\s*<\/strong>\s*([^<]+)/i) || [])[1]) || null;

  // Prefer the last Summary heading (executive) over the static template intro.
  const summaryHeadings = Array.from(doc.querySelectorAll("h2")).filter((el) =>
    /^summary$/i.test(clean(el.textContent))
  );
  const summaryH = summaryHeadings[summaryHeadings.length - 1] || null;
  let summary = summaryH
    ? collectUntil(summaryH, (n) => n.tagName === "H2" || (n.classList && n.classList.contains("sev-table")))
    : "";
  // Drop leftover template commentary if still present
  summary = summary
    .replace(/Vulnerability Assessment and Penetration Testing \(VAPT\)[\s\S]*?impact\./i, "")
    .replace(/The purpose of this vulnerability assessment[\s\S]*?attention\./i, "")
    .replace(/This executive summary, prepared by[\s\S]*?industry standards\./i, "")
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
    reportSections: parseReportSections(doc),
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
  // Endpoint agent payload: { "Device Scan": [...lines], ... }
  if (raw && typeof raw === "object") {
    const deviceFindings = extractDeviceFindings(raw);
    if (deviceFindings.length) return deviceFindings;
    if (Array.isArray(raw.findings)) return normalizeApiFindings(raw.findings);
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
