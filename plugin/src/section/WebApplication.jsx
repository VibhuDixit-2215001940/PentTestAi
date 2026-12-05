import React, { useState } from "react";
import toast from "react-hot-toast";
import { useNavigate } from "react-router-dom";
import { isValidUrl } from "../utils/validators";
import { postAPI } from "../caller/axiosUrls";
import { WavePanel } from "../components/SoftCardWaves";
import { useAuth } from "../contexts/AuthContext";
import { isReadOnlyUser } from "../utils/access";

const WebApplication = () => {
  const [formData, setFormData] = useState({
    scanName: "",
    description: "",
    target: "",
  });
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const { user } = useAuth();

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (isReadOnlyUser(user)) {
      toast("Demo / read-only access cannot launch scans", { icon: "🔒" });
      return;
    }
    if (!formData.scanName || !formData.target) {
      toast("Scan name and target are required", { icon: "⚠️" });
      return;
    }
    if (!isValidUrl(formData.target)) {
      toast("Target URL is not valid", { icon: "⚠️" });
      return;
    }
    setLoading(true);
    try {
      const response = await postAPI("/scans/", {
        scan_name: formData.scanName,
        description: formData.description,
        target: formData.target,
        type: "Web Application",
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
      <div>
        <p className="page-kicker">Launch</p>
        <h1 className="page-title">Web application scan</h1>
        <p className="page-sub">Name the job, describe intent, and point at the URL to assess.</p>
      </div>

      <WavePanel as="form" onSubmit={handleSubmit} className="rounded-[24px]" variant="glow">
        <div className="p-6 space-y-4">
          <label className="block">
            <span className="text-sm font-medium mb-1.5 block">Scan name</span>
            <input
              className="field"
              name="scanName"
              value={formData.scanName}
              disabled={loading}
              onChange={handleChange}
              placeholder="e.g. Staging login flow"
            />
          </label>
          <label className="block">
            <span className="text-sm font-medium mb-1.5 block">Description</span>
            <textarea
              className="field min-h-[100px]"
              name="description"
              value={formData.description}
              disabled={loading}
              onChange={handleChange}
              placeholder="Optional notes for your team"
              rows={3}
            />
          </label>
          <label className="block">
            <span className="text-sm font-medium mb-1.5 block">Target URL</span>
            <input
              className="field"
              name="target"
              value={formData.target}
              disabled={loading}
              onChange={handleChange}
              placeholder="https://example.com"
            />
          </label>
          <div className="flex flex-wrap gap-2 pt-2">
            <button type="button" className="btn btn-ghost" onClick={() => navigate("/panel/newscan")}>
              Go back
            </button>
            <button type="submit" className="btn btn-accent" disabled={loading}>
              {loading ? "Creating…" : "Create scan"}
            </button>
          </div>
        </div>
      </WavePanel>
    </div>
  );
};

export default WebApplication;
