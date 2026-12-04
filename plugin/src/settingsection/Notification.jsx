import React, { useEffect, useMemo, useState } from "react";
import { getAPI, postAPI } from "../caller/axiosUrls";
import { WavePanel } from "../components/SoftCardWaves";
import {
  notificationTypeStyles,
  parseNotificationCopy,
  stripNotificationEmoji,
} from "../utils/notificationMeta";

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
      notifications
        .filter((n) => n.message.toLowerCase().includes(search.toLowerCase()))
        .map((n) => ({ ...n, ...parseNotificationCopy(n.message) })),
    [notifications, search]
  );

  const active = filtered.find((n) => n.id === activeId) || filtered[0];
  const activeStyle = active
    ? notificationTypeStyles[active.type] || notificationTypeStyles.info
    : null;
  const ActiveIcon = activeStyle?.Icon;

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
        <div className="border-b lg:border-b-0 lg:border-r border-line/80 flex flex-col bg-white/25">
          <div className="p-4 border-b border-line/70">
            <input
              className="field"
              placeholder="Search messages…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <div className="flex-1 overflow-y-auto max-h-[420px] lg:max-h-none p-3 space-y-1.5">
            {filtered.length === 0 ? (
              <p className="p-4 text-sm text-mute">No notifications match.</p>
            ) : (
              filtered.map((n) => {
                const style = notificationTypeStyles[n.type] || notificationTypeStyles.info;
                const Icon = style.Icon;
                const selected = active?.id === n.id;
                const unread = !n.acknowledged;
                return (
                  <button
                    key={n.id}
                    type="button"
                    onClick={() => setActiveId(n.id)}
                    className={`group w-full text-left rounded-2xl px-3 py-3 transition duration-200 ${
                      selected
                        ? "bg-white/90 shadow-sm ring-1 ring-violet-300/45"
                        : unread
                          ? "bg-white/45 hover:bg-white/70 ring-1 ring-transparent hover:ring-violet-200/40"
                          : "bg-transparent hover:bg-white/55"
                    }`}
                  >
                    <div className="flex gap-3 items-start">
                      <div
                        className={`mt-0.5 h-9 w-9 shrink-0 rounded-xl flex items-center justify-center ${style.iconWrap}`}
                      >
                        <Icon className="h-[18px] w-[18px]" aria-hidden="true" />
                      </div>
                      <div className="min-w-0 flex-1">
                        <div className="flex items-start justify-between gap-2">
                          <p
                            className={`text-sm leading-snug truncate ${
                              unread ? "font-semibold text-ink" : "font-medium text-ink/85"
                            }`}
                          >
                            {n.title}
                          </p>
                          {unread ? (
                            <span
                              className="mt-1.5 h-2 w-2 shrink-0 rounded-full bg-violet-500 shadow-[0_0_0_3px_rgba(139,92,246,0.16)]"
                              title="Unread"
                              aria-label="Unread"
                            />
                          ) : (
                            <span className="mt-1.5 h-2 w-2 shrink-0 rounded-full bg-transparent" aria-hidden="true" />
                          )}
                        </div>
                        <p className="mt-0.5 text-[11px] text-mute tabular-nums">{n.date}</p>
                        <p
                          className={`mt-1.5 text-[13px] leading-relaxed line-clamp-2 ${
                            unread ? "text-[#3f4650]" : "text-mute"
                          }`}
                        >
                          {n.description}
                        </p>
                      </div>
                    </div>
                  </button>
                );
              })
            )}
          </div>
        </div>

        <div className="p-6 md:p-8 flex flex-col">
          {!active ? (
            <div className="m-auto text-center text-mute text-sm">Select a notification</div>
          ) : (
            <>
              <div className="flex items-start justify-between gap-4">
                <div className="flex items-start gap-3 min-w-0">
                  {ActiveIcon && (
                    <div
                      className={`h-10 w-10 shrink-0 rounded-xl flex items-center justify-center ${activeStyle.iconWrap}`}
                    >
                      <ActiveIcon className="h-5 w-5" aria-hidden="true" />
                    </div>
                  )}
                  <div className="min-w-0">
                    <p className="text-[11px] uppercase tracking-[0.14em] text-mute">
                      {active.acknowledged ? "Read" : "Unread"}
                    </p>
                    <p className="mt-2 text-sm text-mute">{active.date}</p>
                  </div>
                </div>
                {!active.acknowledged && (
                  <button className="btn btn-ghost" onClick={() => markRead(active.id)}>
                    Mark read
                  </button>
                )}
              </div>
              <p className="mt-8 font-display text-2xl font-semibold leading-snug text-ink">
                {stripNotificationEmoji(active.message)}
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
