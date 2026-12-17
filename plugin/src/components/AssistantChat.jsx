import React, { useEffect, useRef, useState } from "react";
import { HiOutlineSparkles, HiXMark, HiPaperAirplane } from "react-icons/hi2";
import { postAPI } from "../caller/axiosUrls";
import { useAuth } from "../contexts/AuthContext";
import { isDemoUser } from "../utils/access";

const WELCOME =
  "Hi — I’m the PentestAI assistant. Ask what this console provides, how to run Ping Only / Network / Endpoint / Web / ISO scans, agent setup, reports, or cybersecurity basics.";

const SUGGESTIONS = [
  "What does PentestAI provide?",
  "How do I run an ISO assessment?",
  "Agent is offline — what should I do?",
  "Explain the OWASP Top 10 briefly",
];

export default function AssistantChat() {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [messages, setMessages] = useState([{ role: "assistant", content: WELCOME }]);
  const bottomRef = useRef(null);
  const demo = isDemoUser(user);

  useEffect(() => {
    if (open) bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, open, busy]);

  const send = async (text) => {
    const content = (text ?? input).trim();
    if (!content || busy) return;

    const nextHistory = [...messages, { role: "user", content }];
    setMessages(nextHistory);
    setInput("");
    setBusy(true);
    try {
      const history = nextHistory
        .filter((m) => m.role === "user" || m.role === "assistant")
        .slice(0, -1)
        .slice(-16);
      const res = await postAPI("/chat/", { message: content, history });
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: res.reply || "No reply received." },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: err?.message || "Could not reach the assistant. Try again in a moment.",
        },
      ]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed bottom-5 right-5 z-[55] flex flex-col items-end gap-3">
      {open && (
        <div
          className="w-[min(100vw-1.5rem,380px)] h-[min(70vh,520px)] rounded-[22px] border border-white/20 bg-[#0c1210]/95 backdrop-blur-xl shadow-[0_24px_60px_rgba(0,0,0,0.55)] flex flex-col overflow-hidden text-ink"
          role="dialog"
          aria-label="PentestAI assistant"
        >
          <div className="shrink-0 px-4 py-3 border-b border-white/10 bg-white/[0.04] flex items-start justify-between gap-3">
            <div>
              <p className="font-display text-[15px] font-semibold text-white tracking-tight">
                PentestAI Assistant
              </p>
              <p className="text-[11px] text-white/55 mt-0.5">
                Product help · cyber basics{demo ? " · demo mode" : ""}
              </p>
            </div>
            <button
              type="button"
              className="h-8 w-8 rounded-full border border-white/20 text-white/80 hover:bg-white/10 flex items-center justify-center"
              onClick={() => setOpen(false)}
              aria-label="Close assistant"
            >
              <HiXMark className="h-4 w-4" />
            </button>
          </div>

          <div className="flex-1 overflow-y-auto px-3 py-3 space-y-3">
            {messages.map((m, i) => (
              <div
                key={`${m.role}-${i}`}
                className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
              >
                <div
                  className={`max-w-[88%] rounded-2xl px-3.5 py-2.5 text-[13px] leading-relaxed whitespace-pre-wrap ${
                    m.role === "user"
                      ? "bg-emerald-600 text-white rounded-br-md"
                      : "bg-white text-ink rounded-bl-md border border-black/5"
                  }`}
                >
                  {m.content}
                </div>
              </div>
            ))}
            {busy && (
              <div className="flex justify-start">
                <div className="rounded-2xl rounded-bl-md bg-white/90 px-3.5 py-2.5 text-[12px] text-mute">
                  Thinking…
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {messages.length <= 2 && (
            <div className="shrink-0 px-3 pb-2 flex flex-wrap gap-1.5">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  type="button"
                  disabled={busy}
                  onClick={() => send(s)}
                  className="text-[11px] rounded-full border border-white/20 bg-white/5 px-2.5 py-1 text-white/80 hover:bg-white/12 disabled:opacity-50"
                >
                  {s}
                </button>
              ))}
            </div>
          )}

          <form
            className="shrink-0 border-t border-white/10 p-3 flex gap-2"
            onSubmit={(e) => {
              e.preventDefault();
              send();
            }}
          >
            <input
              className="flex-1 rounded-xl border border-white/15 bg-white/95 px-3 py-2.5 text-sm text-ink placeholder:text-mute outline-none focus:border-emerald-500/60"
              placeholder="Ask about scans, agent, cyber…"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={busy}
              maxLength={4000}
            />
            <button
              type="submit"
              disabled={busy || !input.trim()}
              className="h-10 w-10 shrink-0 rounded-xl bg-emerald-600 text-white flex items-center justify-center disabled:opacity-40 hover:bg-emerald-500"
              aria-label="Send"
            >
              <HiPaperAirplane className="h-4 w-4" />
            </button>
          </form>
        </div>
      )}

      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="h-12 w-12 rounded-full border border-white/25 bg-emerald-600 text-white shadow-lg shadow-emerald-900/40 flex items-center justify-center hover:bg-emerald-500 transition"
        aria-label={open ? "Close assistant" : "Open assistant"}
      >
        {open ? <HiXMark className="h-5 w-5" /> : <HiOutlineSparkles className="h-5 w-5" />}
      </button>
    </div>
  );
}
