import React, { useEffect, useMemo, useState } from "react";
import { getAPI } from "../caller/axiosUrls.js";
import { useNavigate } from "react-router-dom";
import toast from "react-hot-toast";
import { useAuth } from "../contexts/AuthContext.jsx";
import CircularCarousel from "../components/CircularCarousel.jsx";
import { WavePanel } from "../components/SoftCardWaves";
import { isDemoUser, isReadOnlyUser } from "../utils/access";

const VARIANT = {
  network: { core: ["#A88CFF", "#5846B4"], glow: "rgba(124,92,255,0.35)" },
  web: { core: ["#B9A6FF", "#5A46B4"], glow: "rgba(124,92,255,0.32)" },
  endpoint: { core: ["#B9A6FF", "#5A46B4"], glow: "rgba(88,70,180,0.35)" },
  host: { core: ["#48C8A0", "#0B6E4F"], glow: "rgba(11,110,79,0.3)" },
  compliance: { core: ["#E08A5A", "#783C1E"], glow: "rgba(196,92,38,0.28)" },
};

const variantFor = (title = "") => {
  const key = title.toLowerCase();
  if (key.includes("network")) return "network";
  if (key.includes("web")) return "web";
  if (key.includes("endpoint") || key.includes("device")) return "endpoint";
  if (key.includes("host") || key.includes("ping") || key.includes("discover")) return "host";
  return "compliance";
};

