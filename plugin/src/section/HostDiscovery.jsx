import React, { useState } from "react";
import toast from "react-hot-toast";
import { useNavigate } from "react-router-dom";
import { postAPI } from "../caller/axiosUrls";
import { WavePanel } from "../components/SoftCardWaves";
import { useAuth } from "../contexts/AuthContext";
import { isReadOnlyUser } from "../utils/access";

const HostDiscovery = () => {
  const [formData, setFormData] = useState({ scanName: "", description: "", target: "" });
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const { user } = useAuth();

  const handleChange = (e) => setFormData({ ...formData, [e.target.name]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (isReadOnlyUser(user)) {
      toast.error("Demo / read-only access cannot launch scans");
      return;
    }
    if (!formData.scanName || !formData.target) {
      toast.error("Scan name and target are required");
      return;
    }
    setLoading(true);
    try {
      const response = await postAPI("/scans/", {
        scan_name: formData.scanName,
        description: formData.description,
        target: formData.target,
        type: "Host Discovery",
      });
      toast.success(response.message || "Scan created");
      navigate(`/panel/scan/${response.new_scan_id}`);
    } catch (error) {
      toast.error(error.message || "Failed to create scan");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="rise max-w-2xl mx-auto space-y-6">
      <div>
        <p className="page-kicker">Launch</p>
        <h1 className="page-title">Host discovery</h1>
        <p className="page-sub">Map live hosts on a subnet before deeper scanning.</p>
      </div>

      <WavePanel as="form" onSubmit={handleSubmit} className="rounded-[24px]" variant="glow">
        <div className="p-6 space-y-4">
          <label className="block">
            <span className="text-sm font-medium mb-1.5 block">Scan name</span>
            <input className="field" name="scanName" value={formData.scanName} onChange={handleChange} placeholder="e.g. Lab subnet map" disabled={loading} />
          </label>
          <label className="block">
            <span className="text-sm font-medium mb-1.5 block">Description</span>
            <textarea className="field min-h-[100px]" name="description" value={formData.description} onChange={handleChange} placeholder="Optional notes" rows={3} disabled={loading} />
          </label>
          <label className="block">
            <span className="text-sm font-medium mb-1.5 block">Target CIDR</span>
            <input className="field" name="target" value={formData.target} onChange={handleChange} placeholder="192.168.0.0/24" disabled={loading} />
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

export default HostDiscovery;
