import React, { useEffect, useState } from "react";
import { NavLink, useNavigate, useLocation } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";
import { getAPI, postAPI } from "../caller/axiosUrls";
import Logo from "../assets/PentestAI.svg";
import { HiOutlineBell, HiOutlineMenuAlt3, HiX } from "react-icons/hi";
import Lightfall from "./Lightfall";

const primaryLinks = [
  { to: "/panel/dashboard", label: "Overview" },
  { to: "/panel/allscan", label: "Scans" },
  { to: "/panel/newscan", label: "Launch" },
  { to: "/panel/trash", label: "Archive" },
  { to: "/panel/helpcenter&faq", label: "Support" },
];

const settingsLinks = [
  { to: "/setting/About", label: "About" },
  { to: "/setting/SMTP", label: "Mail" },
  { to: "/setting/ScannerHealth", label: "Health" },
  { to: "/setting/Notification", label: "Inbox" },
];

export default function AppShell({ children, mode = "app" }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [inboxOpen, setInboxOpen] = useState(false);
  const [notes, setNotes] = useState([]);

  const links = mode === "settings" ? settingsLinks : primaryLinks;

  useEffect(() => {
    setMobileOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const res = await getAPI("/notifications/latest");
        if (alive) setNotes(res.latest_notifications || []);
      } catch {
        /* ignore */
      }
    })();
    return () => {
      alive = false;
    };
  }, [location.pathname]);

  const unread = notes.filter((n) => !n.acknowledged).length;

  const acknowledge = async (id) => {
    try {
      await postAPI(`/notifications/acknowledge/${id}`);
      setNotes((prev) =>
        prev.map((n) => (n.id === id ? { ...n, acknowledged: true } : n))
      );
    } catch {
      /* ignore */
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-black text-ink relative">
      {/* Full-page Lightfall on black (incl. under navbar). */}
      {mode === "app" && (
        <div
          className="pointer-events-none fixed inset-0 z-0 overflow-hidden"
          style={{ background: "#000000" }}
          aria-hidden="true"
        >
          <div style={{ width: "100%", height: "100%", position: "relative" }}>
            <Lightfall
              colors={["#ffffff"]}
              backgroundColor="#000000"
              speed={0.3}
              streakCount={2}
              streakWidth={0.85}
              twinkle={0.35}
              backgroundGlow={0.18}
              headGlow={0.95}
              bloom={0.55}
              mouseInteraction={false}
              holdToWarp={false}
              intro
              streakLength={1}
              density={0.7}
              glow={1.2}
              depth={0.55}
              zoom={3}
              mouseStrength={0.4}
              mouseRadius={0.45}
              lens={0.5}
              fade={0}
              lightMode={false}
            />
          </div>
        </div>
      )}

      <header className="sticky top-0 z-40 border-b border-white/10 bg-transparent">
        <div className="max-w-[1200px] mx-auto px-4 md:px-6 h-16 flex items-center justify-between gap-4">
          <button
            type="button"
            className="flex items-center gap-2.5 shrink-0"
            onClick={() => navigate(mode === "settings" ? "/setting/About" : "/panel/dashboard")}
          >
            <img src={Logo} alt="PentestAI" className="h-8 w-8 rounded-[9px] object-contain" />
            <div className="text-left leading-tight">
              <p className="font-display text-[15px] font-semibold tracking-tight text-white">PentestAI</p>
              <p className="text-[10px] uppercase tracking-[0.18em] text-white/55">
                {mode === "settings" ? "Workspace settings" : "Scan console"}
              </p>
            </div>
          </button>

          <nav className="hidden lg:flex items-center gap-1 rounded-full border border-white/25 bg-white/95 px-1 py-1 backdrop-blur-sm">
            {links.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                className={({ isActive }) =>
                  `px-3.5 py-1.5 rounded-full text-sm transition ${
                    isActive
                      ? "bg-ink text-white"
                      : "text-mute hover:text-ink"
                  }`
                }
              >
                {link.label}
              </NavLink>
            ))}
          </nav>

          <div className="flex items-center gap-2">
            {mode === "app" ? (
              <button
                type="button"
                onClick={() => navigate("/setting/About")}
                className="hidden sm:inline-flex text-sm text-white/70 hover:text-white px-2"
              >
                Settings
              </button>
            ) : (
              <button
                type="button"
                onClick={() => navigate("/panel/dashboard")}
                className="hidden sm:inline-flex text-sm text-white/70 hover:text-white px-2"
              >
                Back to app
              </button>
            )}

            <button
              type="button"
              onClick={() => setInboxOpen((v) => !v)}
              className="relative h-10 w-10 rounded-full border border-white/25 bg-white/95 flex items-center justify-center text-ink hover:border-white/50 transition"
              aria-label="Notifications"
            >
              <HiOutlineBell size={18} />
              {unread > 0 && (
                <span className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-accent text-white text-[10px] flex items-center justify-center">
                  {unread}
                </span>
              )}
            </button>

            <button
              type="button"
              onClick={() => navigate("/panel/profile")}
              className="hidden sm:flex items-center gap-2 rounded-full border border-white/25 bg-white/95 pl-1 pr-3 py-1 hover:border-white/50 transition"
            >
              <span className="h-8 w-8 rounded-full bg-ink text-white text-xs font-semibold flex items-center justify-center">
                {(user?.name || "U").slice(0, 1).toUpperCase()}
              </span>
              <span className="text-sm max-w-[110px] truncate text-ink">{user?.name || "Account"}</span>
            </button>

            <button
              type="button"
              onClick={() => {
                logout(false);
                navigate("/login");
              }}
              className="hidden md:inline-flex text-sm font-medium text-white/70 hover:text-white px-2"
            >
              Sign out
            </button>

            <button
              type="button"
              className="lg:hidden h-10 w-10 rounded-full border border-white/25 bg-white/95 flex items-center justify-center text-ink"
              onClick={() => setMobileOpen((v) => !v)}
            >
              {mobileOpen ? <HiX size={18} /> : <HiOutlineMenuAlt3 size={18} />}
            </button>
          </div>
        </div>

        {mobileOpen && (
          <div className="lg:hidden border-t border-white/10 bg-black/80 backdrop-blur-md px-4 py-3 space-y-1">
            {links.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                className={({ isActive }) =>
                  `block px-3 py-2.5 rounded-xl text-sm ${
                    isActive ? "bg-white text-ink" : "text-white/85 hover:bg-white/10"
                  }`
                }
              >
                {link.label}
              </NavLink>
            ))}
          </div>
        )}
      </header>

      <main className="app-shell-main relative z-10 flex-1 w-full max-w-[1200px] mx-auto px-4 md:px-6 py-8">
        {children}
      </main>

      {inboxOpen && (
        <div className="fixed inset-0 z-50">
          <button
            type="button"
            className="absolute inset-0 bg-ink/30"
            onClick={() => setInboxOpen(false)}
            aria-label="Close notifications"
          />
          <aside className="absolute right-0 top-0 h-full w-full max-w-md bg-white border-l border-line shadow-2xl flex flex-col animate-[slideIn_.25s_ease]">
            <div className="px-5 py-4 border-b border-line flex items-center justify-between">
              <div>
                <p className="font-display text-lg font-semibold">Inbox</p>
                <p className="text-xs text-mute">{unread} unread</p>
              </div>
              <button
                type="button"
                className="text-sm text-accent"
                onClick={() => {
                  setInboxOpen(false);
                  navigate("/setting/Notification");
                }}
              >
                Open full inbox
              </button>
            </div>
            <div className="flex-1 overflow-y-auto">
              {notes.length === 0 ? (
                <p className="p-6 text-sm text-mute">No notifications yet.</p>
              ) : (
                notes.map((n) => (
                  <div
                    key={n.id}
                    className={`px-5 py-4 border-b border-line ${
                      n.acknowledged ? "bg-white" : "bg-accent/5"
                    }`}
                  >
                    <p className="text-sm text-ink leading-relaxed">{n.message}</p>
                    <div className="mt-2 flex items-center justify-between gap-3">
                      <span className="text-[11px] text-mute">{n.date}</span>
                      {!n.acknowledged && (
                        <button
                          type="button"
                          className="text-[11px] font-semibold uppercase tracking-wide text-accent"
                          onClick={() => acknowledge(n.id)}
                        >
                          Mark read
                        </button>
                      )}
                    </div>
                  </div>
                ))
              )}
            </div>
          </aside>
        </div>
      )}
    </div>
  );
}
