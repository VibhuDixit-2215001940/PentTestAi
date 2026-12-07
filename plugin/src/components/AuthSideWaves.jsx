import GradientWaves from "./GradientWaves";

/** Shared left-panel Gradient Waves for Login + Register (SoftCardWaves props). */
const waveProps = {
  horizonColor: "#5227FF",
  waveColor: "#FF9FFC",
  crestColor: "#FFFFFF",
  backgroundColor: "transparent",
  speed: 0.4,
  amplitude: 2.5,
  relief: 1,
  lightAngle: 120,
  mouseInteraction: false,
  swellOnClick: false,
  lightMode: false,
  waveScale: 0.6,
  waveRatio: 0.9,
  swell: 35,
  turbulence: 20,
  tilt: 64,
  zoom: 1,
  height: 5.5,
  fogDepth: 15,
  sheen: 0,
  brightness: 1.08,
  opacity: 1,
  grain: 0.18,
  quality: "medium",
  intro: false,
  parallaxStrength: 0.5,
  mouseStrength: 0.6,
  paused: false,
};

export default function AuthSideWaves() {
  return (
    <div className="absolute inset-0 z-0 overflow-hidden" aria-hidden="true">
      <div style={{ width: "100%", height: "100%", position: "relative" }}>
        <GradientWaves {...waveProps} />
      </div>
      {/* Soft vignette so headline stays readable over bright crests */}
      <div
        className="pointer-events-none absolute inset-0"
        style={{
          background:
            "linear-gradient(180deg, rgba(21,32,24,0.35) 0%, transparent 28%, transparent 62%, rgba(21,32,24,0.55) 100%)," +
            "radial-gradient(ellipse 70% 60% at 30% 45%, rgba(21,32,24,0.45) 0%, transparent 70%)",
        }}
      />
    </div>
  );
}
