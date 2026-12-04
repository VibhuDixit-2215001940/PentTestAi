"""
SMTP email delivery for PentestAI contact enquiries.

Uses stdlib smtplib — no extra dependency. Credentials come from environment
variables (never hardcoded).
"""

from __future__ import annotations

import html
import logging
import os
import re
import smtplib
import ssl
from dataclasses import dataclass
from datetime import datetime
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr, parseaddr
from pathlib import Path
from typing import Dict, Optional, Tuple

from config import config

logger = logging.getLogger(__name__)

_STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
# Prefer compact email mark; fall back to full logo PNG.
_LOGO_FILE = (
    _STATIC_DIR / "pentestai-logo-email.png"
    if (_STATIC_DIR / "pentestai-logo-email.png").is_file()
    else _STATIC_DIR / "pentestai-logo.png"
)
_BANNER_FILE = _STATIC_DIR / "email-banner.png"


@dataclass
class SmtpSettings:
    host: str
    port: int
    username: Optional[str]
    password: Optional[str]
    from_email: str
    from_name: str
    use_ssl: bool
    use_starttls: bool


def _env(name: str, default: str = "") -> str:
    return (os.getenv(name) or default).strip()


def get_smtp_settings() -> SmtpSettings:
    host = _env("SMTP_HOST")
    port = int(_env("SMTP_PORT", "587") or "587")
    username = _env("SMTP_USER") or None
    # Gmail App Passwords are often copied with spaces — strip them for login.
    raw_password = _env("SMTP_PASSWORD") or ""
    password = raw_password.replace(" ", "") or None
    from_email = _env("SMTP_FROM_EMAIL", "vibhudixit88@gmail.com")
    from_name = _env("SMTP_FROM_NAME", "PentestAI")
    encryption = _env("SMTP_ENCRYPTION", "starttls").lower()  # ssl | starttls | none

    if not host:
        raise RuntimeError(
            "SMTP is not configured. Set SMTP_HOST, SMTP_PORT, SMTP_USER, "
            "SMTP_PASSWORD, and SMTP_FROM_EMAIL in the backend environment."
        )

    return SmtpSettings(
        host=host,
        port=port,
        username=username,
        password=password,
        from_email=from_email,
        from_name=from_name,
        use_ssl=encryption == "ssl" or port == 465,
        use_starttls=encryption in ("starttls", "tls") or (port == 587 and encryption != "none"),
    )


def get_contact_receiver() -> str:
    return _env("CONTACT_RECEIVER_EMAIL", "vibhudixit88@gmail.com")


def _safe_header_value(value: str) -> str:
    """Strip CR/LF to prevent header injection."""
    return re.sub(r"[\r\n]+", " ", (value or "")).strip()


def _site_url() -> str:
    return (config.INTERFACE_URL or "https://vibhudixit.in").rstrip("/")


def _public_asset_url(filename: str) -> str:
    """HTTP fallback if a client ignores CID images (BACKEND_URL must be public)."""
    base = (config.BACKEND_URL or "").rstrip("/")
    return f"{base}/static/{filename}"


def _escape(value: str) -> str:
    return html.escape(value or "", quote=True)


def _cid_refs() -> Dict[str, str]:
    """
    Content-IDs used in HTML as cid:... (no angle brackets in HTML).
    MIME headers must use <id> form — see _build_message().
    """
    return {
        "logo": "pentestai-logo",
        "banner": "pentestai-banner",
    }


