import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { getAPI } from "../caller/axiosUrls";
import TechText from "../components/TechText";
import { WavePanel } from "../components/SoftCardWaves";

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
      <WavePanel className="rounded-[28px]" variant="glow">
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
      </WavePanel>

      <WavePanel className="rounded-[28px]" variant="end">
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
      </WavePanel>
    </div>
  );
};

export default Dashboard;
