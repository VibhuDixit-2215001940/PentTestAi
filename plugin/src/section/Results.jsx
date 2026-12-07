import React, { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import toast from "react-hot-toast";
import html2pdf from "html2pdf.js";
import {
  HiCheckCircle,
  HiChevronDown,
  HiExclamationTriangle,
  HiShieldCheck,
  HiXCircle,
} from "react-icons/hi2";
import { getAPI } from "../caller/axiosUrls";
import { formatDateAMPM, formatElapsedTime } from "../utils/validators";
import LogoMark from "../assets/PentestAI.svg";
import { WavePanel } from "../components/SoftCardWaves";
import {
  deriveRiskLevel,
  normalizeApiFindings,
  parseScanReport,
} from "../utils/parseScanReport";
import { buildPortalPreviewHtml } from "../utils/buildPortalPreviewHtml";

const severityTone = (severity = "") => {
  const s = String(severity).toLowerCase();
  if (s.includes("critical")) return "bg-red-50 text-red-700 ring-red-200";
  if (s.includes("high")) return "bg-orange-50 text-orange-800 ring-orange-200";
  if (s.includes("medium") || s.includes("elevated")) return "bg-amber-50 text-amber-800 ring-amber-200";
  if (s.includes("low")) return "bg-emerald-50 text-emerald-800 ring-emerald-200";
  return "bg-canvas text-mute ring-line";
};

const sectionStatusTone = (status) => {
  if (status === "bad") return "bg-red-50 text-red-700 ring-red-200";
  if (status === "warn") return "bg-amber-50 text-amber-800 ring-amber-200";
  if (status === "ok") return "bg-emerald-50 text-emerald-800 ring-emerald-200";
  return "bg-canvas text-mute ring-line";
};

const sectionStatusLabel = (status) => {
  if (status === "bad") return "Attention";
  if (status === "warn") return "Review";
  if (status === "ok") return "OK";
  return "Info";
};

const ReportTable = ({ table }) => {
  if (!table?.rows?.length) return null;
  const colCount = Math.max(
    table.headers?.length || 0,
    ...table.rows.map((r) => r.length)
  );
  const headers =
    table.headers?.length === colCount
      ? table.headers
      : Array.from({ length: colCount }, (_, i) => table.headers?.[i] || `Col ${i + 1}`);

  return (
    <div className="overflow-x-auto rounded-xl border border-line">
      <table className="w-full text-sm">
        {headers.some(Boolean) && (
          <thead>
            <tr className="border-b border-line bg-canvas/60 text-left text-[11px] uppercase tracking-[0.12em] text-mute">
              {headers.map((h, i) => (
                <th key={`${h}-${i}`} className="px-3 py-2 font-semibold whitespace-nowrap">
                  {h || "—"}
                </th>
              ))}
            </tr>
          </thead>
        )}
        <tbody className="divide-y divide-line/80">
          {table.rows.map((row, ri) => (
            <tr key={ri} className="align-top">
              {Array.from({ length: colCount }, (_, ci) => {
                const cell = row[ci] || { text: "", tone: "neutral" };
                return (
                  <td
                    key={ci}
                    className={`px-3 py-2 ${
                      cell.tone === "ok"
                        ? "text-emerald-700 font-semibold"
                        : cell.tone === "bad"
                          ? "text-red-700 font-semibold"
                          : "text-ink"
                    }`}
                  >
                    {cell.text || "—"}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

const Results = () => {
  const navigate = useNavigate();
  const { scanId, resultId } = useParams();
  const [searchQuery, setSearchQuery] = useState("");
  const [severityFilter, setSeverityFilter] = useState("All");
  const [exportOpen, setExportOpen] = useState(false);
  const [fullData, setFullData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [openFinding, setOpenFinding] = useState(null);
  const [openSection, setOpenSection] = useState(null);

  useEffect(() => {
    let alive = true;
    (async () => {
      setLoading(true);
      try {
        const response = await getAPI(`/scan_result/scanInfo/${resultId}`);
        if (alive) setFullData(response || {});
      } catch (error) {
        toast.error(error.message || "Failed to load report");
        if (alive) setFullData({});
      } finally {
        if (alive) setLoading(false);
      }
    })();
    return () => {
      alive = false;
    };
  }, [resultId]);

  const parsed = useMemo(() => parseScanReport(fullData?.report || ""), [fullData?.report]);

  const findings = useMemo(() => {
    const fromApi = normalizeApiFindings(fullData?.vulnerabilities);
    return fromApi.length ? fromApi : parsed.findings;
  }, [fullData, parsed.findings]);

  const counts = useMemo(() => {
    const fromApi = fullData?.vulnerability_counts || {};
    const base = { ...parsed.severity };
    Object.entries(fromApi).forEach(([k, v]) => {
      const key = String(k).toLowerCase().startsWith("info") ? "Info" : k;
      if (v) base[key] = v;
    });
    if (!Object.values(base).some((n) => Number(n) > 0) && findings.length) {
      findings.forEach((f) => {
        const s = String(f.severity || "Info");
        const key = /critical/i.test(s)
          ? "Critical"
          : /high/i.test(s)
            ? "High"
            : /medium/i.test(s)
              ? "Medium"
              : /low/i.test(s)
                ? "Low"
                : "Info";
        base[key] = (base[key] || 0) + 1;
      });
    }
    return {
      Critical: base.Critical || 0,
      High: base.High || 0,
      Medium: base.Medium || 0,
      Low: base.Low || 0,
      Info: base.Info || 0,
    };
  }, [fullData, parsed.severity, findings]);

  const totalFindings = useMemo(
    () => Object.values(counts).reduce((a, b) => a + Number(b || 0), 0),
    [counts]
  );

  const risk = useMemo(
    () => deriveRiskLevel(counts, parsed.securityHeaders),
    [counts, parsed.securityHeaders]
  );

  const filteredFindings = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return findings.filter((v) => {
      if (severityFilter !== "All") {
        const s = String(v.severity || "");
        if (!new RegExp(severityFilter, "i").test(s)) return false;
      }
      if (!q) return true;
      const blob = `${v.name || ""} ${v.severity || ""} ${v.description || ""} ${v.url || ""} ${v.remediation || ""}`.toLowerCase();
      return blob.includes(q);
    });
  }, [findings, searchQuery, severityFilter]);

  /** Swap legacy SecurityAstra assets/copy so PDF + preview are PentestAI-branded. */
  const withReportLogo = (html) => {
    let out = String(html || "");
    // New templates use PentestAI.svg; old ones used Azure blob SecurityAstra logo.
    out = out.replace(
      /src=(["'])(?:PentestAI\.svg|https?:\/\/edutech\.blob\.core\.windows\.net\/site\/SecurityAstra[^"']*)\1/gi,
      `src="${LogoMark}"`
    );
    // Drop legacy official stamp image (SecurityAstra asset).
    out = out.replace(
      /<img\b[^>]*edutech\.blob\.core\.windows\.net\/site\/stamp\.png[^>]*>/gi,
      ""
    );
    out = out.replace(/Security\s*Astra/gi, "PentestAI");
    out = out.replace(/https?:\/\/(?:www\.)?securityastra\.com\/?/gi, "#");
    return out;
  };

  const handleDownload = () => {
    if (!fullData?.report) {
      toast.error("Report not available.");
      return;
    }
    const container = document.createElement("div");
    container.innerHTML = withReportLogo(fullData.report);
    container.style.width = "200mm";
    container.style.padding = "10mm";
    document.body.appendChild(container);
    html2pdf()
      .set({
        margin: [10, 3, 10, 3],
        filename: `${fullData.scan_name || "report"}.pdf`,
        image: { type: "jpeg", quality: 0.98 },
        html2canvas: { scale: 2, useCORS: true },
        jsPDF: { unit: "mm", format: "a4", orientation: "portrait" },
        pagebreak: { mode: ["css", "legacy"] },
      })
      .from(container)
      .save()
      .finally(() => container.remove());
  };

  const openPreview = () => {
    if (!fullData || (!fullData.report && !findings.length && !(parsed.reportSections || []).length)) {
      toast.error("Report not available.");
      return;
    }
    const riskColors = {
      Critical: { bg: "#fef2f2", fg: "#b91c1c" },
      High: { bg: "#fff7ed", fg: "#9a3412" },
      Elevated: { bg: "#fffbeb", fg: "#92400e" },
      Moderate: { bg: "#fffbeb", fg: "#92400e" },
      Low: { bg: "#ecfdf5", fg: "#047857" },
    };
    const html = buildPortalPreviewHtml({
      scanName: fullData.scan_name,
      scanType: fullData.scan_type || "Web Application",
      statusLabel:
        fullData.is_failed || fullData.has_error
          ? "Failed"
          : fullData.is_completed
            ? "Completed"
            : "Pending",
      target: parsed.target || "—",
      startedLabel: fullData.start_time
        ? formatDateAMPM(fullData.start_time)
        : parsed.scanDate || "",
      summary: parsed.summary,
      conclusion: parsed.conclusion,
      risk: {
        label: risk.label,
        ...(riskColors[risk.label] || riskColors.Elevated),
      },
      counts,
      totalFindings,
      reportSections: parsed.reportSections || [],
      findings,
      logoUrl: LogoMark,
    });
    const win = window.open("", "_blank");
    if (win) {
      win.document.write(html);
      win.document.close();
    }
  };

  if (loading) {
    return <p className="text-sm shell-muted rise">Loading report…</p>;
  }

  if (!fullData || (!fullData.id && !fullData.reference_id && !fullData.scan_name)) {
    return (
      <div className="rise space-y-4">
        <button type="button" className="text-sm font-semibold shell-crumb" onClick={() => navigate(`/panel/scan/${scanId}`)}>
          ← Back to scan
        </button>
        <p className="shell-muted">Report not found.</p>
      </div>
    );
  }

  const scanType = fullData.scan_type || "Web Application";
  const statusLabel =
    fullData.is_failed || fullData.has_error
      ? "Failed"
      : fullData.is_completed
        ? "Completed"
        : "Pending";
  const target = parsed.target || "—";
  const headerRows = parsed.securityHeaders.rows || [];
  const presentHeaders = headerRows.filter((r) => r.present).length;
  const missingHeaders = headerRows.filter((r) => !r.present).length;
  const cookieRows = parsed.cookieSecurity?.rows || [];
  const cookieSummary = parsed.cookieSecurity?.summary || null;
  const cookieIssues = parsed.cookieSecurity?.issueCount || 0;
  const reportSections = parsed.reportSections || [];

  const metricCards = [
    { label: "Total", value: totalFindings, tone: "text-ink" },
    { label: "Critical", value: counts.Critical, tone: "text-red-700" },
    { label: "High", value: counts.High, tone: "text-orange-700" },
    { label: "Medium", value: counts.Medium, tone: "text-amber-700" },
    { label: "Low", value: counts.Low, tone: "text-emerald-700" },
    { label: "Info", value: counts.Info, tone: "text-slate-600" },
  ];

  return (
    <div className="rise space-y-8">
      {/* A. Header */}
      <div className="flex flex-col xl:flex-row xl:items-end xl:justify-between gap-5">
        <div>
          <button
            type="button"
            className="text-sm font-semibold shell-crumb mb-2"
            onClick={() => navigate(`/panel/scan/${scanId}`)}
          >
            ← Back to scan
          </button>
          <p className="page-kicker">Security assessment</p>
          <h1 className="page-title">{fullData.scan_name || "Scan report"}</h1>
          <p className="page-sub break-all">
            {target !== "—" && (
              <>
                Target · <span className="text-[#e2e8f0]">{target}</span>
                {" · "}
              </>
            )}
            {scanType} · {statusLabel}
            {fullData.start_time ? ` · ${formatDateAMPM(fullData.start_time)}` : parsed.scanDate ? ` · ${parsed.scanDate}` : ""}
            {fullData.start_time && fullData.end_time
              ? ` · ${formatElapsedTime(fullData.start_time, fullData.end_time)}`
              : ""}
          </p>
        </div>
        <div className="flex flex-wrap gap-2 relative">
          <button type="button" className="btn btn-ghost" onClick={openPreview}>
            Preview report
          </button>
          <button type="button" className="btn btn-ink" onClick={() => setExportOpen((v) => !v)}>
            Export PDF
          </button>
          {exportOpen && (
            <div className="absolute right-0 top-12 z-20 w-48 rounded-2xl border border-line bg-panel p-2 shadow-lg on-panel text-ink">
              <button type="button" className="w-full text-left text-sm px-3 py-2 rounded-xl hover:bg-canvas" onClick={handleDownload}>
                Download PDF
              </button>
              <button type="button" className="w-full text-left text-sm px-3 py-2 rounded-xl hover:bg-canvas" onClick={openPreview}>
                Portal preview
              </button>
            </div>
          )}
        </div>
      </div>

      {/* C. Executive summary */}
      <WavePanel className="rounded-[28px]" contentClassName="p-6 md:p-8" variant="glow">
        <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-5">
          <div className="min-w-0 flex-1">
            <p className="text-[11px] uppercase tracking-[0.14em] text-mute">Executive summary</p>
            <h2 className="mt-2 font-display text-2xl font-semibold text-ink tracking-tight">
              Overall security posture
            </h2>
            <p className="mt-4 text-sm leading-relaxed text-[#3f4650] max-w-3xl">
              {parsed.summary ||
                (statusLabel === "Completed"
                  ? "Assessment completed. Review severity metrics, security headers, and technical sections below for the full posture."
                  : "Summary is not available for this result.")}
            </p>
          </div>
          <div className={`shrink-0 rounded-2xl border px-4 py-3 ${risk.tone}`}>
            <p className="text-[11px] uppercase tracking-[0.14em] opacity-70">Risk level</p>
            <p className="mt-1 font-display text-xl font-semibold">{risk.label}</p>
            {parsed.securityHeaders.grade && (
              <p className="mt-1 text-xs opacity-80">Headers grade · {parsed.securityHeaders.grade}</p>
            )}
          </div>
        </div>
        {parsed.conclusion && (
          <div className="mt-6 pt-5 border-t border-line/80">
            <p className="text-[11px] uppercase tracking-[0.14em] text-mute">Recommendations</p>
            <p className="mt-2 text-sm leading-relaxed text-[#3f4650]">{parsed.conclusion}</p>
          </div>
        )}
      </WavePanel>

      {/* B. Metrics */}
      <section className="space-y-3">
        <div>
          <h2 className="font-display text-lg font-semibold shell-heading">Security metrics</h2>
          <p className="text-sm shell-muted">Counts from the generated assessment report</p>
        </div>
        <WavePanel
          className="rounded-[24px]"
          contentClassName="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 divide-y sm:divide-y-0 sm:divide-x divide-line/70"
          variant="end"
        >
          {metricCards.map((m) => (
            <div key={m.label} className="px-4 py-5">
              <p className="text-[11px] uppercase tracking-[0.14em] text-mute">{m.label}</p>
              <p className={`mt-2 font-display text-3xl font-semibold tracking-tight ${m.tone}`}>{m.value}</p>
            </div>
          ))}
        </WavePanel>
      </section>

      {/* D. Security headers */}
      {headerRows.length > 0 && (
        <section className="space-y-3">
          <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-2">
            <div>
              <h2 className="font-display text-lg font-semibold shell-heading">Security headers analysis</h2>
              <p className="text-sm shell-muted">
                {presentHeaders} present · {missingHeaders} missing
                {parsed.securityHeaders.grade ? ` · grade ${parsed.securityHeaders.grade}` : ""}
              </p>
            </div>
          </div>
          <WavePanel className="rounded-[24px] overflow-hidden" variant="glow">
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-line bg-white/50 text-left text-[11px] uppercase tracking-[0.12em] text-mute">
                    <th className="px-5 py-3 font-semibold">Header</th>
                    <th className="px-5 py-3 font-semibold">Status</th>
                    <th className="px-5 py-3 font-semibold hidden md:table-cell">Value</th>
                    <th className="px-5 py-3 font-semibold hidden lg:table-cell">Guidance</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line/80">
                  {headerRows.map((row) => (
                    <tr key={row.name} className="align-top hover:bg-white/40 transition">
                      <td className="px-5 py-4">
                        <p className="font-semibold text-ink font-mono text-[13px]">{row.name}</p>
                        <p className="mt-1 text-xs text-mute lg:hidden">{row.explanation}</p>
                      </td>
                      <td className="px-5 py-4">
                        <span
                          className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ${
                            row.present
                              ? "bg-emerald-50 text-emerald-800 ring-emerald-200"
                              : "bg-red-50 text-red-700 ring-red-200"
                          }`}
                        >
                          {row.present ? (
                            <HiCheckCircle className="h-3.5 w-3.5" />
                          ) : (
                            <HiXCircle className="h-3.5 w-3.5" />
                          )}
                          {row.present ? "Present" : "Missing"}
                        </span>
                      </td>
                      <td className="px-5 py-4 text-mute hidden md:table-cell">{row.value}</td>
                      <td className="px-5 py-4 hidden lg:table-cell">
                        <p className="text-mute">{row.explanation}</p>
                        {!row.present && (
                          <p className="mt-1.5 text-ink/80">
                            <span className="font-semibold">Remediation:</span> {row.remediation}
                          </p>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </WavePanel>
        </section>
      )}

      {/* D2. Cookie security */}
      {(cookieRows.length > 0 || cookieSummary) && (
        <section className="space-y-3">
          <div>
            <h2 className="font-display text-lg font-semibold shell-heading">Cookie security analysis</h2>
            <p className="text-sm shell-muted">
              {cookieRows.length
                ? `${cookieRows.length} cookie${cookieRows.length === 1 ? "" : "s"} · ${cookieIssues} with attribute issues`
                : cookieSummary || "Cookie attributes assessed from the unauthenticated response"}
              {cookieSummary && cookieRows.length > 0 ? ` · ${cookieSummary}` : ""}
            </p>
          </div>
          {cookieRows.length > 0 ? (
            <WavePanel className="rounded-[24px] overflow-hidden" variant="glow">
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-line bg-white/50 text-left text-[11px] uppercase tracking-[0.12em] text-mute">
                      <th className="px-5 py-3 font-semibold">Cookie</th>
                      <th className="px-5 py-3 font-semibold">Secure</th>
                      <th className="px-5 py-3 font-semibold">HttpOnly</th>
                      <th className="px-5 py-3 font-semibold">SameSite</th>
                      <th className="px-5 py-3 font-semibold hidden md:table-cell">Issues</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line/80">
                    {cookieRows.map((row) => {
                      const hasIssue = row.issues && !/^none$/i.test(row.issues);
                      return (
                        <tr key={row.name} className="align-top hover:bg-white/40 transition">
                          <td className="px-5 py-4">
                            <p className="font-semibold text-ink font-mono text-[13px]">{row.name}</p>
                            {hasIssue && (
                              <p className="mt-1 text-xs text-mute md:hidden">{row.issues}</p>
                            )}
                          </td>
                          <td className="px-5 py-4">
                            <span
                              className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ${
                                row.secure
                                  ? "bg-emerald-50 text-emerald-800 ring-emerald-200"
                                  : "bg-red-50 text-red-700 ring-red-200"
                              }`}
                            >
                              {row.secure ? "Yes" : "No"}
                            </span>
                          </td>
                          <td className="px-5 py-4">
                            <span
                              className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ${
                                row.httponly
                                  ? "bg-emerald-50 text-emerald-800 ring-emerald-200"
                                  : "bg-red-50 text-red-700 ring-red-200"
                              }`}
                            >
                              {row.httponly ? "Yes" : "No"}
                            </span>
                          </td>
                          <td className="px-5 py-4 font-mono text-[13px] text-ink">{row.samesite}</td>
                          <td className="px-5 py-4 text-mute hidden md:table-cell">
                            {hasIssue ? row.issues : "None"}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </WavePanel>
          ) : (
            <WavePanel className="rounded-[24px]" contentClassName="px-5 py-4 text-sm text-mute">
              {cookieSummary}
            </WavePanel>
          )}
        </section>
      )}

      {/* E. Full report sections — same order as PDF/HTML */}
      {reportSections.length > 0 && (
        <section className="space-y-3">
          <div>
            <h2 className="font-display text-lg font-semibold shell-heading">Assessment report</h2>
            <p className="text-sm shell-muted">
              {reportSections.length} sections · same order as the generated PDF/HTML · expand a card for full detail
            </p>
          </div>
          <WavePanel className="rounded-[24px] overflow-hidden" variant="end">
            <ul className="divide-y divide-line">
              {reportSections.map((section, i) => {
                const key = `section-${i}-${section.title}`;
                const open = openSection === key;
                return (
                  <li key={key}>
                    <button
                      type="button"
                      className="w-full text-left px-5 py-4 flex items-start gap-3 md:gap-5 hover:bg-canvas/50 transition"
                      onClick={() => setOpenSection(open ? null : key)}
                      aria-expanded={open}
                    >
                      <span
                        className={`shrink-0 inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ${sectionStatusTone(
                          section.status
                        )}`}
                      >
                        {sectionStatusLabel(section.status)}
                      </span>
                      <div className="min-w-0 flex-1">
                        <p className="font-semibold text-sm text-ink">{section.title}</p>
                        {!open && section.preview && (
                          <p className="mt-1 text-sm text-mute leading-relaxed line-clamp-2">{section.preview}</p>
                        )}
                      </div>
                      <HiChevronDown
                        className={`mt-1 h-5 w-5 shrink-0 text-mute transition ${open ? "rotate-180" : ""}`}
                      />
                    </button>
                    {open && (
                      <div className="px-5 pb-5 md:pl-28 space-y-4 text-sm">
                        {section.paragraphs.map((p, pi) => (
                          <p key={pi} className="text-ink leading-relaxed whitespace-pre-wrap">
                            {p}
                          </p>
                        ))}
                        {section.tables.map((table, ti) => (
                          <ReportTable key={ti} table={table} />
                        ))}
                        {section.subsections.map((sub, si) => (
                          <div key={si} className="rounded-2xl border border-line/80 bg-white/50 p-4 space-y-3">
                            <p className="font-display font-semibold text-ink">{sub.title}</p>
                            {sub.paragraphs.map((p, pi) => (
                              <p key={pi} className="text-mute leading-relaxed whitespace-pre-wrap">
                                {p}
                              </p>
                            ))}
                            {sub.tables.map((table, ti) => (
                              <ReportTable key={ti} table={table} />
                            ))}
                          </div>
                        ))}
                        {!section.paragraphs.length &&
                          !section.tables.length &&
                          !section.subsections.length && (
                            <p className="text-mute">No additional detail in this section.</p>
                          )}
                      </div>
                    )}
                  </li>
                );
              })}
            </ul>
          </WavePanel>
        </section>
      )}

      {/* E2. Severity-flagged findings (endpoint + web CVE cards) */}
      <section className="space-y-3">
        <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-3">
          <div>
            <h2 className="font-display text-lg font-semibold shell-heading">
              {reportSections.length ? "Priority findings" : "Vulnerability findings"}
            </h2>
            <p className="text-sm shell-muted">
              {findings.length
                ? `${filteredFindings.length} shown · expand a card for details and remediation`
                : "No detailed findings were recorded for this assessment"}
            </p>
          </div>
          {findings.length > 0 && (
            <div className="flex flex-wrap gap-2">
              <input
                className="field min-w-[200px]"
                placeholder="Search findings"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
              <select
                className="field w-auto"
                value={severityFilter}
                onChange={(e) => setSeverityFilter(e.target.value)}
              >
                {["All", "Critical", "High", "Medium", "Low", "Info"].map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>

        <WavePanel className="rounded-[24px] overflow-hidden" variant="end">
          {findings.length === 0 ? (
            <div className="p-8 text-center">
              <HiShieldCheck className="mx-auto h-8 w-8 text-emerald-600" />
              <p className="mt-3 font-display font-semibold text-ink">No findings listed</p>
              <p className="mt-1 text-sm text-mute">
                The generated report did not include detailed findings for this target.
              </p>
            </div>
          ) : filteredFindings.length === 0 ? (
            <p className="p-8 text-center text-sm text-mute">No findings matched your filters.</p>
          ) : (
            <ul className="divide-y divide-line">
              {filteredFindings.map((v, i) => {
                const key = `${v.name}-${i}`;
                const open = openFinding === key;
                return (
                  <li key={key}>
                    <button
                      type="button"
                      className="w-full text-left px-5 py-4 flex items-start gap-3 md:gap-5 hover:bg-canvas/50 transition"
                      onClick={() => setOpenFinding(open ? null : key)}
                      aria-expanded={open}
                    >
                      <span className={`shrink-0 inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ${severityTone(v.severity)}`}>
                        {v.severity || "Info"}
                      </span>
                      <div className="min-w-0 flex-1">
                        <p className="font-semibold text-sm text-ink">{v.name}</p>
                        {v.url && <p className="mt-1 text-xs text-mute break-all">{v.url}</p>}
                        {!open && v.description && (
                          <p className="mt-1 text-sm text-mute leading-relaxed line-clamp-2">{v.description}</p>
                        )}
                      </div>
                      <HiChevronDown className={`mt-1 h-5 w-5 shrink-0 text-mute transition ${open ? "rotate-180" : ""}`} />
                    </button>
                    {open && (
                      <div className="px-5 pb-5 md:pl-28 space-y-3 text-sm">
                        {v.description && (
                          <div>
                            <p className="text-[11px] uppercase tracking-[0.14em] text-mute">Description</p>
                            <p className="mt-1 text-ink leading-relaxed">{v.description}</p>
                          </div>
                        )}
                        {v.impact && (
                          <div>
                            <p className="text-[11px] uppercase tracking-[0.14em] text-mute">Impact</p>
                            <p className="mt-1 text-ink leading-relaxed">{v.impact}</p>
                          </div>
                        )}
                        {v.evidence && (
                          <div>
                            <p className="text-[11px] uppercase tracking-[0.14em] text-mute">Evidence</p>
                            <pre className="mt-1 whitespace-pre-wrap rounded-xl bg-canvas border border-line p-3 text-xs text-ink overflow-x-auto">
                              {v.evidence}
                            </pre>
                          </div>
                        )}
                        {v.remediation && (
                          <div>
                            <p className="text-[11px] uppercase tracking-[0.14em] text-mute">Remediation</p>
                            <p className="mt-1 text-ink leading-relaxed">{v.remediation}</p>
                          </div>
                        )}
                      </div>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        </WavePanel>
      </section>

      {/* F. Network / infra */}
      {(parsed.portsChecked ||
        parsed.ports.length > 0 ||
        parsed.subdomains.length > 0 ||
        parsed.waf ||
        parsed.dns.length > 0) && (
        <section className="space-y-4">
          <div>
            <h2 className="font-display text-lg font-semibold shell-heading">Network & infrastructure</h2>
            <p className="text-sm shell-muted">Technical surface details available for this scan</p>
          </div>

          <div className="grid lg:grid-cols-2 gap-4">
            {(parsed.portsChecked || parsed.ports.length > 0 || parsed.waf) && (
              <section className="rounded-[24px] border border-white/15 bg-[#152018]/95 text-white p-6 backdrop-blur-sm space-y-5">
                {parsed.waf && (
                  <div>
                    <p className="text-[11px] uppercase tracking-[0.14em] text-white/50">WAF detection</p>
                    <p className="mt-2 text-sm leading-relaxed text-white/85">{parsed.waf}</p>
                  </div>
                )}
                {parsed.ports.length > 0 ? (
                  <div>
                    <p className="text-[11px] uppercase tracking-[0.14em] text-white/50">Exposed ports</p>
                    <div className="mt-3 flex flex-wrap gap-2">
                      {parsed.ports.map((p) => (
                        <span
                          key={p}
                          className="inline-flex rounded-full border border-white/15 bg-white/5 px-3 py-1 text-xs font-semibold"
                        >
                          {p}
                        </span>
                      ))}
                    </div>
                  </div>
                ) : parsed.portsChecked ? (
                  <div>
                    <p className="text-[11px] uppercase tracking-[0.14em] text-white/50">Exposed ports</p>
                    <p className="mt-2 text-sm text-white/70">No open ports detected</p>
                  </div>
                ) : null}
              </section>
            )}

            {parsed.subdomains.length > 0 && (
              <WavePanel className="rounded-[24px]" contentClassName="p-6" variant="end">
                <p className="text-[11px] uppercase tracking-[0.14em] text-mute">Subdomains</p>
                <ul className="mt-4 space-y-2">
                  {parsed.subdomains.map((s) => (
                    <li key={s} className="text-sm font-medium text-ink break-all border-b border-line/70 pb-2 last:border-0">
                      {s}
                    </li>
                  ))}
                </ul>
              </WavePanel>
            )}
          </div>

          {parsed.dns.length > 0 && (
            <WavePanel className="rounded-[24px]" contentClassName="p-6 space-y-5" variant="glow">
              <p className="text-[11px] uppercase tracking-[0.14em] text-mute">DNS configuration</p>
              <div className="grid md:grid-cols-2 gap-4">
                {parsed.dns.map((section) => (
                  <div key={section.title} className="rounded-2xl border border-line/80 bg-white/55 p-4">
                    <p className="font-display font-semibold text-ink">{section.title}</p>
                    <ul className="mt-3 space-y-2">
                      {section.records.slice(0, 6).map((r, idx) => (
                        <li key={`${section.title}-${idx}`} className="text-sm">
                          <div className="flex items-start gap-2">
                            {r.configured ? (
                              <HiCheckCircle className="mt-0.5 h-4 w-4 text-emerald-600 shrink-0" />
                            ) : (
                              <HiExclamationTriangle className="mt-0.5 h-4 w-4 text-amber-600 shrink-0" />
                            )}
                            <div className="min-w-0">
                              <p className="font-medium text-ink">{r.label}</p>
                              <p className="text-xs text-mute break-words">{r.detail}</p>
                            </div>
                          </div>
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            </WavePanel>
          )}
        </section>
      )}

      {/* G. Scan meta footer card */}
      <WavePanel className="rounded-[24px]" contentClassName="p-6" variant="end">
        <p className="text-[11px] uppercase tracking-[0.14em] text-mute">Result metadata</p>
        <dl className="mt-4 grid sm:grid-cols-2 lg:grid-cols-4 gap-4 text-sm">
          <div>
            <dt className="text-mute">Type</dt>
            <dd className="mt-1 font-semibold text-ink">{scanType}</dd>
          </div>
          <div>
            <dt className="text-mute">Status</dt>
            <dd className="mt-1 font-semibold text-ink">{statusLabel}</dd>
          </div>
          <div>
            <dt className="text-mute">Started</dt>
            <dd className="mt-1 font-semibold text-ink">
              {fullData.start_time ? formatDateAMPM(fullData.start_time) : parsed.scanDate || "—"}
            </dd>
          </div>
          <div>
            <dt className="text-mute">Reference</dt>
            <dd className="mt-1 font-semibold text-ink break-all">{String(resultId).slice(0, 18)}…</dd>
          </div>
        </dl>
      </WavePanel>
    </div>
  );
};

export default Results;
