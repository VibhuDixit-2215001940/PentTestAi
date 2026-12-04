import React, { useEffect, useState } from "react";
import { getAPI } from "../caller/axiosUrls";
import { useAuth } from "../contexts/AuthContext";
import { WavePanel } from "../components/SoftCardWaves";

const ScannerHealth = () => {
  const { user } = useAuth();
  const isPremium =
    user?.premium_key === "premium" || user?.premium_key === "Premium";
  const [keypoint, setKeypoint] = useState(null);
  const [donut, setDonut] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!isPremium) return;
    (async () => {
      try {
        const [k, d] = await Promise.all([
          getAPI("/setting/keypoints"),
          getAPI("/setting/donut-usage"),
        ]);
        setKeypoint(k);
        setDonut(d);
      } catch (e) {
        setError(e.message || "Unable to load health metrics");
      }
    })();
  }, [isPremium]);

  return (
    <div className="rise space-y-6">
      <div>
        <p className="page-kicker">Health</p>
        <h1 className="page-title">Scanner runtime</h1>
        <p className="page-sub">
          CPU / memory snapshot for the local backend process when available.
        </p>
      </div>

      {!isPremium ? (
        <WavePanel className="rounded-[24px] max-w-xl" contentClassName="p-8" variant="glow">
          <p className="font-display text-xl font-semibold">Premium health view</p>
          <p className="mt-2 text-sm text-mute">
            Runtime keypoints unlock on premium workspaces. You can still run scans from Overview.
          </p>
        </WavePanel>
      ) : error ? (
        <WavePanel className="rounded-[24px]" contentClassName="p-6 text-sm text-mute" variant="end">
          {error}
        </WavePanel>
      ) : (
        <WavePanel
          className="rounded-[24px]"
          contentClassName="grid md:grid-cols-3 divide-y md:divide-y-0 md:divide-x divide-line/70"
          variant="end"
        >
          <div className="p-5">
            <p className="text-[11px] uppercase tracking-[0.14em] text-mute">CPU</p>
            <p className="mt-3 font-display text-3xl font-semibold">
              {keypoint?.cpu_percent ?? "—"}%
            </p>
            <p className="mt-2 text-sm text-mute">{keypoint?.cpu_alert?.message}</p>
          </div>
          <div className="p-5">
            <p className="text-[11px] uppercase tracking-[0.14em] text-mute">Memory</p>
            <p className="mt-3 font-display text-3xl font-semibold">
              {keypoint?.memory_used_mb ?? "—"} MB
            </p>
            <p className="mt-2 text-sm text-mute">{keypoint?.memory_alert?.message}</p>
          </div>
          <div className="p-5">
            <p className="text-[11px] uppercase tracking-[0.14em] text-mute">Disk free</p>
            <p className="mt-3 font-display text-3xl font-semibold">
              {donut?.disk_usage?.free ?? "—"} GB
            </p>
            <p className="mt-2 text-sm text-mute">
              Total {donut?.disk_usage?.total ?? "—"} GB · process{" "}
              {donut?.memory_usage?.used_by_astra ?? "—"} MB
            </p>
          </div>
        </WavePanel>
      )}
    </div>
  );
};

export default ScannerHealth;
