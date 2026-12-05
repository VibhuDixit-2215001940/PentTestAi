import { createRoot } from "react-dom/client";
import FluxLines from "./components/FluxLines";
import CrystalizedBall from "./components/CrystalizedBall";

const rootEl = document.getElementById("landing-hero-bg");
if (rootEl) {
  createRoot(rootEl).render(
    <div className="landing-hero-bg__stage" aria-hidden="true">
      <div className="landing-hero-bg__flux">
        <FluxLines
          colors={["#ffffff", "#ffffff", "#ffffff"]}
          glow={2}
          rimWidth={0.2}
          lineWidth={1}
          flowDirection="down"
          mouseInteraction
          clickSwirl
          speed={0.5}
          scale={1.6}
          turbulence={1}
          fluidity={0.1}
          sharpness={2.5}
          shimmer={1.5}
          mouseStrength={1}
          mouseRadius={0.35}
          intro
          lightMode={false}
          transparent
          backgroundColor="#080810"
        />
      </div>
      <div className="landing-hero-bg__ball">
        <CrystalizedBall
          preset="plasma"
          color="#F25BD0"
          size={0.7}
          crackle={0.85}
          fill={0.5}
          interactive
          hoverStrength={0.7}
          strands={6}
          flares={0.65}
          glow={0.9}
          sparks={0.6}
          particleCount={15000}
          motion="rise"
          particleShape="square"
          depth={0.6}
          sway={0.5}
          twinkle={0.5}
          haze={0.7}
          dustSpeed={1}
          speed={1}
          intro
          paused={false}
          theme="dark"
        />
      </div>
    </div>
  );
}
