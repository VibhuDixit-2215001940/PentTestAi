import React, { useEffect, useMemo, useState } from "react";
import { getAPI, postAPI } from "../caller/axiosUrls";
import { WavePanel } from "../components/SoftCardWaves";

const Notification = () => {
  const [search, setSearch] = useState("");
  const [notifications, setNotifications] = useState([]);
  const [activeId, setActiveId] = useState(null);

  const fetchNotifications = async () => {
    try {
      const response = await getAPI("/notifications/");
      const list = response.notifications || [];
      setNotifications(list);
      if (!activeId && list[0]) setActiveId(list[0].id);
    } catch (error) {
      console.error(error);
    }
  };

  useEffect(() => {
    fetchNotifications();
  }, []);

  const filtered = useMemo(
    () =>
      notifications.filter((n) =>
        n.message.toLowerCase().includes(search.toLowerCase())
      ),
    [notifications, search]
  );

  const active = filtered.find((n) => n.id === activeId) || filtered[0];

  const markRead = async (id) => {
    try {
      await postAPI(`/notifications/acknowledge/${id}`);
      setNotifications((prev) =>
        prev.map((n) => (n.id === id ? { ...n, acknowledged: true } : n))
      );
    } catch (e) {
      console.error(e);
    }
  };

  return (
    <div className="rise space-y-6">
      <div>
        <p className="page-kicker">Inbox</p>
        <h1 className="page-title">Notifications</h1>
        <p className="page-sub">Mail-style feed — pick a thread on the left, read on the right.</p>
      </div>

      <WavePanel
        className="rounded-[28px] overflow-hidden min-h-[520px]"
        contentClassName="min-h-[520px] grid lg:grid-cols-[0.95fr_1.25fr]"
        variant="glow"
      >
        <div className="border-b lg:border-b-0 lg:border-r border-line flex flex-col">
          <div className="p-4 border-b border-line">
            <input
              className="field"
              placeholder="Search messages…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <div className="flex-1 overflow-y-auto max-h-[420px] lg:max-h-none">
            {filtered.length === 0 ? (
              <p className="p-6 text-sm text-mute">No notifications match.</p>
            ) : (
              filtered.map((n) => (
                <button
                  key={n.id}
                  type="button"
                  onClick={() => setActiveId(n.id)}
                  className={`w-full text-left px-4 py-4 border-b border-line transition ${
                    active?.id === n.id ? "bg-canvas" : "hover:bg-canvas/60"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span
                      className={`h-2 w-2 rounded-full ${
                        n.acknowledged ? "bg-line" : "bg-accent"
                      }`}
                    />
                    <span className="text-[11px] text-mute ml-auto">{n.date}</span>
                  </div>
                  <p className="mt-2 text-sm line-clamp-2 text-ink">{n.message}</p>
                </button>
              ))
            )}
          </div>
        </div>

        <div className="p-6 md:p-8 flex flex-col">
          {!active ? (
            <div className="m-auto text-center text-mute text-sm">Select a notification</div>
          ) : (
            <>
              <div className="flex items-start justify-between gap-4">
                <div>
                  <p className="text-[11px] uppercase tracking-[0.14em] text-mute">
                    {active.acknowledged ? "Read" : "Unread"}
                  </p>
                  <p className="mt-2 text-sm text-mute">{active.date}</p>
                </div>
                {!active.acknowledged && (
                  <button className="btn btn-ghost" onClick={() => markRead(active.id)}>
                    Mark read
                  </button>
                )}
              </div>
              <p className="mt-8 font-display text-2xl font-semibold leading-snug text-ink">
                {active.message}
              </p>
              <div className="mt-auto pt-10 text-xs text-mute border-t border-line">
                Tip: the bell in the top bar opens a quick inbox drawer from any page.
              </div>
            </>
          )}
        </div>
      </WavePanel>
    </div>
  );
};

export default Notification;
