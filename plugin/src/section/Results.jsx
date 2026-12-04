import React, { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import toast from "react-hot-toast";
import html2pdf from "html2pdf.js";
import { getAPI } from "../caller/axiosUrls";
import { formatDateAMPM, formatElapsedTime } from "../utils/validators";
import LogoMark from "../assets/PentestAI.svg";
import { WavePanel } from "../components/SoftCardWaves";

const severityTone = (severity = "") => {
  const s = String(severity).toLowerCase();
  if (s.includes("critical")) return "bg-red-50 text-red-700";
  if (s.includes("high")) return "bg-orange-50 text-orange-800";
  if (s.includes("medium")) return "bg-amber-50 text-amber-800";
  if (s.includes("low")) return "bg-emerald-50 text-emerald-800";
  return "bg-canvas text-mute";
};

const Results = () => {
  const navigate = useNavigate();
  const { scanId, resultId } = useParams();
  const [searchQuery, setSearchQuery] = useState("");
  const [exportOpen, setExportOpen] = useState(false);
  const [fullData, setFullData] = useState(null);
  const [loading, setLoading] = useState(true);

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

  const vulns = useMemo(() => {
    const list = Array.isArray(fullData?.vulnerabilities) ? fullData.vulnerabilities : [];
    const q = searchQuery.trim().toLowerCase();
    if (!q) return list;
    return list.filter((v) => {
      const blob = `${v?.name || ""} ${v?.severity || ""} ${v?.description || ""}`.toLowerCase();
      return blob.includes(q);
    });
  }, [fullData, searchQuery]);

  const counts = fullData?.vulnerability_counts || {};

  const handleDownload = () => {
    if (!fullData?.report) {
      toast.error("Report not available.");
      return;
    }
    const container = document.createElement("div");
    const updatedHtml = String(fullData.report).replace(
      /src=["']PentestAI\.svg["']/g,
      `src="${LogoMark}"`
    );
    container.innerHTML = updatedHtml;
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
      win.document.write(fullData.report);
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
          <p className="page-sub break-all">Result · {String(resultId).slice(0, 18)}…</p>
        </div>
        <div className="flex flex-wrap gap-2 relative">
          <input
            className="field min-w-[220px]"
            placeholder="Search findings"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
          <button type="button" className="btn btn-ink" onClick={() => setExportOpen((v) => !v)}>
            Export
          </button>
          {exportOpen && (
            <div className="absolute right-0 top-12 z-20 w-44 rounded-2xl border border-line bg-panel p-2 shadow-lg">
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

      <div className="grid lg:grid-cols-[1.2fr_0.8fr] gap-5">
        <WavePanel as="section" className="rounded-[24px] p-6" variant="glow">
          <p className="text-[11px] uppercase tracking-[0.14em] text-mute">Scan details</p>
          <dl className="mt-4 space-y-3">
            <div className="flex justify-between gap-4 border-b border-line pb-3">
              <dt className="text-sm text-mute">Type</dt>
              <dd className="text-sm font-semibold">{scanType}</dd>
            </div>
            <div className="flex justify-between gap-4 border-b border-line pb-3">
              <dt className="text-sm text-mute">Status</dt>
              <dd className="text-sm font-semibold">
                {fullData.is_failed || fullData.has_error
                  ? "Failed"
                  : fullData.is_completed
                    ? "Completed"
                    : "Pending"}
              </dd>
            </div>
            <div className="flex justify-between gap-4 border-b border-line pb-3">
              <dt className="text-sm text-mute">Started</dt>
              <dd className="text-sm font-semibold">
                {fullData.start_time ? formatDateAMPM(fullData.start_time) : "—"}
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
                  : "—"}
              </dd>
            </div>
          </dl>
        </WavePanel>

        <section className="rounded-[24px] border border-line bg-[#152018] text-white p-6">
          <p className="text-[11px] uppercase tracking-[0.14em] text-white/50">Severity mix</p>
          <div className="mt-4 grid grid-cols-2 gap-3">
            {["Critical", "High", "Medium", "Low", "Info"].map((label) => (
              <div key={label} className="rounded-2xl border border-white/10 bg-white/5 px-3 py-3">
                <p className="text-[11px] uppercase tracking-wide text-white/55">{label}</p>
                <p className="mt-1 font-display text-2xl font-semibold">{counts[label] || 0}</p>
              </div>
            ))}
          </div>
        </section>
      </div>

      <section className="space-y-4">
        <div>
          <h2 className="font-display text-lg font-semibold shell-heading">Findings</h2>
          <p className="text-sm shell-muted">{vulns.length} shown</p>
        </div>
        <WavePanel className="rounded-[24px] overflow-hidden" variant="end">
          {vulns.length === 0 ? (
            <p className="p-8 text-center text-sm text-mute">No vulnerabilities matched.</p>
          ) : (
            <ul className="divide-y divide-line">
              {vulns.map((v, i) => (
                <li key={`${v?.name || "finding"}-${i}`} className="px-5 py-4 flex flex-col md:flex-row md:items-start gap-3 md:gap-6">
                  <span className={`shrink-0 inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ${severityTone(v?.severity)}`}>
                    {v?.severity || "Info"}
                  </span>
                  <div className="min-w-0">
                    <p className="font-semibold text-sm">{v?.name || "Unnamed finding"}</p>
                    {v?.description && (
                      <p className="mt-1 text-sm text-mute leading-relaxed">{v.description}</p>
                    )}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </WavePanel>
      </section>
    </div>
  );
};

export default Results;