def build_admin_notification_email(
    *,
    full_name: str,
    email: str,
    phone: Optional[str],
    service: str,
    message: str,
    reference: str,
    submitted_at: datetime,
) -> Tuple[str, str, str]:
    subject = f"[PentestAI] New Customer Enquiry – {service}"
    when = submitted_at.strftime("%d %b %Y, %H:%M IST")
    phone_display = phone or "Not provided"
    cids = _cid_refs()
    logo_src = f"cid:{cids['logo']}"
    banner_src = f"cid:{cids['banner']}"

    plain = (
        f"New PentestAI customer enquiry\n\n"
        f"Reference: {reference}\n"
        f"Submitted: {when}\n\n"
        f"Name: {full_name}\n"
        f"Email: {email}\n"
        f"Phone: {phone_display}\n"
        f"Service: {service}\n\n"
        f"Message:\n{message}\n\n"
        f"Reply directly to the customer at {email}.\n"
    )

    html_body = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#07090f;font-family:Segoe UI,Roboto,Helvetica,Arial,sans-serif;color:#e8eef5;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#07090f;padding:28px 12px;">
    <tr><td align="center">
      <table role="presentation" width="100%" style="max-width:620px;background:#0d121c;border:1px solid #1c2433;border-radius:18px;overflow:hidden;">
        <tr>
          <td style="padding:0;line-height:0;font-size:0;">
            <img src="{_escape(banner_src)}" alt="Smarter Security Starts Here" width="620" style="display:block;width:100%;max-width:620px;height:auto;border:0;">
          </td>
        </tr>
        <tr>
          <td style="padding:22px 28px;background:linear-gradient(135deg,#0b0f18 0%,#121a2a 60%,#152033 100%);border-bottom:1px solid #1c2433;">
            <table width="100%"><tr>
              <td style="vertical-align:middle;">
                <img src="{_escape(logo_src)}" width="40" height="40" alt="PentestAI" style="display:block;border-radius:10px;border:0;">
              </td>
              <td style="padding-left:12px;vertical-align:middle;">
                <div style="font-size:18px;font-weight:700;letter-spacing:0.02em;color:#f4f7fb;">PentestAI</div>
                <div style="font-size:12px;color:#8b97a8;margin-top:2px;">New customer enquiry</div>
              </td>
              <td align="right" style="vertical-align:middle;">
                <span style="display:inline-block;padding:6px 12px;border-radius:999px;background:rgba(123,196,154,0.12);color:#7BC49A;font-size:11px;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;">Enquiry</span>
              </td>
            </tr></table>
          </td>
        </tr>
        <tr>
          <td style="padding:28px;">
            <p style="margin:0 0 18px;font-size:15px;line-height:1.55;color:#c5cedb;">
              A new enquiry was submitted through the PentestAI Support page.
            </p>
            <table role="presentation" width="100%" style="background:#111827;border:1px solid #243044;border-radius:14px;border-left:4px solid #7BC49A;">
              <tr><td style="padding:18px 20px;">
                <table width="100%" style="font-size:14px;line-height:1.7;color:#d7dee8;">
                  <tr><td style="color:#8b97a8;width:120px;">Name</td><td style="font-weight:600;color:#f4f7fb;">{_escape(full_name)}</td></tr>
                  <tr><td style="color:#8b97a8;">Email</td><td><a href="mailto:{_escape(email)}" style="color:#7BC49A;text-decoration:none;">{_escape(email)}</a></td></tr>
                  <tr><td style="color:#8b97a8;">Phone</td><td>{_escape(phone_display)}</td></tr>
                  <tr><td style="color:#8b97a8;">Service</td><td style="color:#c4b5fd;font-weight:600;">{_escape(service)}</td></tr>
                  <tr><td style="color:#8b97a8;">Reference</td><td style="font-family:Consolas,Monaco,monospace;">{_escape(reference)}</td></tr>
                  <tr><td style="color:#8b97a8;">Submitted</td><td>{_escape(when)}</td></tr>
                </table>
              </td></tr>
            </table>
            <div style="margin-top:18px;padding:16px 18px;background:#0f1624;border:1px solid #243044;border-radius:14px;">
              <div style="font-size:11px;letter-spacing:0.1em;text-transform:uppercase;color:#8b97a8;margin-bottom:8px;">Message</div>
              <div style="font-size:14px;line-height:1.65;color:#e8eef5;white-space:pre-wrap;">{_escape(message)}</div>
            </div>
            <div style="margin-top:24px;">
              <a href="mailto:{_escape(email)}?subject={_escape('Re: PentestAI enquiry ' + reference)}"
                 style="display:inline-block;padding:12px 20px;border-radius:999px;background:#7BC49A;color:#07110c;font-weight:700;text-decoration:none;font-size:14px;">
                Reply to customer
              </a>
            </div>
          </td>
        </tr>
        <tr>
          <td style="padding:16px 28px 22px;border-top:1px solid #1c2433;font-size:12px;color:#6b7788;">
            PentestAI · Automated notification · Do not share customer data outside authorized channels.
          </td>
        </tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""
    return subject, plain, html_body


