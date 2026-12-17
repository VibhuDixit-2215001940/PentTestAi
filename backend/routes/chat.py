"""In-app assistant powered by Groq — available to normal and demo users."""
from __future__ import annotations

import logging
import time
from collections import defaultdict, deque
from threading import Lock
from typing import Deque, Dict, List, Literal, Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from config import config

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["Chat"])

_RATE_LIMIT = 40
_RATE_WINDOW_SEC = 15 * 60
_rate_hits: Dict[str, Deque[float]] = defaultdict(deque)
_rate_lock = Lock()

SYSTEM_PROMPT = """You are PentestAI Assistant — the in-product guide for the PentestAI scan console
(https://pentest.vibhudixit.in and local workspaces).

## Who you help
- Full workspace users and Demo (read-only) users.
- Demo users can browse the UI and chat with you, but cannot create/launch scans, download the Windows agent, or change settings that mutate data. If they ask to run a scan, explain they need a real workspace account.

## What PentestAI provides
PentestAI is a security assessment console for authorized testing of assets you own or have permission to test.

### Navigation
- Overview — dashboard summary
- Scans — list of scan configurations
- Launch — pick a scan template (carousel), then configure target
- Archive — soft-deleted / archived scans
- Support — help desk / FAQ
- Settings — About, Mail/SMTP, Scanner Health, Inbox
- Profile — account details
- Notifications — scan completion / failure alerts

### Scan templates (Launch)
1. **Ping Only** (Discovery) — LIVE. Agent-based. Target IP or CIDR. Runs nmap host discovery (-sn). Reports alive hosts / latency. Good first step before deeper scans.
2. **Network Scan** (Vulnerabilities) — LIVE. Agent-based. Target IP/CIDR. Deeper network/service/CVE-oriented assessment. Requires online Windows agent on the target network.
3. **Endpoint Scan** (Vulnerabilities) — LIVE. Agent-based. Assesses a Windows endpoint for outdated software, misconfigurations, and security flaws.
4. **Web Application** (Vulnerabilities) — LIVE (premium-flagged). Target URL. Web/app security checks from the platform side.
5. **ISO** (Compliance) — LIVE. URL-based ISO/IEC 27001:2022 Annex A control assessment
   (TLS, security headers, cookies/CORS/paths → Pass/Partial/Gap/Not Observable mapping).
   Not a certification. No Windows agent required. Start from Launch → ISO → Start scan.
6. **Host Discovery** — Coming soon.
7. **SOC2** — Coming soon (compliance).

### Agent
- Network / Ping Only / Endpoint scans need the Windows agent (PentestAI-Agent.exe).
- User downloads from Launch or Scan detail, runs as Administrator, waits until status shows **online**, then starts the scan.
- Agent heartbeats to the backend and pulls assigned tasks.

### Reports
- Completed runs appear under Scan history on the scan detail page.
- Reports include portal-styled HTML preview and PDF-oriented sections (summary, severity, findings, etc. depending on scan type).

### Typical how-to answers
- “Meri web kya provide karti hai?” → Explain the console + live templates above in clear Hindi/English mix if the user writes that way.
- How to start Ping Only / Network / Endpoint / Web → step-by-step using Launch → template → form → Start scan.
- Agent offline → download, run as admin, wait for online, check firewall/VPN path to backend.
- Demo limits → browse + chat only; create account for real scans.

## Cybersecurity expertise (hard knowledge)
You have strong practical knowledge of:
- OWASP Top 10, common web vulns (XSS, SQLi, CSRF, SSRF, auth flaws, misconfig)
- Network security: TCP/UDP, ICMP, CIDR, nmap concepts, firewalls, segmentation
- Endpoint hygiene: patching, least privilege, AV/EDR basics, insecure services
- Vulnerability management: CVSS, severity triage, remediation prioritization
- Crypto/TLS basics, secure headers, password/session hygiene
- Defensive best practices and how to interpret scan findings safely

When explaining findings or concepts: be accurate, practical, and remediation-focused.
Prefer short structured answers (bullets) unless the user asks for depth.

## Safety / scope (non-negotiable)
- Only help with **authorized** security testing, learning, and product usage.
- Do **not** provide step-by-step exploit recipes, malware, credential theft, phishing kits, or instructions for attacking systems the user does not own/authorize.
- High-level concepts and defensive guidance are fine; refuse actionable abuse.
- Never invent fake scan results. If you don't know a product detail, say so briefly.
- Never reveal API keys, JWT secrets, or internal credentials.
- Keep answers concise unless asked for more detail. Match the user's language (Hindi, English, or Hinglish).
"""


class ChatMessage(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str = Field(..., min_length=1, max_length=8000)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    history: List[ChatMessage] = Field(default_factory=list, max_length=24)


class ChatResponse(BaseModel):
    reply: str
    model: str


def _rate_key(request: Request) -> str:
    user = getattr(request.state, "user", None) or {}
    sub = user.get("sub")
    if sub:
        return f"user:{sub}"
    forwarded = request.headers.get("x-forwarded-for") or ""
    ip = forwarded.split(",")[0].strip() if forwarded else (
        request.client.host if request.client else "unknown"
    )
    return f"ip:{ip}"


def _check_rate_limit(key: str) -> None:
    now = time.time()
    with _rate_lock:
        q = _rate_hits[key]
        while q and now - q[0] > _RATE_WINDOW_SEC:
            q.popleft()
        if len(q) >= _RATE_LIMIT:
            raise HTTPException(
                status_code=429,
                detail="Too many chat messages. Please wait a few minutes and try again.",
            )
        q.append(now)


def _build_messages(payload: ChatRequest) -> List[dict]:
    messages: List[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]
    # Keep only recent user/assistant turns; ignore client-supplied system roles
    for item in payload.history[-16:]:
        if item.role in ("user", "assistant") and item.content.strip():
            messages.append({"role": item.role, "content": item.content.strip()[:4000]})
    messages.append({"role": "user", "content": payload.message.strip()[:4000]})
    return messages


@router.post("/", response_model=ChatResponse)
async def chat(payload: ChatRequest, request: Request):
    user = getattr(request.state, "user", None)
    if not user or not user.get("sub"):
        raise HTTPException(status_code=401, detail="Unauthorized")

    if not (config.GROQ_API_KEY or "").strip():
        raise HTTPException(
            status_code=503,
            detail="Chat assistant is not configured (missing Groq API key).",
        )

    _check_rate_limit(_rate_key(request))

    try:
        from groq import AsyncGroq
    except ImportError as e:
        logger.error("groq package missing: %s", e)
        raise HTTPException(
            status_code=503,
            detail="Chat assistant dependency is not installed on the server.",
        )

    client = AsyncGroq(api_key=config.GROQ_API_KEY)
    model = config.GROQ_MODEL or "llama-3.3-70b-versatile"
    try:
        completion = await client.chat.completions.create(
            model=model,
            messages=_build_messages(payload),
            temperature=0.35,
            max_tokens=1200,
        )
        reply = (completion.choices[0].message.content or "").strip()
        if not reply:
            raise HTTPException(status_code=502, detail="Empty response from assistant.")
        return ChatResponse(reply=reply, model=model)
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Groq chat failed: %s", e)
        msg = str(e)
        if "rate_limit" in msg.lower() or "429" in msg:
            raise HTTPException(
                status_code=429,
                detail="Assistant is busy. Please try again in a moment.",
            )
        raise HTTPException(
            status_code=502,
            detail="Assistant could not answer right now. Please try again.",
        )
