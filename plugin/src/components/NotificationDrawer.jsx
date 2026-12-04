import React, { useEffect, useMemo, useState } from "react";
import {
  HiCheckCircle,
  HiExclamationTriangle,
  HiInformationCircle,
  HiXCircle,
  HiXMark,
} from "react-icons/hi2";
import SoftCardWaves from "./SoftCardWaves";

const typeStyles = {
  success: {
    title: "Successful scan",
    Icon: HiCheckCircle,
    iconWrap: "bg-emerald-500/12 text-emerald-600 ring-emerald-500/20",
    accent: "bg-emerald-500",
  },
  complete: {
    title: "Scan completed",
    Icon: HiCheckCircle,
    iconWrap: "bg-emerald-500/12 text-emerald-700 ring-emerald-500/15",
    accent: "bg-emerald-500",
  },
  warning: {
    title: "Scan warning",
    Icon: HiExclamationTriangle,
    iconWrap: "bg-amber-500/12 text-amber-600 ring-amber-500/20",
    accent: "bg-amber-500",
  },
  error: {
    title: "Scan failure",
    Icon: HiXCircle,
    iconWrap: "bg-red-500/12 text-red-600 ring-red-500/20",
    accent: "bg-red-500",
  },
  info: {
    title: "System update",
    Icon: HiInformationCircle,
    iconWrap: "bg-slate-500/10 text-slate-600 ring-slate-400/25",
    accent: "bg-violet-500",
  },
};

export function classifyNotification(message = "") {
  const raw = String(message);
  const m = raw.toLowerCase();

  if (
    raw.includes("❌") ||
    /\bfail(?:ed|ure)?\b/.test(m) ||
    m.includes("went wrong") ||
    m.includes("didn't finish") ||
    m.includes("did not finish") ||
    m.includes("ran into a problem")
  ) {
    return "error";
  }
  if (raw.includes("⚠") || /\bwarn(?:ing)?\b/.test(m)) {
    return "warning";
  }
  if (
    m.includes("without issues") ||
    m.includes("completed successfully") ||
    m.includes("all systems are go") ||
    m.includes("success!")
  ) {
    return "success";
  }
  if (
    raw.includes("✅") ||
    m.includes("completed") ||
    m.includes("finished") ||
    m.includes("wrapped up") ||
    m.includes("now available")
  ) {
    return "complete";
  }
  return "info";
}

export function parseNotificationCopy(message = "") {
  const type = classifyNotification(message);
  const description = String(message)
    .replace(/^[✅❌⚠⚠️ℹ️]\s*/u, "")
    .trim();
  return {
    type,
    title: typeStyles[type].title,
    description: description || "Notification",
  };
}

