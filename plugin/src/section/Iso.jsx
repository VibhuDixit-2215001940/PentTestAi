import React, { useState } from "react";
import toast from "react-hot-toast";
import { useNavigate } from "react-router-dom";
import { isValidUrl } from "../utils/validators";
import { postAPI } from "../caller/axiosUrls";
import { WavePanel } from "../components/SoftCardWaves";
import { useAuth } from "../contexts/AuthContext";
import { isReadOnlyUser } from "../utils/access";

const Iso = () => {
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
      toast("Scan name and target URL are required", { icon: "⚠️" });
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
        type: "ISO",
      });
      toast.success(response.message || "ISO assessment created");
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
        <h1 className="page-title">ISO 27001 assessment</h1>
        <p className="page-sub">
          Map a public website against ISO/IEC 27001:2022 Annex A controls (TLS, headers, app
          security signals). This is a control assessment — not a certification.
        </p>
      </div>

      <WavePanel as="form" onSubmit={handleSubmit} className="rounded-[24px]" variant="glow">
        <div className="p-6 space-y-4">
          <div className="rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-950">
            <p className="font-semibold">Authorized targets only</p>
            <p className="mt-1 text-amber-900/80">
              External probes stay Phase-1 (TLS, headers, cookies, CORS, sensitive paths).
              Organizational controls (policies, logging, backups, IR) show as Not Observable
              until you add evidence later.
            </p>
          </div>
          <label className="block">
            <span className="text-sm font-medium mb-1.5 block">Assessment name</span>
            <input
              className="field"
              name="scanName"
              value={formData.scanName}
              disabled={loading}
              onChange={handleChange}
              placeholder="e.g. Marketing site ISO control check"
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
              placeholder="Optional notes for your compliance pack"
              rows={3}
            />
          </label>
          <label className="block">
            <span className="text-sm font-medium mb-1.5 block">Website URL</span>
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
              {loading ? "Creating…" : "Create assessment"}
            </button>
          </div>
        </div>
      </WavePanel>
    </div>
  );
};

export default Iso;