def build_customer_confirmation_email(
    *,
    full_name: str,
    service: str,
    reference: str,
) -> Tuple[str, str, str]:
    subject = "We've received your request – PentestAI"
    cids = _cid_refs()
    logo_src = f"cid:{cids['logo']}"
    banner_src = f"cid:{cids['banner']}"
    site = _site_url()
    first = full_name.split()[0] if full_name else "there"

    plain = (
        f"Hello {full_name},\n\n"
        f"Thank you for reaching out to PentestAI.\n\n"
        f"We have successfully received your enquiry regarding {service}. "
        f"Our team will review the details you shared and follow up as soon as possible "
        f"to discuss your requirements and next steps.\n\n"
        f"Summary of your request:\n"
        f"Name: {full_name}\n"
        f"Service: {service}\n"
        f"Reference: {reference}\n\n"
        f"We appreciate your interest in PentestAI and look forward to connecting with you.\n\n"
        f"Best regards,\n"
        f"PentestAI Team\n"
        f"vibhudixit88@gmail.com\n"
        f"https://vibhudixit.in/\n"
    )

    html_body = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#07090f;font-family:Segoe UI,Roboto,Helvetica,Arial,sans-serif;color:#1a1f27;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#07090f;padding:28px 12px;">
    <tr><td align="center">
      <table role="presentation" width="100%" style="max-width:620px;background:#0d121c;border:1px solid #1c2433;border-radius:18px;overflow:hidden;">
        <tr>
          <td style="padding:0;line-height:0;font-size:0;">
            <img src="{_escape(banner_src)}" alt="Smarter Security Starts Here" width="620" style="display:block;width:100%;max-width:620px;height:auto;border:0;">
          </td>
        </tr>
        <tr>
          <td style="padding:26px 28px 18px;background:radial-gradient(120% 140% at 10% 0%,#1a2740 0%,#0d121c 55%,#0a0e16 100%);">
            <table width="100%"><tr>
              <td>
                <img src="{_escape(logo_src)}" width="44" height="44" alt="PentestAI" style="display:inline-block;border-radius:12px;vertical-align:middle;border:0;">
                <span style="display:inline-block;margin-left:12px;vertical-align:middle;font-size:20px;font-weight:700;color:#f4f7fb;letter-spacing:0.01em;">PentestAI</span>
              </td>
            </tr></table>
            <div style="margin-top:26px;text-align:center;">
              <div style="display:inline-block;width:64px;height:64px;border-radius:999px;background:rgba(123,196,154,0.14);border:1px solid rgba(123,196,154,0.35);line-height:64px;font-size:30px;color:#7BC49A;">✓</div>
              <h1 style="margin:16px 0 8px;font-size:26px;line-height:1.25;color:#f4f7fb;font-weight:700;">We've received your request!</h1>
              <p style="margin:0 auto;max-width:440px;font-size:15px;line-height:1.6;color:#a7b2c3;">
                Hello {_escape(first)} — thank you for contacting PentestAI. Your enquiry is with our team.
              </p>
            </div>
          </td>
        </tr>
        <tr>
          <td style="padding:8px 22px 28px;">
            <table role="presentation" width="100%" style="background:#f7f8fb;border-radius:16px;overflow:hidden;">
              <tr><td style="padding:24px 24px 8px;">
                <p style="margin:0 0 14px;font-size:15px;line-height:1.65;color:#2a3140;">
                  We have successfully received your enquiry regarding
                  <strong style="color:#0f766e;">{_escape(service)}</strong>.
                  Our specialists will review the information you provided and get back to you
                  as soon as possible to discuss requirements and next steps.
                </p>
              </td></tr>
              <tr><td style="padding:8px 24px 24px;">
                <div style="border:1px solid #e2e8f0;border-radius:14px;overflow:hidden;">
                  <div style="padding:12px 16px;background:#eef2ff;border-bottom:1px solid #e2e8f0;font-size:11px;letter-spacing:0.12em;text-transform:uppercase;color:#6366f1;font-weight:700;">
                    Enquiry summary
                  </div>
                  <table width="100%" style="font-size:14px;color:#1f2937;">
                    <tr>
                      <td style="padding:12px 16px;border-bottom:1px solid #eef2f7;width:110px;color:#6b7280;">Name</td>
                      <td style="padding:12px 16px;border-bottom:1px solid #eef2f7;font-weight:600;">{_escape(full_name)}</td>
                    </tr>
                    <tr>
                      <td style="padding:12px 16px;border-bottom:1px solid #eef2f7;color:#6b7280;">Service</td>
                      <td style="padding:12px 16px;border-bottom:1px solid #eef2f7;font-weight:600;">{_escape(service)}</td>
                    </tr>
                    <tr>
                      <td style="padding:12px 16px;color:#6b7280;">Reference</td>
                      <td style="padding:12px 16px;font-family:Consolas,Monaco,monospace;font-weight:600;color:#0f766e;">{_escape(reference)}</td>
                    </tr>
                  </table>
                </div>
                <p style="margin:18px 0 0;font-size:14px;line-height:1.6;color:#4b5563;">
                  We appreciate your interest in PentestAI and look forward to connecting with you.
                </p>
                <p style="margin:18px 0 0;font-size:14px;line-height:1.55;color:#1f2937;">
                  Best regards,<br>
                  <strong>PentestAI Team</strong><br>
                  <a href="mailto:vibhudixit88@gmail.com" style="color:#0f766e;text-decoration:none;">vibhudixit88@gmail.com</a><br>
                  <a href="https://vibhudixit.in/" style="color:#6366f1;text-decoration:none;">https://vibhudixit.in/</a>
                </p>
              </td></tr>
            </table>
          </td>
        </tr>
        <tr>
          <td style="padding:0 28px 22px;text-align:center;font-size:12px;color:#6b7788;">
            <a href="{_escape(site)}" style="color:#8b97a8;text-decoration:none;">Open PentestAI</a>
            &nbsp;·&nbsp; Automated confirmation · Keep your reference for follow-up
          </td>
        </tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""
    return subject, plain, html_body


