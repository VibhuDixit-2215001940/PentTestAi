import axios from "../caller/axiosConfig";

/**
 * Download the Windows endpoint/network agent (JWT-authenticated).
 * Backend stamps an activation code into the filename when available.
 */
export async function downloadWindowsAgent() {
  const response = await axios.get("/agent/download", {
    responseType: "blob",
    headers: { Accept: "application/octet-stream" },
  });

  if (response?.status === 401) {
    throw new Error("Session expired. Please sign in again.");
  }
  if (!response || response.status >= 400) {
    const detail =
      response?.data instanceof Blob
        ? await response.data.text().catch(() => "")
        : "";
    let message = "Could not download the Windows agent.";
    try {
      const parsed = detail ? JSON.parse(detail) : null;
      message = parsed?.detail || parsed?.message || message;
    } catch {
      if (detail) message = detail.slice(0, 180);
    }
    throw new Error(message);
  }

  const blob = response.data;
  if (!(blob instanceof Blob) || blob.size < 1000) {
    throw new Error("Agent executable missing on server. Ask admin to build PentestAI-Agent.exe.");
  }

  const disposition = response.headers?.["content-disposition"] || "";
  const match = /filename\*?=(?:UTF-8''|")?([^\";]+)/i.exec(disposition);
  const filename = match
    ? decodeURIComponent(match[1].replace(/"/g, ""))
    : "PentestAI-Agent.exe";

  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);

  return { filename, size: blob.size };
}
