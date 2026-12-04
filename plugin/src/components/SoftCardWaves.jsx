import GradientWaves from "./GradientWaves";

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

/**
 * Soft L/R feather + radial mask over GradientWaves (same look as Overview).
 * variant: "glow" | "end" | "panel" (taller drawers / side sheets)
 */
export default function SoftCardWaves({ variant = "glow" }) {
  const radialMask =
    variant === "end"
      ? "radial-gradient(ellipse 78% 95% at 50% 8%, #000 0%, #000 28%, rgba(0,0,0,0.72) 48%, rgba(0,0,0,0.32) 68%, transparent 86%)"
      : variant === "panel"
        ? "radial-gradient(ellipse 115% 70% at 72% 18%, #000 0%, #000 24%, rgba(0,0,0,0.72) 48%, rgba(0,0,0,0.3) 68%, transparent 86%)"
        : "radial-gradient(ellipse 74% 88% at 50% 38%, #000 0%, #000 30%, rgba(0,0,0,0.7) 50%, rgba(0,0,0,0.28) 68%, transparent 84%)";

  const sideFeather =
    "linear-gradient(90deg, transparent 0%, rgba(0,0,0,0.35) 10%, #000 22%, #000 78%, rgba(0,0,0,0.35) 90%, transparent 100%)";

  return (
    <div
      className="pointer-events-none absolute inset-0 z-0 overflow-hidden rounded-[inherit]"
      aria-hidden="true"
    >
      <div
        className="absolute inset-0"
        style={{
          WebkitMaskImage: `${radialMask}, ${sideFeather}`,
          WebkitMaskComposite: "source-in",
          maskImage: `${radialMask}, ${sideFeather}`,
          maskComposite: "intersect",
          WebkitMaskRepeat: "no-repeat",
          maskRepeat: "no-repeat",
          WebkitMaskSize: "100% 100%",
          maskSize: "100% 100%",
        }}
      >
        <div style={{ width: "100%", height: "100%", position: "relative" }}>
          <GradientWaves {...waveProps} />
          <div
            className="absolute inset-0"
            style={{
              background:
                "radial-gradient(ellipse 70% 65% at 50% 40%, rgba(255,255,255,0.22) 0%, rgba(255,255,255,0.08) 45%, rgba(255,255,255,0) 72%)",
            }}
          />
        </div>
      </div>
    </div>
  );
}

/** White panel with Overview-style soft waves behind content. */
export function WavePanel({
  children,
  className = "",
  contentClassName = "",
  variant = "glow",
  style,
  as: Tag = "div",
  ...rest
}) {
  return (
    <Tag
      className={`wave-panel relative overflow-hidden border border-line shadow-sm bg-panel text-ink ${className}`}
      style={{ backgroundColor: "#ffffff", ...style }}
      {...rest}
    >
      <SoftCardWaves variant={variant} />
      <div className={`relative z-10 h-full min-h-0 ${contentClassName}`}>{children}</div>
    </Tag>
  );
}