def _inline_image(path: Path, cid: str, filename: str) -> Optional[MIMEImage]:
    if not path.is_file():
        logger.warning("Email brand asset missing: %s", path)
        return None
    img = MIMEImage(path.read_bytes(), _subtype="png")
    # Angle brackets are required for Gmail/Outlook CID matching.
    img.add_header("Content-ID", f"<{cid}>")
    img.add_header("Content-Disposition", "inline", filename=filename)
    return img


def _build_message(
    *,
    to_email: str,
    subject: str,
    plain_text: str,
    html_body: str,
    from_name: str,
    from_email: str,
    reply_to: Optional[str],
    embed_brand: bool,
) -> MIMEMultipart:
    """
    multipart/related
      multipart/alternative
        text/plain
        text/html
      image/png (logo)
      image/png (banner)
    """
    related = MIMEMultipart("related")
    related["Subject"] = subject
    related["From"] = formataddr((from_name, from_email))
    related["To"] = to_email
    if reply_to:
        related["Reply-To"] = reply_to

    alternative = MIMEMultipart("alternative")
    alternative.attach(MIMEText(plain_text or "", "plain", "utf-8"))
    alternative.attach(MIMEText(html_body or "", "html", "utf-8"))
    related.attach(alternative)

    if embed_brand:
        cids = _cid_refs()
        logo = _inline_image(_LOGO_FILE, cids["logo"], "pentestai-logo.png")
        banner = _inline_image(_BANNER_FILE, cids["banner"], "email-banner.png")
        if logo is not None:
            related.attach(logo)
        if banner is not None:
            related.attach(banner)

    return related


def send_email(
    *,
    to_email: str,
    subject: str,
    plain_text: str,
    html_body: str,
    reply_to: Optional[str] = None,
    embed_brand: bool = True,
) -> None:
    settings = get_smtp_settings()
    to_email = _safe_header_value(to_email)
    subject = _safe_header_value(subject)
    reply_to = _safe_header_value(reply_to) if reply_to else None

    _, parsed_to = parseaddr(to_email)
    if not parsed_to or "@" not in parsed_to:
        raise ValueError("Invalid recipient address")

    msg = _build_message(
        to_email=parsed_to,
        subject=subject,
        plain_text=plain_text,
        html_body=html_body,
        from_name=settings.from_name,
        from_email=settings.from_email,
        reply_to=reply_to,
        embed_brand=embed_brand,
    )

    timeout = int(_env("SMTP_TIMEOUT", "30") or "30")

    if settings.use_ssl:
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(settings.host, settings.port, timeout=timeout, context=context) as server:
            if settings.username and settings.password:
                server.login(settings.username, settings.password)
            server.send_message(msg)
    else:
        with smtplib.SMTP(settings.host, settings.port, timeout=timeout) as server:
            server.ehlo()
            if settings.use_starttls:
                context = ssl.create_default_context()
                server.starttls(context=context)
                server.ehlo()
            if settings.username and settings.password:
                server.login(settings.username, settings.password)
            server.send_message(msg)

    logger.info("Email accepted by SMTP for %s (subject=%s)", parsed_to, subject)