const escapeXml = (s) =>
  String(s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");

/** Split title into up to 2 lines for the card face */
const titleLines = (title = "") => {
  const words = title.trim().split(/\s+/);
  if (words.length <= 1) return [title];
  if (words.length === 2) return words;
  const mid = Math.ceil(words.length / 2);
  return [words.slice(0, mid).join(" "), words.slice(mid).join(" ")];
};

const cardSrc = (title, category = "", { comingSoon = false, premium = false } = {}) => {
  const v = VARIANT[variantFor(title)];
  const lines = titleLines(title);
  const lineSvgs = lines
    .map((line, i) => {
      const y = lines.length === 1 ? 292 : 268 + i * 36;
      return `<text x="200" y="${y}" text-anchor="middle" fill="#152018" font-family="Sora, Instrument Sans, Arial, sans-serif" font-size="${
        lines.length === 1 ? 28 : 24
      }" font-weight="650" letter-spacing="-0.5">${escapeXml(line)}</text>`;
    })
    .join("");
  const sub = category
    ? `<text x="200" y="340" text-anchor="middle" fill="#66706a" font-family="Instrument Sans, Arial, sans-serif" font-size="14" font-weight="500">${escapeXml(
        category
      )}</text>`
    : "";

  let badge = "";
  if (comingSoon) {
    badge = `
  <rect x="248" y="18" width="134" height="36" rx="18" fill="#152018"/>
  <text x="315" y="42" text-anchor="middle" fill="#FFFCFF" font-family="Instrument Sans, Arial, sans-serif" font-size="13" font-weight="700" letter-spacing="0.8">COMING SOON</text>`;
  } else if (premium) {
    badge = `
  <rect x="278" y="18" width="104" height="36" rx="18" fill="#0B6E4F"/>
  <text x="330" y="42" text-anchor="middle" fill="#FFFCFF" font-family="Instrument Sans, Arial, sans-serif" font-size="13" font-weight="700" letter-spacing="0.8">PREMIUM</text>`;
  }

  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400" width="400" height="400">
  <defs>
    <linearGradient id="bg" x1="40" y1="20" x2="360" y2="380" gradientUnits="userSpaceOnUse">
      <stop stop-color="#F4F7FB"/><stop offset="1" stop-color="#C9D3E0"/>
    </linearGradient>
    <linearGradient id="core" x1="140" y1="90" x2="260" y2="230" gradientUnits="userSpaceOnUse">
      <stop stop-color="${v.core[0]}"/><stop offset="1" stop-color="${v.core[1]}"/>
    </linearGradient>
    <filter id="soft" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="10"/>
    </filter>
  </defs>
  <rect width="400" height="400" rx="36" fill="url(#bg)"/>
  <circle cx="200" cy="150" r="70" fill="${v.glow}" filter="url(#soft)"/>
  <rect x="78" y="72" width="140" height="42" rx="12" fill="#F7F9FC" stroke="#fff" stroke-width="2" transform="rotate(-16 78 72)" opacity=".95"/>
  <rect x="210" y="168" width="120" height="38" rx="12" fill="#D5DEE9" stroke="#fff" stroke-width="2" transform="rotate(12 210 168)" opacity=".9"/>
  <rect x="148" y="100" width="104" height="104" rx="26" fill="url(#core)" transform="rotate(10 200 152)"/>
  <rect x="148" y="100" width="104" height="104" rx="26" fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="2" transform="rotate(10 200 152)"/>
  <rect x="40" y="236" width="320" height="128" rx="24" fill="rgba(255,252,247,0.82)"/>
  ${lineSvgs}
  ${sub}
  ${badge}
</svg>`;

  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
};

function NewScans() {
  const [scanData, setScanData] = useState({});
  const [tabs, setTabs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [activeTitle, setActiveTitle] = useState("");
  const { user } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    (async () => {
      setLoading(true);
      try {
        const response = await getAPI("/typescan/");
        setScanData(response.typescans || {});
        setTabs(response.types || []);
      } catch (error) {
        toast.error(error.message);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const allItems = useMemo(() => {
    const order = tabs.length ? tabs : Object.keys(scanData);
    const flat = [];
    const seen = new Set();
    for (const tab of order) {
      for (const item of scanData[tab] || []) {
        if (seen.has(item.title)) continue;
        seen.add(item.title);
        flat.push({ ...item, category: tab });
      }
    }
    return flat;
  }, [scanData, tabs]);

  const carouselItems = useMemo(
    () =>
      allItems.map((item) => {
        const readOnly = isReadOnlyUser(user);
        const isPremiumLocked = !!(item.premium_feat && readOnly);
        return {
          src: cardSrc(item.title, item.category, {
            comingSoon: !!item.coming_soon,
            premium: (isPremiumLocked || readOnly) && !item.coming_soon,
          }),
          alt: item.title,
          title: item.title,
          subtitle: item.coming_soon
            ? "Coming soon"
            : readOnly
              ? "Read-only"
              : isPremiumLocked
                ? "Premium"
                : item.category || "",
          coming_soon: item.coming_soon,
          premium_feat: item.premium_feat,
          raw: item,
        };
      }),
    [allItems, user]
  );

  useEffect(() => {
    setActiveTitle(carouselItems[0]?.title || "");
  }, [carouselItems]);

  const goToTemplate = (item) => {
    if (!item) return;
    if (item.coming_soon) {
      toast("This template is coming soon", { icon: "⏳" });
      return;
    }
    if (isDemoUser(user) || isReadOnlyUser(user)) {
      toast(
        isDemoUser(user)
          ? "Demo is read-only — create a workspace to run scans"
          : "Read-only plan — upgrade to launch scans",
        { icon: "🔒" }
      );
      return;
    }
    if (item.premium_feat && user?.premium_key === "trial") {
      toast("Premium template — upgrade to unlock", { icon: "🔒" });
      return;
    }
    navigate(`/panel/newscan/${item.title.toLowerCase().replace(/\s+/g, "")}`);
  };

  return (
    <div className="rise space-y-8">
      <div className="max-w-2xl">
        <p className="page-kicker">Launch</p>
        <h1 className="page-title">Pick a scan template</h1>
        <p className="page-sub">
          All templates in one carousel — spin, focus a card, then continue.
        </p>
      </div>

      {loading ? (
        <p className="text-sm shell-muted">Loading templates…</p>
      ) : carouselItems.length === 0 ? (
        <p className="shell-muted text-sm">No templates available.</p>
      ) : (
        <div className="space-y-5">
          <WavePanel
            className="rounded-[28px] overflow-hidden"
            variant="glow"
            style={{ width: "100%", height: "420px" }}
          >
            <CircularCarousel
              items={carouselItems}
              preset="cylinder"
              intro="none"
              cardWidth={200}
              aspectRatio={1}
              speed={14}
              captions={false}
              gap={22}
              tilt={-5}
              curve={1}
              perspective={2500}
              autoplay="drift"
              interval={3}
              direction="left"
              momentum={0.6}
              snap
              pauseOnHover
              focusOnClick
              draggable
              parallax={0.3}
              stretch={0.5}
              fadeColor="#fffcf7"
              depthFade={0.45}
              innerShade={0.35}
              cornerRadius={18}
              onChange={(index) => setActiveTitle(carouselItems[index]?.title || "")}
              onItemClick={(item) => goToTemplate(item?.raw || item)}
            />
          </WavePanel>

          <WavePanel className="rounded-[24px]" variant="end">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 px-5 py-4">
              <div>
                <p className="text-[11px] uppercase tracking-[0.14em] text-mute">Selected</p>
                <p className="font-display text-xl font-semibold mt-1">{activeTitle || "—"}</p>
              </div>
              <button
                type="button"
                className="btn btn-accent"
                onClick={() => {
                  const hit = carouselItems.find((c) => c.title === activeTitle) || carouselItems[0];
                  goToTemplate(hit?.raw || hit);
                }}
              >
                Continue →
              </button>
            </div>
          </WavePanel>
        </div>
      )}
    </div>
  );
}

export default NewScans;
