import React, { useEffect, useMemo, useRef, useState } from "react";
import LogoMark from "../assets/PentestAI.svg";

/**
 * Renders the existing generated HTML report (same source as PDF/HTML export)
 * inside a responsive, isolated frame so assessment sections stay consistent.
 */
export default function ScanReportDocument({ reportHtml, className = "" }) {
  const frameRef = useRef(null);
  const [height, setHeight] = useState(720);

  const srcDoc = useMemo(() => {
    if (!reportHtml) return "";
    const updated = String(reportHtml)
      .replace(/src=["']PentestAI\.svg["']/gi, `src="${LogoMark}"`)
      .replace(/src=["']SecurityAstra[^"']*["']/gi, `src="${LogoMark}"`);

    // Soften the embedded report so it sits cleanly inside the console card.
    const chrome = `
      <style id="pentestai-report-chrome">
        html, body {
          margin: 0 !important;
          padding: 0 !important;
          background: transparent !important;
        }
        body {
          font-family: "Instrument Sans", ui-sans-serif, system-ui, sans-serif !important;
          color: #152018 !important;
        }
        .container {
          width: 100% !important;
          max-width: 100% !important;
          margin: 0 !important;
          padding: 8px 4px 24px !important;
          box-shadow: none !important;
          border: none !important;
          background: transparent !important;
        }
        .header h1 {
          font-size: clamp(1.6rem, 3vw, 2.2rem) !important;
          letter-spacing: -0.03em !important;
        }
        h2, h3 {
          font-family: "Sora", ui-sans-serif, system-ui, sans-serif !important;
          letter-spacing: -0.02em !important;
        }
        table {
          width: 100% !important;
          overflow-x: auto !important;
          display: block !important;
        }
        img { max-width: 100% !important; height: auto !important; }
        .footer-container, .stamp-container { opacity: 0.9; }
      </style>
    `;

    if (/<\/head>/i.test(updated)) {
      return updated.replace(/<\/head>/i, `${chrome}</head>`);
    }
    return `<!DOCTYPE html><html><head><meta charset="utf-8"/>${chrome}</head><body>${updated}</body></html>`;
  }, [reportHtml]);

  useEffect(() => {
    const frame = frameRef.current;
    if (!frame) return undefined;

    const syncHeight = () => {
      try {
        const doc = frame.contentDocument;
        const body = doc?.body;
        const html = doc?.documentElement;
        if (!body || !html) return;
        const next = Math.max(body.scrollHeight, html.scrollHeight, 480);
        setHeight(next + 8);
      } catch {
        /* ignore cross-origin edge cases */
      }
    };

    const onLoad = () => {
      syncHeight();
      try {
        const doc = frame.contentDocument;
        if (!doc) return;
        const ro = new ResizeObserver(syncHeight);
        if (doc.body) ro.observe(doc.body);
        frame._pentestRo = ro;
      } catch {
        /* ignore */
      }
    };

    frame.addEventListener("load", onLoad);
    // If already loaded
    if (frame.contentDocument?.readyState === "complete") onLoad();

    return () => {
      frame.removeEventListener("load", onLoad);
      try {
        frame._pentestRo?.disconnect();
      } catch {
        /* ignore */
      }
    };
  }, [srcDoc]);

  if (!reportHtml) {
    return (
      <div className={`rounded-[24px] border border-dashed border-line bg-white/70 p-10 text-center ${className}`}>
        <p className="font-display font-semibold text-ink">Assessment report unavailable</p>
        <p className="mt-2 text-sm text-mute">
          This result does not include a generated HTML report yet.
        </p>
      </div>
    );
  }

  return (
    <div className={`overflow-hidden rounded-[24px] bg-white/40 ${className}`}>
      <iframe
        ref={frameRef}
        title="Security assessment report"
        srcDoc={srcDoc}
        className="w-full border-0 bg-transparent"
        style={{ height, minHeight: 480 }}
        sandbox="allow-same-origin allow-scripts"
      />
    </div>
  );
}

/** Pull a few metadata fields from the generated report HTML for the page header. */
export function extractReportMeta(reportHtml = "") {
  const html = String(reportHtml || "");
  const target =
    (html.match(/<strong>\s*Target:\s*<\/strong>\s*([^<]+)/i) || [])[1]?.trim() ||
    (html.match(/Target:\s*<\/strong>\s*([^<]+)/i) || [])[1]?.trim() ||
    null;
  const scanDate =
    (html.match(/<strong>\s*Scan Date:\s*<\/strong>\s*([^<]+)/i) || [])[1]?.trim() ||
    null;

  const severity = {};
  for (const label of ["Critical", "High", "Medium", "Low", "Info", "Informational"]) {
    const re = new RegExp(`${label}\\s*<\\/t[hd]>\\s*<t[hd][^>]*>\\s*(\\d+)`, "i");
    const m = html.match(re);
    if (m) severity[label === "Informational" ? "Info" : label] = Number(m[1]);
  }

  return { target, scanDate, severity };
}
