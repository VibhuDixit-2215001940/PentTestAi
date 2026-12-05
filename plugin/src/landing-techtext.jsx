import { createRoot } from "react-dom/client";
import TechText from "./components/TechText";

const shared = {
  fontWeight: 360,
  fontSize: 98,
  reveal: "letter",
  dashLength: 4,
  dashGap: 2,
  intro: "none",
  introDuration: 0.01,
  clickKick: true,
  guides: false,
  fontFamily: 'Inter, "Helvetica Neue", Helvetica, Arial, sans-serif',
  letterSpacing: -0.035,
  accentColor: "#E8D5FF",
  reach: 200,
  softness: 0.7,
  lineStyle: "dashed",
  strokeWidth: 1.4,
  speed: 1,
  bounce: 0.4,
  selection: true,
  labels: false,
  color: "#F8FAFC",
  align: "left",
  draggable: true,
  sweep: true,
};

const rootEl = document.getElementById("techtext-landing");
if (rootEl) {
  createRoot(rootEl).render(
    <div className="techtext-landing__stack">
      <div className="techtext-landing__line">
        <TechText {...shared} text="Smarter Security" specks={12} sweepDirection="ltr" />
      </div>
      <div className="techtext-landing__line">
        <TechText {...shared} text="Starts Here" specks={10} sweepDirection="rtl" />
      </div>
    </div>
  );
}
