import React, { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { useNavigate } from "react-router-dom";
import { isValidIp } from "../utils/validators";
import { postAPI, getAPI } from "../caller/axiosUrls";
import { WavePanel } from "../components/SoftCardWaves";
import { useAuth } from "../contexts/AuthContext";
import { isReadOnlyUser } from "../utils/access";
import { downloadWindowsAgent } from "../utils/downloadAgent";
import { HiArrowDownTray } from "react-icons/hi2";

const PingOnly = () => {
  const [formData, setFormData] = useState({ scanName: "", description: "", target: "" });
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [agentOnline, setAgentOnline] = useState(false);
  const navigate = useNavigate();
  const { user } = useAuth();

  useEffect(() => {
    const check = async () => {
      try {
        const response = await getAPI("/agent/online-status");
        setAgentOnline(!!response.is_online);
      } catch {
        setAgentOnline(false);
      }
    };
    check();
    const interval = setInterval(check, 10000);
    return () => clearInterval(interval);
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
      toast.success(`Downloaded ${filename}. Double-click and allow Administrator if prompted.`);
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
    if (!agentOnline) {
      toast("Install & start the Windows agent first — status must show online.", { icon: "💻" });
      return;
    }
    if (!formData.scanName || !formData.target) {
      toast("Scan name and target are required", { icon: "⚠️" });
      return;
    }
    if (!isValidIp(formData.target)) {
      toast("Target IP / CIDR is not valid", { icon: "⚠️" });
      return;
    }
    setLoading(true);
    try {
      const response = await postAPI("/scans/", {
        scan_name: formData.scanName,
        description: formData.description,
        target: formData.target,
        type: "Ping Only",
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
          <h1 className="page-title">Ping only</h1>
          <p className="page-sub">Discover which hosts respond on a target IP or CIDR. Requires an online agent.</p>
        </div>
        <span
          className={`shrink-0 mt-2 inline-flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-semibold ${
            agentOnline
              ? "border-emerald-300 bg-emerald-50 text-emerald-800"
              : "border-red-200 bg-red-50 text-red-700"
          }`}
        >
          <span className={`h-2 w-2 rounded-full ${agentOnline ? "bg-emerald-500" : "bg-red-500"}`} />
          Agent {agentOnline ? "online" : "offline"}
        </span>
      </div>

      <WavePanel as="form" onSubmit={handleSubmit} className="rounded-[24px]" variant="glow">
        <div className="p-6 space-y-4">
          <label className="block">
            <span className="text-sm font-medium mb-1.5 block">Scan name</span>
            <input
              className="field"
              name="scanName"
              disabled={loading}
              value={formData.scanName}
              onChange={handleChange}
              placeholder="e.g. Lab ping sweep"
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
          <label className="block">
            <span className="text-sm font-medium mb-1.5 block">Target IP / CIDR</span>
            <input
              className="field"
              name="target"
              disabled={loading}
              value={formData.target}
              onChange={handleChange}
              placeholder="192.168.0.0/24"
            />
          </label>
          {!agentOnline && (
            <div className="rounded-2xl border border-line bg-canvas/70 px-4 py-3 text-sm text-mute">
              <p className="font-semibold text-ink">Windows agent required</p>
              <p className="mt-1">Download once, double-click, allow Administrator, then wait for Agent online.</p>
              <button
                type="button"
                className="btn btn-ink mt-3 inline-flex items-center gap-2"
                onClick={handleDownloadAgent}
                disabled={downloading || isReadOnlyUser(user)}
              >
                <HiArrowDownTray className="h-4 w-4" />
                {downloading ? "Downloading…" : "Download Windows agent"}
              </button>
            </div>
          )}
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

export default PingOnly;
