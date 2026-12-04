import React, { useEffect, useState } from "react";
import { getAPI } from "../caller/axiosUrls";
import { WavePanel } from "../components/SoftCardWaves";

const tabs = ["Overview", "Scan Utilization"];

const AboutUs = () => {
  const [activeTab, setActiveTab] = useState("Overview");
  const [loading, setLoading] = useState(false);
  const [scanData, setScanData] = useState([]);
  const [search, setSearch] = useState("");
  const [total, setTotal] = useState(0);

  useEffect(() => {
    if (activeTab !== "Scan Utilization") return;
    (async () => {
      setLoading(true);
      try {
        const res = await getAPI("/about/allScanInfo");
        setTotal(res.total_scans || 0);
        setScanData(res.data ?? []);
      } catch (e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    })();
  }, [activeTab]);

  const filtered = scanData.filter((row) =>
    `${row.scan_name} ${row.target}`.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="rise space-y-6">
      <div>
        <p className="page-kicker">About</p>
        <h1 className="page-title">PentestAI Essentials</h1>
        <p className="page-sub">
          Vulnerability scanning for networks, web apps, and endpoints — with clear reports your team can act on.
        </p>
      </div>

      <div className="inline-flex rounded-full border border-line bg-panel p-1 gap-1">
        {tabs.map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setActiveTab(tab)}
            className={`px-4 py-2 rounded-full text-sm font-semibold ${
              activeTab === tab ? "bg-ink text-white" : "text-mute"
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      {activeTab === "Overview" ? (
        <WavePanel
          className="rounded-[24px]"
          contentClassName="grid md:grid-cols-3 divide-y md:divide-y-0 md:divide-x divide-line/70"
          variant="glow"
        >
          {[
            ["Discover", "Map hosts and surfaces before you dig deeper."],
            ["Validate", "Run network, web, and endpoint checks from one place."],
            ["Report", "Share structured findings without exporting chaos."],
          ].map(([title, body]) => (
            <div key={title} className="p-5">
              <p className="font-display font-semibold text-lg">{title}</p>
              <p className="mt-2 text-sm text-mute leading-relaxed">{body}</p>
            </div>
          ))}
        </WavePanel>
      ) : (
        <div className="space-y-4">
          <div className="flex flex-col sm:flex-row gap-3 sm:items-center">
            <input
              className="field sm:max-w-sm"
              placeholder="Filter utilization…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <p className="text-sm shell-muted sm:ml-auto">{total} total scans</p>
          </div>
          <WavePanel className="rounded-[24px] overflow-hidden" variant="end">
            {loading ? (
              <p className="p-6 text-sm text-mute">Loading…</p>
            ) : filtered.length === 0 ? (
              <p className="p-6 text-sm text-mute">No utilization rows.</p>
            ) : (
              <ul className="divide-y divide-line">
                {filtered.map((row) => (
                  <li key={row.scan_id} className="px-5 py-4 grid md:grid-cols-4 gap-2 text-sm">
                    <span className="font-semibold">{row.scan_name}</span>
                    <span className="text-mute">{row.target}</span>
                    <span className="text-mute">{row.start_time || "—"}</span>
                    <span className="text-mute">{row.end_time || "—"}</span>
                  </li>
                ))}
              </ul>
            )}
          </WavePanel>
        </div>
      )}
    </div>
  );
};

export default AboutUs;
