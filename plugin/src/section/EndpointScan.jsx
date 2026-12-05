import React, { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { useNavigate } from "react-router-dom";
import { HiArrowDownTray, HiOutlineComputerDesktop } from "react-icons/hi2";
import { postAPI, getAPI } from "../caller/axiosUrls";
import { WavePanel } from "../components/SoftCardWaves";
import { useAuth } from "../contexts/AuthContext";
import { isReadOnlyUser } from "../utils/access";
import { downloadWindowsAgent } from "../utils/downloadAgent";

const EndpointScan = () => {
  const [formData, setFormData] = useState({ scanName: "", description: "" });
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [agentOnline, setAgentOnline] = useState(false);
  const [agentName, setAgentName] = useState(null);
  const navigate = useNavigate();
  const { user } = useAuth();

  useEffect(() => {
    let alive = true;
    const check = async () => {
      try {
        const response = await getAPI("/agent/online-status");
        if (!alive) return;
        setAgentOnline(!!response.is_online);
        setAgentName(response.agent_name || null);
      } catch {
        if (!alive) return;
        setAgentOnline(false);
        setAgentName(null);
      }
    };
    check();
    const interval = setInterval(check, 5000);
    return () => {
      alive = false;
      clearInterval(interval);
    };
  }, []);

  const handleChange = (e) => setFormData({ ...formData, [e.target.name]: e.target.value });

  const handleDownloadAgent = async () => {
    if (isReadOnlyUser(user)) {
      toast("Demo / read-only access cannot download the agent", { icon: "🔒" });
      return;
    }
    setDownloading(true);
    try {
      const { filename } = await downloadWindowsAgent();
      toast.success(`Downloaded ${filename}. Double-click it and allow Administrator if asked.`);
    } catch (error) {
      toast.error(error.message || "Download failed");
    } finally {
      setDownloading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (isReadOnlyUser(user)) {
      toast("Demo / read-only access cannot launch scans", { icon: "🔒" });
      return;
    }
    if (!formData.scanName) {
      toast("Scan name is required", { icon: "⚠️" });
      return;
    }
    if (!agentOnline) {
      toast("Install & start the Windows agent first — status must show online.", { icon: "💻" });
      return;
    }
    setLoading(true);
    try {
      const response = await postAPI("/scans/", {
        scan_name: formData.scanName,
        description: formData.description,
        target: "",
        type: "Endpoint Scan",
      });
      toast.success(response.message || "Scan created");
      navigate(`/panel/scan/${response.new_scan_id}`);
    } catch (error) {
      toast.error(error.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="rise max-w-2xl mx-auto space-y-6">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="page-kicker">Launch</p>
          <h1 className="page-title">Endpoint scan</h1>
          <p className="page-sub">
            Download the Windows agent once, run it as Administrator, then start the scan from this portal.
          </p>
        </div>
        <span
          className={`shrink-0 mt-2 inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-semibold ${
            agentOnline
              ? "border-emerald-300 bg-emerald-50 text-emerald-800"
              : "border-red-200 bg-red-50 text-red-700"
          }`}
        >
          <span className={`h-2 w-2 rounded-full ${agentOnline ? "bg-emerald-500" : "bg-red-500"}`} />
          {agentOnline ? `Agent online${agentName ? ` · ${agentName}` : ""}` : "Agent offline"}
        </span>
      </div>

      <WavePanel className="rounded-[24px]" variant="end">
        <div className="p-6 space-y-4">
          <div className="flex items-start gap-3">
            <span className="mt-0.5 flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl border border-line bg-canvas text-accent">
              <HiOutlineComputerDesktop className="h-5 w-5" />
            </span>
            <div className="min-w-0 flex-1">
              <p className="font-display text-base font-semibold text-ink">1. Install Windows agent</p>
              <ol className="mt-2 space-y-1.5 text-sm text-mute list-decimal list-inside">
                <li>Download the agent for this workspace.</li>
                <li>Double-click the `.exe` (Allow Administrator / UAC).</li>
                <li>Wait until this page shows <span className="font-semibold text-ink">Agent online</span>.</li>
                <li>Create the scan below, then press <span className="font-semibold text-ink">Start scan</span> on the detail page — live progress + results stay in the portal.</li>
              </ol>
            </div>
          </div>
          <button
            type="button"
            className="btn btn-ink inline-flex items-center gap-2"
            onClick={handleDownloadAgent}
            disabled={downloading || isReadOnlyUser(user)}
          >
            <HiArrowDownTray className="h-4 w-4" />
            {downloading ? "Downloading…" : "Download Windows agent"}
          </button>
          {!agentOnline && (
            <p className="text-xs text-mute">
              Status refreshes every few seconds. Keep the agent running while the endpoint scan executes.
            </p>
          )}
        </div>
      </WavePanel>

      <WavePanel as="form" onSubmit={handleSubmit} className="rounded-[24px]" variant="glow">
        <div className="p-6 space-y-4">
          <p className="text-[11px] uppercase tracking-[0.14em] text-mute">2. Create scan</p>
          <label className="block">
            <span className="text-sm font-medium mb-1.5 block">Scan name</span>
            <input
              className="field"
              name="scanName"
              disabled={loading}
              value={formData.scanName}
              onChange={handleChange}
              placeholder="e.g. Laptop baseline"
            />
          </label>
          <label className="block">
            <span className="text-sm font-medium mb-1.5 block">Description</span>
            <textarea
              className="field min-h-[100px]"
              name="description"
              disabled={loading}
              value={formData.description}
              onChange={handleChange}
              placeholder="Optional notes"
              rows={3}
            />
          </label>
          <div className="flex flex-wrap gap-2 pt-2">
            <button type="button" className="btn btn-ghost" onClick={() => navigate("/panel/newscan")}>
              Go back
            </button>
            <button type="submit" className="btn btn-accent" disabled={loading || !agentOnline}>
              {loading ? "Creating…" : agentOnline ? "Create scan" : "Waiting for agent…"}
            </button>
          </div>
        </div>
      </WavePanel>
    </div>
  );
};

export default EndpointScan;
