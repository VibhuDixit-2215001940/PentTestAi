import React, { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import toast from "react-hot-toast";
import html2pdf from "html2pdf.js";
import { HiChevronDown } from "react-icons/hi2";
import { getAPI } from "../caller/axiosUrls";
import { formatDateAMPM, formatElapsedTime } from "../utils/validators";
import LogoMark from "../assets/PentestAI.svg";
import { WavePanel } from "../components/SoftCardWaves";
import ScanReportDocument, { extractReportMeta } from "../components/ScanReportDocument";

const severityTone = (severity = "") => {
  const s = String(severity).toLowerCase();
  if (s.includes("critical")) return "bg-red-50 text-red-700 ring-red-200";
  if (s.includes("high")) return "bg-orange-50 text-orange-800 ring-orange-200";
  if (s.includes("medium")) return "bg-amber-50 text-amber-800 ring-amber-200";
  if (s.includes("low")) return "bg-emerald-50 text-emerald-800 ring-emerald-200";
  return "bg-canvas text-mute ring-line";
};

const normalizeFindings = (raw) => {
  if (Array.isArray(raw)) {
    return raw.filter((v) => v && typeof v === "object" && (v.name || v.title || v.vulnerability));
  }
  return [];
};

const findingTitle = (v) => v?.name || v?.title || v?.vulnerability || "Unnamed finding";

const Results = () => {
  const navigate = useNavigate();
  const { scanId, resultId } = useParams();
  const [searchQuery, setSearchQuery] = useState("");
  const [exportOpen, setExportOpen] = useState(false);
  const [fullData, setFullData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [openFinding, setOpenFinding] = useState(null);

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

  const reportMeta = useMemo(
    () => extractReportMeta(fullData?.report || ""),
    [fullData?.report]
  );

  const findings = useMemo(
    () => normalizeFindings(fullData?.vulnerabilities),
    [fullData]
  );

  const vulns = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return findings;
    return findings.filter((v) => {
      const blob = `${findingTitle(v)} ${v?.severity || ""} ${v?.description || ""} ${v?.url || ""} ${v?.remediation || ""}`.toLowerCase();
      return blob.includes(q);
    });
  }, [findings, searchQuery]);

  const counts = useMemo(() => {
    const fromApi = fullData?.vulnerability_counts || {};
    const merged = { ...reportMeta.severity, ...fromApi };
    return {
      Critical: merged.Critical || 0,
      High: merged.High || 0,
      Medium: merged.Medium || 0,
      Low: merged.Low || 0,
      Info: merged.Info || merged.Informational || 0,
    };
  }, [fullData, reportMeta]);

  const totalFindings = useMemo(
    () => Object.values(counts).reduce((a, b) => a + Number(b || 0), 0) || findings.length,
    [counts, findings.length]
  );

  const withReportLogo = (html) =>
    String(html).replace(/src=["']PentestAI\.svg["']/g, `src="${LogoMark}"`);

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
      .finally(() => {
        container.remove();
      });
  };

  const openPreview = () => {
    if (!fullData?.report) {
      toast.error("Report not available.");
      return;
    }
    const win = window.open();
    if (win) {
      win.document.write(withReportLogo(fullData.report));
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
  const statusLabel = fullData.is_failed || fullData.has_error
    ? "Failed"
    : fullData.is_completed
      ? "Completed"
      : "Pending";
  const target = reportMeta.target || "—";

  return (
    <div className="rise space-y-8">
      <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-4">
        <div>
          <button
            type="button"
            className="text-sm font-semibold shell-crumb mb-2"
            onClick={() => navigate(`/panel/scan/${scanId}`)}
          >
            ← Back to scan
          </button>
          <p className="page-kicker">Report</p>
          <h1 className="page-title">{fullData.scan_name || "Scan report"}</h1>
          <p className="page-sub break-all">
            {target !== "—" ? (
              <>
                Target · <span className="text-[#e2e8f0]">{target}</span>
                {" · "}
              </>
            ) : null}
            Result · {String(resultId).slice(0, 18)}…
          </p>
        </div>
        <div className="flex flex-wrap gap-2 relative">
          {findings.length > 0 && (
            <input
              className="field min-w-[220px]"
              placeholder="Search findings"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          )}
          <button type="button" className="btn btn-ink" onClick={() => setExportOpen((v) => !v)}>
            Export report
          </button>
          {exportOpen && (
            <div className="absolute right-0 top-12 z-20 w-48 rounded-2xl border border-line bg-panel p-2 shadow-lg on-panel text-ink">
              <button type="button" className="w-full text-left text-sm px-3 py-2 rounded-xl hover:bg-canvas" onClick={handleDownload}>
                Download PDF
              </button>
              <button type="button" className="w-full text-left text-sm px-3 py-2 rounded-xl hover:bg-canvas" onClick={openPreview}>
                Preview HTML
              </button>
            </div>
          )}
        </div>
      </div>

      <div className="grid lg:grid-cols-[1.15fr_0.85fr] gap-5">
        <WavePanel as="section" className="rounded-[24px] p-6" variant="glow">
          <p className="text-[11px] uppercase tracking-[0.14em] text-mute">Scan details</p>
          <dl className="mt-4 space-y-3">
            <div className="flex justify-between gap-4 border-b border-line pb-3">
              <dt className="text-sm text-mute">Type</dt>
              <dd className="text-sm font-semibold">{scanType}</dd>
            </div>
            <div className="flex justify-between gap-4 border-b border-line pb-3">
              <dt className="text-sm text-mute">Target</dt>
              <dd className="text-sm font-semibold text-right break-all max-w-[65%]">{target}</dd>
            </div>
            <div className="flex justify-between gap-4 border-b border-line pb-3">
              <dt className="text-sm text-mute">Status</dt>
              <dd className="text-sm font-semibold">{statusLabel}</dd>
            </div>
            <div className="flex justify-between gap-4 border-b border-line pb-3">
              <dt className="text-sm text-mute">Started</dt>
              <dd className="text-sm font-semibold">
                {fullData.start_time ? formatDateAMPM(fullData.start_time) : reportMeta.scanDate || "—"}
              </dd>
            </div>
            <div className="flex justify-between gap-4 border-b border-line pb-3">
              <dt className="text-sm text-mute">Ended</dt>
              <dd className="text-sm font-semibold">
                {fullData.end_time ? formatDateAMPM(fullData.end_time) : "—"}
              </dd>
            </div>
            <div className="flex justify-between gap-4">
              <dt className="text-sm text-mute">Elapsed</dt>
              <dd className="text-sm font-semibold">
                {fullData.start_time && fullData.end_time
                  ? formatElapsedTime(fullData.start_time, fullData.end_time)
                  : fullData.elapsed || "—"}
              </dd>
            </div>
          </dl>
        </WavePanel>

        <section className="rounded-[24px] border border-white/15 bg-[#152018]/95 text-white p-6 backdrop-blur-sm">
          <div className="flex items-end justify-between gap-3">
            <div>
              <p className="text-[11px] uppercase tracking-[0.14em] text-white/50">Severity overview</p>
              <p className="mt-2 font-display text-3xl font-semibold tracking-tight">{totalFindings}</p>
              <p className="text-sm text-white/55">Total findings in assessment</p>
            </div>
          </div>
          <div className="mt-5 grid grid-cols-2 gap-3">
            {[
              ["Critical", "bg-red-500/20 border-red-400/30"],
              ["High", "bg-orange-500/15 border-orange-400/25"],
              ["Medium", "bg-amber-500/15 border-amber-400/25"],
              ["Low", "bg-emerald-500/15 border-emerald-400/25"],
              ["Info", "bg-white/5 border-white/10"],
            ].map(([label, tone]) => (
              <div key={label} className={`rounded-2xl border px-3 py-3 ${tone}`}>
                <p className="text-[11px] uppercase tracking-wide text-white/55">{label}</p>
                <p className="mt-1 font-display text-2xl font-semibold">{counts[label] || 0}</p>
              </div>
            ))}
          </div>
        </section>
      </div>

      {findings.length > 0 && (
        <section className="space-y-4">
          <div>
            <h2 className="font-display text-lg font-semibold shell-heading">Detailed findings</h2>
            <p className="text-sm shell-muted">{vulns.length} shown · expand a row for remediation details</p>
          </div>
          <WavePanel className="rounded-[24px] overflow-hidden" variant="end">
            {vulns.length === 0 ? (
              <p className="p-8 text-center text-sm text-mute">No vulnerabilities matched.</p>
            ) : (
              <ul className="divide-y divide-line">
                {vulns.map((v, i) => {
                  const key = `${findingTitle(v)}-${i}`;
                  const open = openFinding === key;
                  return (
                    <li key={key}>
                      <button
                        type="button"
                        className="w-full text-left px-5 py-4 flex items-start gap-3 md:gap-5 hover:bg-canvas/50 transition"
                        onClick={() => setOpenFinding(open ? null : key)}
                        aria-expanded={open}
                      >
                        <span className={`shrink-0 inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ring-1 ${severityTone(v?.severity)}`}>
                          {v?.severity || "Info"}
                        </span>
                        <div className="min-w-0 flex-1">
                          <p className="font-semibold text-sm text-ink">{findingTitle(v)}</p>
                          {(v?.url || v?.endpoint) && (
                            <p className="mt-1 text-xs text-mute break-all">{v.url || v.endpoint}</p>
                          )}
                          {!open && v?.description && (
                            <p className="mt-1 text-sm text-mute leading-relaxed line-clamp-2">{v.description}</p>
                          )}
                        </div>
                        <HiChevronDown
                          className={`mt-1 h-5 w-5 shrink-0 text-mute transition ${open ? "rotate-180" : ""}`}
                        />
                      </button>
                      {open && (
                        <div className="px-5 pb-5 md:pl-[5.5rem] space-y-3 text-sm">
                          {v?.description && (
                            <div>
                              <p className="text-[11px] uppercase tracking-[0.14em] text-mute">Description</p>
                              <p className="mt-1 text-ink leading-relaxed">{v.description}</p>
                            </div>
                          )}
                          {v?.impact && (
                            <div>
                              <p className="text-[11px] uppercase tracking-[0.14em] text-mute">Impact</p>
                              <p className="mt-1 text-ink leading-relaxed">{v.impact}</p>
                            </div>
                          )}
                          {(v?.evidence || v?.proof) && (
                            <div>
                              <p className="text-[11px] uppercase tracking-[0.14em] text-mute">Evidence</p>
                              <pre className="mt-1 whitespace-pre-wrap rounded-xl bg-canvas border border-line p-3 text-xs text-ink overflow-x-auto">
                                {v.evidence || v.proof}
                              </pre>
                            </div>
                          )}
                          {(v?.remediation || v?.recommendation || v?.solution) && (
                            <div>
                              <p className="text-[11px] uppercase tracking-[0.14em] text-mute">Remediation</p>
                              <p className="mt-1 text-ink leading-relaxed">
                                {v.remediation || v.recommendation || v.solution}
                              </p>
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
      )}

      <section className="space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-3">
          <div>
            <h2 className="font-display text-lg font-semibold shell-heading">Full security assessment</h2>
            <p className="text-sm shell-muted">
              Same generated report used for HTML preview and PDF export — including Security Headers, DNS, ports, and conclusions.
            </p>
          </div>
          <button type="button" className="btn btn-ghost" onClick={openPreview}>
            Open HTML preview
          </button>
        </div>
        <WavePanel className="rounded-[28px] overflow-hidden" contentClassName="p-3 sm:p-5" variant="glow">
          <ScanReportDocument reportHtml={fullData.report} />
        </WavePanel>
      </section>
    </div>
  );
};

export default Results;
