import os
import smtplib
from email.message import EmailMessage
from html import escape

from fastapi import APIRouter, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

from db import connect
from layout import log_step, page

router = APIRouter()
SUBJECT = "Thank you for your enquiry"


def create_draft(conn, lead_id: int, name: str, service: str) -> None:
    """Queue a first reply for a buyer."""
    topic = "your requirement" if service == "Unknown" else service
    body = (f"Hello {name},\n\nThank you for contacting us about {topic}. "
            "When would be a good time for a short call?\n\nRegards,\nSales team")
    conn.execute("INSERT INTO drafts (lead_id, body) VALUES (%s, %s)",
                 (lead_id, body))
    log_step(conn, lead_id, "reply draft", service, "Waiting for approval.")


def deliver(to: str, body: str) -> None:
    """Send to the mail catcher if one is configured."""
    host = os.getenv("SMTP_HOST")
    if not host:
        return  # The hosted demo keeps sent replies on the Sent page only.
    mail = EmailMessage()
    mail["From"], mail["To"], mail["Subject"] = "sales@example.com", to, SUBJECT
    mail.set_content(body)
    with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "1025")), timeout=10) as smtp:
        smtp.send_message(mail)


@router.get("/drafts", response_class=HTMLResponse)
def list_drafts(failed: bool = False) -> str:
    """Show replies waiting for approval."""
    with connect() as conn:
        drafts = conn.execute(
            "SELECT d.id, d.body, l.name, l.email FROM drafts d "
            "JOIN leads l ON l.id = d.lead_id "
            "WHERE d.status = 'pending' ORDER BY d.id").fetchall()
    items = "".join(
        f"<form method='post' action='/drafts/{d['id']}'>"
        f"<h3>{escape(d['name'])} ({escape(d['email'])})</h3>"
        f"<textarea name='body' rows='8' cols='50' required maxlength='3000'>"
        f"{escape(d['body'])}</textarea><p><button>Approve and send</button></form>"
        for d in drafts)
    error = "<p><b>Sending failed. The draft is kept, so try again.</b>" if failed else ""
    return page("Draft replies", error + (items or "<p>No drafts to approve."))


@router.post("/drafts/{draft_id}")
def approve(draft_id: int, body: str = Form(..., max_length=3000)) -> RedirectResponse:
    """Send an approved reply and set a follow-up date."""
    with connect() as conn:
        draft = conn.execute(
            "SELECT d.lead_id, l.email FROM drafts d JOIN leads l "
            "ON l.id = d.lead_id WHERE d.id = %s AND d.status = 'pending' "
            "FOR UPDATE OF d", (draft_id,)).fetchone()
        if not draft:
            raise HTTPException(404, "Draft not found or already sent.")
        try:
            deliver(draft["email"], body)
        except (OSError, smtplib.SMTPException) as error:
            log_step(conn, draft["lead_id"], "send reply", body, f"Failed: {error}")
            return RedirectResponse("/drafts?failed=1", status_code=303)
        conn.execute(
            "UPDATE drafts SET body = %s, status = 'sent', "
            "follow_up_on = CURRENT_DATE + 3 WHERE id = %s", (body, draft_id))
        log_step(conn, draft["lead_id"], "send reply", body, "Approved and sent.")
    return RedirectResponse("/outbox", status_code=303)


@router.get("/outbox", response_class=HTMLResponse)
def outbox() -> str:
    """Show sent replies and their follow-up dates."""
    with connect() as conn:
        sent = conn.execute(
            "SELECT d.body, d.follow_up_on, d.follow_up_on <= CURRENT_DATE AS due, "
            "l.name FROM drafts d JOIN leads l ON l.id = d.lead_id "
            "WHERE d.status = 'sent' ORDER BY d.follow_up_on").fetchall()
    items = "".join(
        f"<h3>{escape(s['name'])}</h3><p>Follow up on {s['follow_up_on']}"
        f"{' <b>(due now)</b>' if s['due'] else ''}<pre>{escape(s['body'])}</pre>"
        for s in sent)
    return page("Sent replies", items or "<p>No replies sent yet.")
