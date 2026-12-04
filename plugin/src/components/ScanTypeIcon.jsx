import React from "react";

/** Smooth glass/metal isometric-style tile icons (no external assets). */
export default function ScanTypeIcon({ title = "" }) {
  const key = title.toLowerCase();
  let variant = "cube";
  if (key.includes("network")) variant = "network";
  else if (key.includes("web")) variant = "web";
  else if (key.includes("endpoint") || key.includes("device")) variant = "endpoint";
  else if (key.includes("host") || key.includes("ping") || key.includes("discover")) variant = "host";
  else if (key.includes("iso") || key.includes("soc") || key.includes("compl")) variant = "compliance";

  return (
    <div className="scan-icon" data-variant={variant} aria-hidden="true">
      <div className="scan-icon__glow" />
      <div className="scan-icon__plate scan-icon__plate--a" />
      <div className="scan-icon__plate scan-icon__plate--b" />
      <div className="scan-icon__core" />
      <div className="scan-icon__cap" />
    </div>
  );
}
