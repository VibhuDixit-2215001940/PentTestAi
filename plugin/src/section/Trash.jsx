import React, { useEffect, useState } from "react";
import toast from "react-hot-toast";
import { getAPI, postAPI } from "../caller/axiosUrls";
import { formatDateAMPM } from "../utils/validators";

const Trash = () => {
  const [searchQuery, setSearchQuery] = useState("");
  const [DeletedscansData, setDeletedScansData] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedScan, setSelectedScan] = useState(null);

  const getScans = async () => {
    setLoading(true);
    try {
      const response = await getAPI("/scans/deleted");
      setDeletedScansData(response.scans || []);
    } catch (error) {
      toast.error(error.message);
    } finally {
      setLoading(false);
    }
  };

  const handleRestore = async () => {
    if (!selectedScan) return;
    try {
      const res = await postAPI(`/scans/${selectedScan.id}`);
      toast.success(res.message || "Restored");
      setSelectedScan(null);
      getScans();
    } catch {
      toast.error("Failed to restore scan");
    }
  };

  useEffect(() => {
    getScans();
  }, []);

  const filtered = DeletedscansData.filter((scan) =>
    scan.scan_name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="rise space-y-6">
      <div>
        <p className="page-kicker">Archive</p>
        <h1 className="page-title">Soft-deleted scans</h1>
        <p className="page-sub">Restore anything you archived by mistake.</p>
      </div>

      <input
        className="field max-w-md"
        placeholder="Search archive…"
        value={searchQuery}
        onChange={(e) => setSearchQuery(e.target.value)}
      />

      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {loading ? (
          <p className="text-sm shell-muted">Loading archive…</p>
        ) : filtered.length === 0 ? (
          <div className="sm:col-span-2 lg:col-span-3 rounded-[24px] border border-dashed border-white/25 p-10 text-center">
            <p className="font-display font-semibold shell-heading">Archive is empty</p>
            <p className="text-sm shell-muted mt-1">Deleted scans will show up here.</p>
          </div>
        ) : (
          filtered.map((scan) => (
            <article
              key={scan.id}
              className="on-panel rounded-[22px] border border-line bg-panel p-5 flex flex-col gap-4"
            >
              <div>
                <p className="text-[11px] uppercase tracking-[0.14em] text-mute">{scan.type}</p>
                <h3 className="mt-1 font-display text-lg font-semibold leading-snug">
                  {scan.scan_name}
                </h3>
                <p className="mt-2 text-xs text-mute">{formatDateAMPM(scan.created_at)}</p>
              </div>
              <button className="btn btn-ghost mt-auto self-start" onClick={() => setSelectedScan(scan)}>
                Restore
              </button>
            </article>
          ))
        )}
      </div>

      {selectedScan && (
        <div className="fixed inset-0 z-[60] flex items-center justify-center p-4">
          <button className="absolute inset-0 bg-ink/40" onClick={() => setSelectedScan(null)} />
          <div className="on-panel relative w-full max-w-md rounded-3xl bg-panel border border-line p-6 text-ink">
            <p className="font-display text-xl font-semibold">Restore “{selectedScan.scan_name}”?</p>
            <p className="mt-2 text-sm text-mute">It will return to your active scans list.</p>
            <div className="mt-6 flex gap-2 justify-end">
              <button className="btn btn-ghost" onClick={() => setSelectedScan(null)}>
                Cancel
              </button>
              <button className="btn btn-accent" onClick={handleRestore}>
                Restore
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Trash;
