import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { getAPI, postAPI } from "../caller/axiosUrls";
import { formatDateAMPM } from "../utils/validators";
import toast from "react-hot-toast";
import { WavePanel } from "../components/SoftCardWaves";

const AllScans = () => {
  const [searchQuery, setSearchQuery] = useState("");
  const [scansData, setScansData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const navigate = useNavigate();

  const getScans = async () => {
    setLoading(true);
    try {
      const response = await getAPI("/scans/");
      setScansData(response.scans || []);
    } catch (error) {
      toast.error(error.message);
    } finally {
      setLoading(false);
    }
  };

  const deleteScan = async (id) => {
    try {
      const response = await postAPI(`/scans/${id}`);
      toast.success(response.message);
      getScans();
    } catch (error) {
      toast.error(error.message);
    }
  };

  const handleClearAll = async () => {
    if (!scansData.length) {
      toast("No scans to delete");
      return;
    }
    setLoading(true);
    try {
      await Promise.all(scansData.map((s) => postAPI(`/scans/${s.id}`)));
      toast.success("All scans moved to archive");
      getScans();
    } catch (error) {
      toast.error(error.message || "Deletion failed");
    } finally {
      setLoading(false);
      setShowConfirm(false);
    }
  };

  useEffect(() => {
    getScans();
  }, []);

  const filtered = scansData.filter((scan) =>
    scan.scan_name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="rise space-y-6">
      <div className="flex flex-col md:flex-row md:items-end md:justify-between gap-4">
        <div>
          <p className="page-kicker">Library</p>
          <h1 className="page-title">Scans</h1>
          <p className="page-sub">Search, open, or archive anything you’ve launched.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button className="btn btn-accent" onClick={() => navigate("/panel/newscan")}>
            New scan
          </button>
          <button className="btn btn-ghost" onClick={() => setShowConfirm(true)}>
            Archive all
          </button>
        </div>
      </div>

      <div className="flex flex-col sm:flex-row gap-3 items-stretch sm:items-center">
        <input
          className="field sm:max-w-md"
          placeholder="Filter by name…"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
        />
        <p className="text-sm shell-muted sm:ml-auto">{filtered.length} shown</p>
      </div>

      <WavePanel className="rounded-[24px] overflow-hidden" variant="glow">
        <div className="hidden md:grid grid-cols-[1.4fr_1fr_1fr_auto] gap-4 px-5 py-3 text-[11px] uppercase tracking-[0.14em] text-mute border-b border-line bg-white/50">
          <span>Name</span>
          <span>Type</span>
          <span>Created</span>
          <span className="text-right">Actions</span>
        </div>

        {loading ? (
          <p className="p-8 text-sm text-mute">Loading scans…</p>
        ) : filtered.length === 0 ? (
          <div className="p-10 text-center">
            <p className="font-display font-semibold">No scans yet</p>
            <p className="text-sm text-mute mt-1">Launch your first one from the New scan flow.</p>
            <button className="btn btn-ink mt-5" onClick={() => navigate("/panel/newscan")}>
              Launch scan
            </button>
          </div>
        ) : (
          <ul className="divide-y divide-line">
            {filtered.map((scan) => (
              <li
                key={scan.id}
                className="grid md:grid-cols-[1.4fr_1fr_1fr_auto] gap-2 md:gap-4 px-5 py-4 items-center hover:bg-white/40 transition"
              >
                <div>
                  <p className="font-semibold text-ink">{scan.scan_name}</p>
                  <p className="md:hidden text-xs text-mute mt-1">{scan.type}</p>
                </div>
                <p className="hidden md:block text-sm text-mute">{scan.type}</p>
                <p className="text-sm text-mute">{formatDateAMPM(scan.created_at)}</p>
                <div className="flex items-center justify-end gap-3">
                  <button
                    className="text-sm font-semibold text-accent hover:underline"
                    onClick={() => navigate(`/panel/scan/${scan.id}`)}
                  >
                    Open
                  </button>
                  <button
                    className="text-sm font-semibold text-[#a33a1c] hover:underline"
                    onClick={() => deleteScan(scan.id)}
                  >
                    Archive
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </WavePanel>

      {showConfirm && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center p-4">
          <button className="absolute inset-0 bg-ink/40" onClick={() => setShowConfirm(false)} />
          <div className="on-panel relative w-full max-w-md rounded-3xl bg-panel border border-line p-6 rise text-ink">
            <p className="font-display text-xl font-semibold">Archive every scan?</p>
            <p className="mt-2 text-sm text-mute">
              They move to Archive. You can restore them later.
            </p>
            <div className="mt-6 flex gap-2 justify-end">
              <button className="btn btn-ghost" onClick={() => setShowConfirm(false)}>
                Cancel
              </button>
              <button className="btn btn-ink" onClick={handleClearAll}>
                Yes, archive all
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default AllScans;
