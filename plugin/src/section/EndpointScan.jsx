import React, { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { useNavigate } from "react-router-dom";
import { postAPI, getAPI } from "../caller/axiosUrls";
import { WavePanel } from "../components/SoftCardWaves";
import { useAuth } from "../contexts/AuthContext";
import { isReadOnlyUser } from "../utils/access";

const EndpointScan = () => {
  const [formData, setFormData] = useState({ scanName: "", description: "" });
  const [loading, setLoading] = useState(false);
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
          <p className="page-sub">Runs on the machine where your agent is installed.</p>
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
            <input className="field" name="scanName" disabled={loading} value={formData.scanName} onChange={handleChange} placeholder="e.g. Laptop baseline" />
          </label>
          <label className="block">
            <span className="text-sm font-medium mb-1.5 block">Description</span>
            <textarea className="field min-h-[100px]" name="description" disabled={loading} value={formData.description} onChange={handleChange} placeholder="Optional notes" rows={3} />
          </label>
          <div className="flex flex-wrap gap-2 pt-2">
            <button type="button" className="btn btn-ghost" onClick={() => navigate("/panel/newscan")}>Go back</button>
            <button type="submit" className="btn btn-accent" disabled={loading}>{loading ? "Creating…" : "Create scan"}</button>
          </div>
        </div>
      </WavePanel>
    </div>
  );
};

export default EndpointScan;
