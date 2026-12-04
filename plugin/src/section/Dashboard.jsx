import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { getAPI } from "../caller/axiosUrls";
import TechText from "../components/TechText";
import GradientWaves from "../components/GradientWaves";

const waveProps = {
  horizonColor: "#5227FF",
  waveColor: "#FF9FFC",
  crestColor: "#FFFFFF",
  backgroundColor: "transparent",
  speed: 0.4,
  amplitude: 2.5,
  relief: 1,
  lightAngle: 120,
  mouseInteraction: false,
  swellOnClick: false,
  lightMode: false,
  waveScale: 0.6,
  waveRatio: 0.9,
  swell: 35,
  turbulence: 20,
  tilt: 64,
  zoom: 1,
  height: 5.5,
  fogDepth: 15,
  sheen: 0,
  brightness: 1.08,
  opacity: 1,
  grain: 0.18,
  quality: "medium",
  intro: false,
  parallaxStrength: 0.5,
  mouseStrength: 0.6,
  paused: false,
};

/**
 * Visible Gradient Waves with soft L/R + semicircle bottom (first soft-mask pass).
 * No blur / heavy white wash — waves stay clearly visible.
 */
const SoftCardWaves = ({ variant = "glow" }) => {
  const radialMask =
    variant === "end"
      ? "radial-gradient(ellipse 78% 95% at 50% 8%, #000 0%, #000 28%, rgba(0,0,0,0.72) 48%, rgba(0,0,0,0.32) 68%, transparent 86%)"
      : "radial-gradient(ellipse 74% 88% at 50% 38%, #000 0%, #000 30%, rgba(0,0,0,0.7) 50%, rgba(0,0,0,0.28) 68%, transparent 84%)";

  const sideFeather =
    "linear-gradient(90deg, transparent 0%, rgba(0,0,0,0.35) 10%, #000 22%, #000 78%, rgba(0,0,0,0.35) 90%, transparent 100%)";

  return (
    <div
      className="pointer-events-none absolute inset-0 z-0 overflow-hidden rounded-[28px]"
      aria-hidden="true"
    >
      <div
        className="absolute inset-0"
        style={{
          WebkitMaskImage: `${radialMask}, ${sideFeather}`,
          WebkitMaskComposite: "source-in",
          maskImage: `${radialMask}, ${sideFeather}`,
          maskComposite: "intersect",
          WebkitMaskRepeat: "no-repeat",
          maskRepeat: "no-repeat",
          WebkitMaskSize: "100% 100%",
          maskSize: "100% 100%",
        }}
      >
        <div style={{ width: "100%", height: "100%", position: "relative" }}>
          <GradientWaves {...waveProps} />
          {/* Light veil only — keeps waves readable, does not hide them */}
          <div
            className="absolute inset-0"
            style={{
              background:
                "radial-gradient(ellipse 70% 65% at 50% 40%, rgba(255,255,255,0.22) 0%, rgba(255,255,255,0.08) 45%, rgba(255,255,255,0) 72%)",
            }}
          />
        </div>
      </div>
    </div>
  );
};

const Dashboard = () => {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    total_scans: 0,
    network_scans: 0,
    web_scans: 0,
    endpoint_scans: 0,
    severity_counts: 0,
  });

  useEffect(() => {
    (async () => {
      setLoading(true);
      try {
        const f = await getAPI("/dashboard/filter");
        if (f) setFilters(f);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const metrics = [
    { label: "All scans", value: filters.total_scans },
    { label: "Network", value: filters.network_scans },
    { label: "Web", value: filters.web_scans },
    { label: "Endpoint", value: filters.endpoint_scans },
    { label: "Last severity hits", value: filters.severity_counts },
  ];

  return (
    <div className="relative rise min-h-[calc(100vh-7rem)] space-y-8">
      {/* Overview */}
      <section
        className="relative overflow-hidden rounded-[28px] border border-line shadow-sm"
        style={{ backgroundColor: "#ffffff" }}
      >
        <SoftCardWaves variant="glow" />
        <div className="relative z-10">
          <div className="px-4 sm:px-6 pt-5">
            <p className="page-kicker text-[#5b6570]">Overview</p>
          </div>
          <div
            className="techtext-hero relative mx-auto text-ink"
            style={{ width: "100%", height: "220px", minHeight: "220px", position: "relative" }}
          >
            <TechText
              text="Smarter Security Starts Here"
              fontWeight={600}
              fontSize={72}
              reveal="letter"
              dashLength={4}
              dashGap={2}
              specks={15}
              intro="none"
              introDuration={0.01}
              clickKick
              guides={false}
              fontFamily="Sora, Instrument Sans, sans-serif"
              letterSpacing={-0.04}
              accentColor="#0b6e4f"
              reach={200}
              softness={0.7}
              lineStyle="dashed"
              strokeWidth={1.5}
              speed={1}
              bounce={0.4}
              selection
              labels={false}
              color="#0f1419"
              align="center"
              draggable
              sweep
            />
          </div>
          <div className="px-6 pb-6 flex flex-col sm:flex-row sm:items-end sm:justify-end gap-4">
            <div className="flex flex-wrap gap-2">
              <button className="btn btn-accent" onClick={() => navigate("/panel/newscan")}>
                Launch scan
              </button>
              <button className="btn btn-ghost bg-white" onClick={() => navigate("/panel/allscan")}>
                Browse scans
              </button>
            </div>
          </div>
        </div>
      </section>

      {/* Volume — soft semicircular bottom ending */}
      <section
        className="relative overflow-hidden rounded-[28px] border border-line shadow-sm"
        style={{ backgroundColor: "#ffffff" }}
      >
        <SoftCardWaves variant="end" />
        <div className="relative z-10">
          <div className="px-6 py-5 border-b border-line/70 flex items-center justify-between">
            <div>
              <p className="text-sm font-semibold text-[#0f1419]">Volume</p>
              <p className="text-xs text-[#5b6570]">Live counts from your account</p>
            </div>
            {loading && <span className="text-xs text-[#5b6570]">Refreshing…</span>}
          </div>
          <div className="grid sm:grid-cols-5 divide-y sm:divide-y-0 sm:divide-x divide-line/70">
            {metrics.map((m) => (
              <div key={m.label} className="px-5 py-6">
                <p className="text-[11px] uppercase tracking-[0.14em] text-[#5b6570]">{m.label}</p>
                <p className="mt-3 font-display text-3xl font-semibold tracking-tight text-[#0f1419]">{m.value}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
};

export default Dashboard;