export default function NotificationDrawer({
  open,
  notes,
  unread,
  onClose,
  onAcknowledge,
  onAcknowledgeAll,
  onOpenFullInbox,
}) {
  const [mounted, setMounted] = useState(open);
  const [visible, setVisible] = useState(open);

  useEffect(() => {
    if (open) {
      setMounted(true);
      const id = requestAnimationFrame(() => setVisible(true));
      return () => cancelAnimationFrame(id);
    }
    setVisible(false);
    const t = setTimeout(() => setMounted(false), 280);
    return () => clearTimeout(t);
  }, [open]);

  const items = useMemo(
    () =>
      notes.map((n) => ({
        ...n,
        ...parseNotificationCopy(n.message),
      })),
    [notes]
  );

  if (!mounted) return null;

  return (
    <div className="fixed inset-0 z-50" role="dialog" aria-modal="true" aria-label="Notifications">
      <button
        type="button"
        className={`absolute inset-0 bg-black/45 backdrop-blur-[2px] transition-opacity duration-300 ${
          visible ? "opacity-100" : "opacity-0"
        }`}
        onClick={onClose}
        aria-label="Close notifications"
      />

      <aside
        className={`notification-drawer absolute right-0 top-0 h-full w-full max-w-md flex flex-col overflow-hidden border-l border-white/50 shadow-[-20px_0_60px_rgba(40,20,90,0.18)] transition-transform duration-300 ease-out ${
          visible ? "translate-x-0" : "translate-x-full"
        }`}
        style={{
          background:
            "linear-gradient(165deg, rgba(250,247,255,0.78) 0%, rgba(244,240,255,0.72) 45%, rgba(255,255,255,0.8) 100%)",
        }}
      >
        <SoftCardWaves variant="panel" />

        {/* Soft purple ambient wash — keeps waves feathered, never a hard rect */}
        <div
          className="pointer-events-none absolute inset-0 z-[1]"
          aria-hidden="true"
          style={{
            background:
              "radial-gradient(ellipse 95% 58% at 78% -8%, rgba(124,92,255,0.28), transparent 60%), radial-gradient(ellipse 75% 48% at 8% 108%, rgba(255,159,252,0.18), transparent 58%), linear-gradient(180deg, rgba(255,255,255,0.18), rgba(255,255,255,0.42) 40%, rgba(255,255,255,0.62))",
          }}
        />

        <header className="relative z-10 shrink-0 px-5 pt-5 pb-4 border-b border-violet-200/40 bg-white/35 backdrop-blur-xl">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <div className="flex items-center gap-2.5">
                <h2 className="font-display text-lg font-semibold tracking-tight text-ink">
                  Notifications
                </h2>
                {unread > 0 && (
                  <span className="inline-flex min-w-[1.35rem] h-5 px-1.5 items-center justify-center rounded-full bg-emerald-600 text-[11px] font-semibold text-white">
                    {unread}
                  </span>
                )}
              </div>
              <p className="mt-1 text-xs text-mute">
                {unread === 0 ? "You're all caught up" : `${unread} unread in your inbox`}
              </p>
            </div>
            <button
              type="button"
              onClick={onClose}
              className="h-9 w-9 shrink-0 rounded-full border border-violet-200/60 bg-white/70 text-ink/70 hover:text-ink hover:bg-white transition flex items-center justify-center"
              aria-label="Close"
            >
              <HiXMark className="h-5 w-5" />
            </button>
          </div>

          <div className="mt-3 flex items-center justify-between gap-3">
            <button
              type="button"
              disabled={unread === 0}
              onClick={onAcknowledgeAll}
              className="text-xs font-semibold text-accent disabled:opacity-40 disabled:cursor-not-allowed hover:underline underline-offset-2"
            >
              Mark all as read
            </button>
            <button
              type="button"
              className="text-xs font-semibold text-violet-700/80 hover:text-violet-800 hover:underline underline-offset-2"
              onClick={onOpenFullInbox}
            >
              View all notifications
            </button>
          </div>
        </header>

        <div className="relative z-10 flex-1 overflow-y-auto overscroll-contain px-4 py-4 space-y-3">
          {items.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-violet-200/70 bg-white/50 px-5 py-10 text-center">
              <p className="font-display font-semibold text-ink">No notifications yet</p>
              <p className="mt-1.5 text-sm text-mute">
                Scan activity and system updates will show up here.
              </p>
            </div>
          ) : (
            items.map((n) => {
              const style = typeStyles[n.type] || typeStyles.info;
              const Icon = style.Icon;
              const unreadItem = !n.acknowledged;
              return (
                <article
                  key={n.id}
                  className={`group relative rounded-2xl border p-3.5 transition duration-200 ${
                    unreadItem
                      ? "border-violet-300/55 bg-white/78 shadow-[0_8px_28px_rgba(82,39,255,0.08)] ring-1 ring-violet-400/15"
                      : "border-white/70 bg-white/52 hover:bg-white/70"
                  } hover:shadow-[0_10px_30px_rgba(28,20,60,0.08)]`}
                >
                  {unreadItem && (
                    <span
                      className={`absolute left-0 top-4 bottom-4 w-[3px] rounded-full ${style.accent} opacity-80`}
                      aria-hidden="true"
                    />
                  )}
                  <div className="flex gap-3">
                    <div
                      className={`mt-0.5 h-10 w-10 shrink-0 rounded-xl ring-1 flex items-center justify-center ${style.iconWrap}`}
                    >
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-start justify-between gap-2">
                        <p className="font-display text-sm font-semibold text-ink leading-snug">
                          {n.title}
                        </p>
                        {unreadItem && (
                          <span
                            className="mt-1 h-2 w-2 shrink-0 rounded-full bg-violet-500 shadow-[0_0_0_3px_rgba(139,92,246,0.18)]"
                            title="Unread"
                            aria-label="Unread"
                          />
                        )}
                      </div>
                      <p className="mt-1 text-sm text-[#4b5563] leading-relaxed break-words">
                        {n.description}
                      </p>
                      <div className="mt-3 flex items-center justify-between gap-3">
                        <time className="text-[11px] text-mute tabular-nums">{n.date || "—"}</time>
                        {unreadItem ? (
                          <button
                            type="button"
                            onClick={() => onAcknowledge(n.id)}
                            className="text-[11px] font-semibold text-accent hover:underline underline-offset-2"
                          >
                            Mark as read
                          </button>
                        ) : (
                          <span className="text-[11px] font-medium text-mute/80">Read</span>
                        )}
                      </div>
                    </div>
                  </div>
                </article>
              );
            })
          )}
        </div>

        <footer className="relative z-10 shrink-0 px-5 py-3.5 border-t border-violet-200/40 bg-white/40 backdrop-blur-xl">
          <button
            type="button"
            className="w-full rounded-full border border-violet-200/70 bg-white/80 px-4 py-2.5 text-sm font-semibold text-ink hover:bg-white transition"
            onClick={onOpenFullInbox}
          >
            Open full inbox
          </button>
        </footer>
      </aside>
    </div>
  );
}
