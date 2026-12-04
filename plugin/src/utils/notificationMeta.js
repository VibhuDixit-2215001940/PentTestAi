import {
  HiCheckCircle,
  HiExclamationTriangle,
  HiInformationCircle,
  HiShieldCheck,
  HiShieldExclamation,
} from "react-icons/hi2";

export const notificationTypeStyles = {
  success: {
    title: "Successful scan",
    Icon: HiShieldCheck,
    iconWrap: "bg-emerald-500/12 text-emerald-600 ring-1 ring-emerald-500/20",
    accent: "bg-emerald-500",
  },
  complete: {
    title: "Scan completed",
    Icon: HiCheckCircle,
    iconWrap: "bg-emerald-500/12 text-emerald-700 ring-1 ring-emerald-500/15",
    accent: "bg-emerald-500",
  },
  warning: {
    title: "Scan warning",
    Icon: HiExclamationTriangle,
    iconWrap: "bg-amber-500/12 text-amber-600 ring-1 ring-amber-500/20",
    accent: "bg-amber-500",
  },
  error: {
    title: "Scan failure",
    Icon: HiShieldExclamation,
    iconWrap: "bg-red-500/12 text-red-600 ring-1 ring-red-500/20",
    accent: "bg-red-500",
  },
  info: {
    title: "System update",
    Icon: HiInformationCircle,
    iconWrap: "bg-violet-500/10 text-violet-700 ring-1 ring-violet-400/25",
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

export function stripNotificationEmoji(message = "") {
  return String(message)
    .replace(/^[✅❌⚠⚠️ℹ️]\s*/u, "")
    .trim();
}

export function parseNotificationCopy(message = "") {
  const type = classifyNotification(message);
  const description = stripNotificationEmoji(message);
  return {
    type,
    title: notificationTypeStyles[type].title,
    description: description || "Notification",
  };
}
