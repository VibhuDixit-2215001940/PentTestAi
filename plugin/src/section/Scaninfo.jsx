import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import toast from "react-hot-toast";
import { HiOutlineStop } from "react-icons/hi2";
import { getAPI, postAPI } from "../caller/axiosUrls";
import { formatDateAMPM } from "../utils/validators";
import CrystalizedBall from "../components/CrystalizedBall";
import { WavePanel } from "../components/SoftCardWaves";
import { downloadWindowsAgent } from "../utils/downloadAgent";

const resultId = (row) => row?.id || row?._id || row?.reference_id || "";

const Scaninfo = () => {
  const { scanId } = useParams();
  const navigate = useNavigate();

  const [isScanning, setIsScanning] = useState(() => {
    const activeId = sessionStorage.getItem("active_scan_id");
    return activeId === scanId ? activeId : false;
  });

  useEffect(() => {
    const activeId = sessionStorage.getItem("active_scan_id");
    setIsScanning(activeId && sessionStorage.getItem("active_scan_scan_id") === scanId ? activeId : false);
  }, [scanId]);

  const [scanStartTime, setScanStartTime] = useState(
    sessionStorage.getItem("active_scan_start_time") || new Date().toISOString()
  );
  const [scanData, setScanData] = useState({});
  const [scanHistory, setScanHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const [fetchingScanHistory, setFetchingScanHistory] = useState(false);
  const [agentStatus, setAgentStatus] = useState({ is_online: false, agent_name: null });
  const [scanProgress, setScanProgress] = useState(0); // 0..1
  const [downloadingAgent, setDownloadingAgent] = useState(false);

  const needsAgent =
    scanData.type === "Network Scan" ||
    scanData.type === "Endpoint Scan" ||
    scanData.type === "Ping Only";

  const handleDownloadAgent = async () => {
    setDownloadingAgent(true);
    try {
      const { filename } = await downloadWindowsAgent();
      toast.success(`Downloaded ${filename}. Double-click and allow Administrator if prompted.`);
    } catch (error) {
      toast.error(error.message || "Download failed");
    } finally {
      setDownloadingAgent(false);
    }
  };

  // Soft progress while scanning (API has no % yet) — fills the ball with more dots
  useEffect(() => {
    if (!isScanning) {
      setScanProgress(0);
      return;
    }
    const tick = () => {
      const started = new Date(scanStartTime || Date.now()).getTime();
      const elapsed = Math.max(0, Date.now() - started);
      // ~3 min approaches ~90%; never hits 100 until complete
      const estimated = 1 - Math.exp(-elapsed / 90000);
      setScanProgress(Math.min(0.92, estimated));
    };
    tick();
    const id = setInterval(tick, 500);
    return () => clearInterval(id);
  }, [isScanning, scanStartTime]);

  useEffect(() => {
    let statusInterval;
    const checkStatus = async () => {
      if (
        scanData.type !== "Network Scan" &&
        scanData.type !== "Endpoint Scan" &&
        scanData.type !== "Ping Only"
      )
        return;
      try {
        const res = await getAPI("/agent/online-status");
        setAgentStatus(res);
      } catch (e) {
        console.error(e);
        setAgentStatus({ is_online: false, agent_name: null });
      }
    };
    if (
      scanData.type === "Network Scan" ||
      scanData.type === "Endpoint Scan" ||
      scanData.type === "Ping Only"
    ) {
      checkStatus();
      statusInterval = setInterval(checkStatus, 5000);
    }
    return () => {
      if (statusInterval) clearInterval(statusInterval);
    };
  }, [scanData.type]);

  useEffect(() => {
    let interval;
    let heartbeatInterval;
    if (isScanning) {
      interval = setInterval(() => {
        pollScan();
      }, 2000);
      heartbeatInterval = setInterval(async () => {
        try {
          await postAPI(`/scan_result/heartbeat/${isScanning}`);
        } catch (error) {
          console.error("Heartbeat failed:", error);
        }
      }, 10000);
    }
    return () => {
      clearInterval(interval);
      clearInterval(heartbeatInterval);
    };
  }, [isScanning]);

  const getScanData = async () => {
    setLoading(true);
    try {
      const response = await getAPI(`/scans/${scanId}`);
      setScanData(response);
      if (response.runningScan) {
        setIsScanning(response.runningScan);
        sessionStorage.setItem("active_scan_id", response.runningScan);
        sessionStorage.setItem("active_scan_scan_id", scanId);
        if (!sessionStorage.getItem("active_scan_start_time")) {
          const now = new Date().toISOString();
          setScanStartTime(now);
          sessionStorage.setItem("active_scan_start_time", now);
        }
      }
    } catch (error) {
      toast.error(error.message);
    } finally {
      setLoading(false);
    }
  };

  const getScanHistory = async () => {
    setFetchingScanHistory(true);
    try {
      const response = await getAPI(`/scan_result/scan/${scanId}`);
      setScanHistory(response.results || []);
    } catch (error) {
      toast.error(error.message);
    } finally {
      setFetchingScanHistory(false);
    }
  };

  const startScan = async () => {
    if (isScanning) return;

    if (
      scanData.type === "Network Scan" ||
      scanData.type === "Endpoint Scan" ||
      scanData.type === "Ping Only"
    ) {
      if (!agentStatus.is_online) {
        toast.error("Agent is offline. Start the agent first.");
        return;
      }
      const toastId = toast.loading("Assigning task to agent…");
      try {
        const scanTypeKey =
          scanData.type === "Endpoint Scan"
            ? "endpoint_scan"
            : scanData.type === "Ping Only"
              ? "ping_only"
              : "network_scan";
        const response = await postAPI("/agent/assign-task", {
          scan_id: scanId,
          target: scanData.target || "",
          scan_type: scanTypeKey,
        });
        const newRefId = response.ref_id;
        toast.success(`Task assigned to ${response.agent_name || "agent"}`, { id: toastId });
        const startTime = new Date().toISOString();
        const activeId = response.result_id || newRefId;
        setIsScanning(activeId);
        setScanStartTime(startTime);
        sessionStorage.setItem("active_scan_id", activeId);
        sessionStorage.setItem("active_scan_scan_id", scanId);
        sessionStorage.setItem("active_scan_start_time", startTime);
        sessionStorage.setItem("active_scan_ref_id", newRefId);
      } catch (error) {
        toast.error(error?.message || "No online agents found", { id: toastId });
      }
      return;
    }

    try {
      const response = await postAPI("/scan_result/", { scan_id: scanId });
      setIsScanning(response.reference_id);
      const startTime = new Date().toISOString();
      setScanStartTime(startTime);
      sessionStorage.setItem("active_scan_id", response.reference_id);
      sessionStorage.setItem("active_scan_scan_id", scanId);
      sessionStorage.setItem("active_scan_start_time", startTime);
      toast.success(response.message || "Scan started");
      getScanHistory();
    } catch (error) {
      toast.error(error.message);
    }
  };

  const cancelScan = async () => {
    if (!isScanning) return;
    try {
      await postAPI(`/scan_result/cancel/${isScanning}?scan_id=${scanId}`);
      toast.success("Scan cancelled");
    } catch {
      toast.error("Could not cancel — resetting UI");
    } finally {
      setIsScanning(false);
      sessionStorage.removeItem("active_scan_id");
      sessionStorage.removeItem("active_scan_scan_id");
      sessionStorage.removeItem("active_scan_start_time");
      getScanHistory();
    }
  };

  const pollScan = async () => {
    try {
      const response = await getAPI(`/scan_result/track/${isScanning}`);
      const apiPct =
        typeof response.progress === "number"
          ? response.progress
          : typeof response.percentage === "number"
            ? response.percentage
            : null;
      if (apiPct != null) {
        const normalized = apiPct > 1 ? apiPct / 100 : apiPct;
        setScanProgress(Math.min(0.98, Math.max(0.05, normalized)));
      }
      if (response.is_completed || response.has_error) {
        setScanProgress(1);
        setIsScanning(false);
        sessionStorage.removeItem("active_scan_id");
        sessionStorage.removeItem("active_scan_scan_id");
        sessionStorage.removeItem("active_scan_start_time");
        getScanHistory();
        if (response.has_error) toast.error(response.error_message || "Scan failed");
        else toast.success("Scan completed");
      }
    } catch (error) {
      if (error.message?.toLowerCase().includes("not found") || error.response?.status === 404) return;
      toast.error(error.message);
    }
  };

  useEffect(() => {
    getScanData();
    getScanHistory();
  }, [scanId]);

  const displayScans = [...scanHistory];
  if (isScanning) {
    const hasPending = displayScans.find(
      (s) => (resultId(s) === isScanning || s.reference_id === isScanning) && !s.is_completed && !s.is_failed
    );
    if (!hasPending) {
      displayScans.unshift({
        id: isScanning,
        reference_id: isScanning,
        created_at: scanStartTime,
        is_completed: false,
        has_error: false,
        is_failed: false,
      });
    }
  }

  if (!scanId) {
    return <p className="text-center shell-muted">Scan not found.</p>;
  }

  if (loading) {
    return <p className="text-sm shell-muted rise">Loading scan…</p>;
  }

  return (
    <div className="rise space-y-8">
      <div className="flex flex-col lg:flex-row lg:items-end lg:justify-between gap-4">
        <div>
          <button
            type="button"
            className="text-sm font-semibold shell-crumb mb-2"
            onClick={() => navigate("/panel/allscan")}
          >
            ← Back to scans
          </button>
          <p className="page-kicker">Scan detail</p>
          <h1 className="page-title">{scanData.scan_name || "Untitled scan"}</h1>
          <p className="page-sub">Review configuration, start a run, and open past reports.</p>
        </div>
        {(scanData.type === "Network Scan" ||
          scanData.type === "Endpoint Scan" ||
          scanData.type === "Ping Only") && (
          <span
            className={`inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-semibold ${
              agentStatus.is_online
                ? "border-emerald-300 bg-emerald-50 text-emerald-800"
                : "border-red-200 bg-red-50 text-red-700"
            }`}
          >
            <span className={`h-2 w-2 rounded-full ${agentStatus.is_online ? "bg-emerald-500" : "bg-red-500"}`} />
            Agent {agentStatus.is_online ? agentStatus.agent_name || "online" : "offline"}
          </span>
        )}
      </div>

      <div className="grid lg:grid-cols-[1.2fr_0.8fr] gap-5 items-stretch">
        <WavePanel as="section" className="rounded-[24px] p-6" variant="glow">
          <p className="text-[11px] uppercase tracking-[0.14em] text-mute">Configuration</p>
          <dl className="mt-4 space-y-4">
            <div className="flex justify-between gap-4 border-b border-line pb-3">
              <dt className="text-sm text-mute">Type</dt>
              <dd className="text-sm font-semibold text-ink text-right">{scanData.type}</dd>
            </div>
            {scanData.target && (
              <div className="flex justify-between gap-4 border-b border-line pb-3">
                <dt className="text-sm text-mute">Target</dt>
                <dd className="text-sm font-semibold text-ink text-right break-all max-w-[65%]">
                  {scanData.target}
                </dd>
              </div>
            )}
            <div className="flex justify-between gap-4">
              <dt className="text-sm text-mute">Created</dt>
              <dd className="text-sm font-semibold text-ink text-right">
                {scanData.created_at ? formatDateAMPM(scanData.created_at) : "—"}
              </dd>
            </div>
          </dl>
        </WavePanel>

        <section className="rounded-[24px] border border-line bg-[#152018] text-white overflow-hidden min-h-[280px] relative">
          {isScanning ? (
            <div className="relative w-full h-[280px]">
              <CrystalizedBall
                preset="plasma"
                color="#F25BD0"
                size={0.7}
                crackle={0.85}
                fill={0.12 + scanProgress * 0.83}
                interactive
                hoverStrength={0.7}
                strands={6}
                flares={0.35 + scanProgress * 0.55}
                glow={0.7 + scanProgress * 0.4}
                sparks={0.25 + scanProgress * 0.7}
                particleCount={Math.round(6000 + scanProgress * 16000)}
                motion="rise"
                particleShape="square"
                depth={0.6}
                sway={0.5}
                twinkle={0.5}
                haze={0.7}
                dustSpeed={1}
                speed={1}
                intro={false}
                paused={false}
              />
              <button
                type="button"
                onClick={cancelScan}
                title="Stop scan"
                aria-label="Stop scan"
                className="absolute left-1/2 top-1/2 z-10 -translate-x-1/2 -translate-y-1/2 h-10 w-10 rounded-full bg-transparent text-white/90 flex items-center justify-center hover:text-white hover:scale-110 transition"
              >
                <HiOutlineStop className="h-6 w-6 drop-shadow-[0_0_8px_rgba(0,0,0,0.85)]" />
              </button>
            </div>
          ) : (
            <div className="p-6 flex flex-col justify-between min-h-[280px]">
              <div>
                <p className="text-[11px] uppercase tracking-[0.14em] text-white/50">Run</p>
                <p className="mt-2 font-display text-xl font-semibold">Ready to start</p>
                <p className="mt-2 text-sm text-white/65">
                  Kick off a new pass against this configuration.
                </p>
              </div>
              <div className="mt-6 flex flex-col gap-3">
                {needsAgent && !agentStatus.is_online && (
                  <div className="rounded-2xl border border-white/15 bg-white/5 px-4 py-3 text-sm text-white/80">
                    <p className="font-semibold text-white">Windows agent required</p>
                    <p className="mt-1 text-white/65">
                      Download the agent, double-click it, allow Administrator, then wait until status shows online.
                    </p>
                    <button
                      type="button"
                      className="btn btn-ghost mt-3 border-white/25 text-white hover:bg-white/10"
                      onClick={handleDownloadAgent}
                      disabled={downloadingAgent}
                    >
                      {downloadingAgent ? "Downloading…" : "Download Windows agent"}
                    </button>
                  </div>
                )}
                <button
                  type="button"
                  className="btn btn-accent"
                  onClick={startScan}
                  disabled={needsAgent && !agentStatus.is_online}
                >
                  Start scan
                </button>
              </div>
            </div>
          )}
        </section>
      </div>

      <section className="space-y-4">
        <div>
          <h2 className="font-display text-lg font-semibold shell-heading">Scan history</h2>
          <p className="text-sm shell-muted">Previous runs for this configuration</p>
        </div>
        <WavePanel className="rounded-[24px] overflow-hidden" variant="end">
          <div className="hidden md:grid grid-cols-[1.2fr_1fr_0.8fr_auto] gap-4 px-5 py-3 text-[11px] uppercase tracking-[0.14em] text-mute border-b border-line bg-canvas/60">
            <span>Scan id</span>
            <span>Started</span>
            <span>Status</span>
            <span className="text-right">Report</span>
          </div>
          {fetchingScanHistory ? (
            <p className="p-6 text-sm text-mute">Fetching…</p>
          ) : displayScans.length === 0 ? (
            <p className="p-8 text-center text-sm text-mute">No runs yet. Start a scan above.</p>
          ) : (
            <ul className="divide-y divide-line">
              {displayScans.map((scan) => {
                const id = resultId(scan);
                const done = scan.is_completed && !scan.has_error && !scan.is_failed;
                const failed = scan.is_failed || scan.has_error;
                const stalled =
                  !done &&
                  !failed &&
                  needsAgent &&
                  !agentStatus.is_online;
                const statusLabel = failed
                  ? "Failed"
                  : done
                    ? "Completed"
                    : stalled
                      ? "Agent offline"
                      : "Running";
                return (
                  <li
                    key={id}
                    className="grid md:grid-cols-[1.2fr_1fr_0.8fr_auto] gap-2 md:gap-4 px-5 py-4 items-center"
                  >
                    <p className="text-sm font-semibold truncate" title={id}>
                      {String(id).slice(0, 12)}…
                    </p>
                    <p className="text-sm text-mute">
                      {formatDateAMPM(scan.start_time || scan.created_at)}
                    </p>
                    <p>
                      <span
                        className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold ${
                          failed || stalled
                            ? "bg-red-50 text-red-700"
                            : done
                              ? "bg-emerald-50 text-emerald-800"
                              : "bg-amber-50 text-amber-800"
                        }`}
                      >
                        {statusLabel}
                      </span>
                    </p>
                    <div className="text-right">
                      {done ? (
                        <button
                          type="button"
                          className="text-sm font-semibold text-accent hover:underline"
                          onClick={() => navigate(`/panel/scan/${scanId}/report/${id}`)}
                        >
                          View result
                        </button>
                      ) : (
                        <span className="text-sm text-mute">
                          {failed ? "N/A" : stalled ? "Restart agent" : "Waiting"}
                        </span>
                      )}
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </WavePanel>
      </section>
    </div>
  );
};

export default Scaninfo;
