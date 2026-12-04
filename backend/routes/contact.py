import logging
import secrets
import time
from collections import defaultdict, deque
from threading import Lock
from typing import Deque, Dict

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models.contact_enquiry import (
    ContactEnquiry,
    ContactSubmitRequest,
    ContactSubmitResponse,
)
from models.base import get_ist_time
from utils.email_service import (
    build_admin_notification_email,
    build_customer_confirmation_email,
    get_contact_receiver,
    send_email,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/contact", tags=["Contact"])

# Simple in-memory rate limit: max N submissions per IP per window
_RATE_LIMIT = 5
_RATE_WINDOW_SEC = 15 * 60
_rate_hits: Dict[str, Deque[float]] = defaultdict(deque)
_rate_lock = Lock()


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for") or request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()[:64]
    if request.client and request.client.host:
        return request.client.host[:64]
    return "unknown"


def _check_rate_limit(ip: str) -> None:
    now = time.time()
    with _rate_lock:
        q = _rate_hits[ip]
        while q and now - q[0] > _RATE_WINDOW_SEC:
            q.popleft()
        if len(q) >= _RATE_LIMIT:
            raise HTTPException(
                status_code=429,
                detail="Too many enquiries from this network. Please try again later.",
            )
        q.append(now)


def _make_reference() -> str:
    stamp = get_ist_time().strftime("%y%m%d")
    return f"PA-{stamp}-{secrets.token_hex(3).upper()}"


@router.post("/submit", response_model=ContactSubmitResponse, status_code=201)
async def submit_contact(
    payload: ContactSubmitRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    # Honeypot — bots fill hidden fields; humans leave empty
    if (payload.hp_trap or "").strip():
        logger.info("Contact honeypot tripped from %s", _client_ip(request))
        # Fake success to avoid tipping off bots (no emails, no DB write)
        return ContactSubmitResponse(
            success=True,
            message="Your request has been received successfully!",
            enquiry_id=None,
            reference=None,
            admin_notified=False,
            customer_notified=False,
        )

    ip = _client_ip(request)
    _check_rate_limit(ip)

    reference = _make_reference()
    now = get_ist_time()
    enquiry = ContactEnquiry(
        full_name=payload.full_name,
        email=str(payload.email).lower().strip(),
        service=payload.service,
        phone=payload.phone,
        message=payload.message,
        reference_code=reference,
        source_ip=ip,
        user_agent=(request.headers.get("user-agent") or "")[:512] or None,
        admin_email_sent=False,
        customer_email_sent=False,
        created_at=now,
    )

    try:
        db.add(enquiry)
        await db.commit()
        await db.refresh(enquiry)
    except Exception:
        await db.rollback()
        logger.exception("Failed to persist contact enquiry")
        raise HTTPException(
            status_code=500,
            detail="We could not save your enquiry right now. Please try again shortly.",
        )

    admin_ok = False
    customer_ok = False
    admin_error = None
    customer_error = None

    try:
        subject, plain, html_body = build_admin_notification_email(
            full_name=enquiry.full_name,
            email=enquiry.email,
            phone=enquiry.phone,
            service=enquiry.service,
            message=enquiry.message,
            reference=enquiry.reference_code,
            submitted_at=enquiry.created_at,
        )
        send_email(
            to_email=get_contact_receiver(),
            subject=subject,
            plain_text=plain,
            html_body=html_body,
            reply_to=enquiry.email,
        )
        admin_ok = True
        enquiry.admin_email_sent = True
    except Exception as exc:
        admin_error = str(exc)
        logger.error("Admin enquiry email failed for %s: %s", enquiry.reference_code, exc)

    try:
        subject, plain, html_body = build_customer_confirmation_email(
            full_name=enquiry.full_name,
            service=enquiry.service,
            reference=enquiry.reference_code,
        )
        send_email(
            to_email=enquiry.email,
            subject=subject,
            plain_text=plain,
            html_body=html_body,
            reply_to=get_contact_receiver(),
        )
        customer_ok = True
        enquiry.customer_email_sent = True
    except Exception as exc:
        customer_error = str(exc)
        logger.error(
            "Customer confirmation email failed for %s: %s", enquiry.reference_code, exc
        )

    try:
        await db.commit()
    except Exception:
        await db.rollback()
        logger.exception("Failed to update enquiry email flags for %s", enquiry.reference_code)

    if admin_ok and customer_ok:
        message = (
            "Your request has been received successfully! "
            "The PentestAI team will contact you soon. "
            "A confirmation email has been sent to your inbox."
        )
    elif admin_ok and not customer_ok:
        message = (
            "Your request has been received successfully and our team has been notified. "
            "A confirmation email could not be delivered right now — we will still follow up with you."
        )
    elif not admin_ok and customer_ok:
        message = (
            "Your request has been received successfully! "
            "A confirmation email was sent. Our team will review your enquiry shortly."
        )
    else:
        # Enquiry is stored even if both emails failed
        message = (
            "Your request has been saved successfully (reference "
            f"{enquiry.reference_code}). "
            "Email delivery is temporarily delayed — the PentestAI team will still follow up."
        )
        if admin_error or customer_error:
            logger.warning(
                "Contact %s stored with email issues admin=%s customer=%s",
                enquiry.reference_code,
                bool(admin_error),
                bool(customer_error),
            )

    return ContactSubmitResponse(
        success=True,
        message=message,
        enquiry_id=str(enquiry.id),
        reference=enquiry.reference_code,
        admin_notified=admin_ok,
        customer_notified=customer_ok,
    )
