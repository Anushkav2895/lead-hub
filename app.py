import re
import time
from html import escape

from fastapi import FastAPI, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse

from db import connect
from qualify import qualify

app = FastAPI(title="Lead Hub")

STATUSES = ("new", "contacted", "qualified", "proposal", "won", "lost")
CATEGORIES = ("buyer", "spam", "job seeker")


def page(title: str, body: str) -> str:
    """Wrap page content in the shared layout."""
    return (f"<!doctype html><meta name='viewport' content='width=device-width'>"
            f"<title>{title}</title><body style='font-family:sans-serif;"
            f"max-width:900px;margin:auto;padding:16px'>"
            f"<a href='/'>New lead</a> | <a href='/leads'>All leads</a> | "
            f"<a href='/board'>Board</a><h1>{title}</h1>{body}")


def log_step(conn, lead_id: int, name: str, text: str, output: str,
             duration: float = 0) -> None:
    """Add one entry to a lead's run log."""
    conn.execute(
        "INSERT INTO steps (lead_id, name, input, output, duration_ms) "
        "VALUES (%s, %s, %s, %s, %s)",
        (lead_id, name, text, output, duration))


@app.get("/", response_class=HTMLResponse)
def form() -> str:
    """Show the lead intake form."""
    return page("New lead", """<form method='post' action='/leads'>
    <p><input name='name' placeholder='Name' required maxlength='100'>
    <p><input name='email' type='email' placeholder='Email' required>
    <p><input name='phone' placeholder='Phone' maxlength='20'>
    <p><input name='company' placeholder='Company' maxlength='100'>
    <p><textarea name='message' placeholder='What do you need?' required
    maxlength='2000' rows='5' cols='40'></textarea>
    <p><button>Send</button></form>""")


@app.post("/leads")
def create_lead(
    name: str = Form(..., max_length=100),
    email: str = Form(..., max_length=200),
    phone: str = Form("", max_length=20),
    company: str = Form("", max_length=100),
    message: str = Form(..., max_length=2000),
) -> RedirectResponse:
    """Save a lead, or merge it with an existing one, and log the step."""
    email = email.strip().lower()
    phone = re.sub(r"\D", "", phone)[-10:]
    started = time.perf_counter()
    with connect() as conn:
        lead = conn.execute(
            "SELECT id, email FROM leads "
            "WHERE email = %s OR (phone <> '' AND phone = %s)",
            (email, phone)).fetchone()
        if lead:
            matched = "email" if lead["email"] == email else "phone"
            step = "duplicate merge"
            output = (f"Same {matched} ({email}, {phone}). "
                      "Added message to existing lead.")
            conn.execute("UPDATE leads SET message = message || %s WHERE id = %s",
                         ("\n---\n" + message, lead["id"]))
        else:
            result = qualify(company.strip(), phone, message)
            step = "qualification"
            output = (f"{result['category']}, score {result['score']}: "
                      f"{result['reasons']}")
            lead = conn.execute(
                "INSERT INTO leads (name, email, phone, company, message, "
                "category, service, score, reasons) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",
                (name, email, phone, company, message, result["category"],
                 result["service"], result["score"], result["reasons"])).fetchone()
        duration = (time.perf_counter() - started) * 1000
        log_step(conn, lead["id"], step, message, output, duration)
    return RedirectResponse(f"/leads/{lead['id']}", status_code=303)


@app.get("/leads", response_class=HTMLResponse)
def list_leads() -> str:
    """List all leads, best score first."""
    with connect() as conn:
        leads = conn.execute("SELECT * FROM leads ORDER BY score DESC").fetchall()
    rows = "".join(
        f"<li><a href='/leads/{x['id']}'>{escape(x['name'])}</a>: "
        f"{x['category']}, {x['score']}</li>" for x in leads)
    return page("All leads", f"<ul>{rows}</ul>" if rows else "<p>No leads yet.</p>")


@app.get("/leads/{lead_id}", response_class=HTMLResponse)
def show_lead(lead_id: int) -> str:
    """Show one lead with its score and run log."""
    with connect() as conn:
        lead = conn.execute("SELECT * FROM leads WHERE id = %s",
                            (lead_id,)).fetchone()
        steps = conn.execute("SELECT * FROM steps WHERE lead_id = %s ORDER BY id",
                             (lead_id,)).fetchall()
    if not lead:
        raise HTTPException(404, "Lead not found.")
    log = "".join(
        f"<li><b>{s['name']}</b> ({s['duration_ms']:.0f} ms)<br>"
        f"Input: {escape(s['input'])}<br>Output: {escape(s['output'])}</li>"
        for s in steps)
    return page(escape(lead["name"]),
                f"<p>{lead['category']} | {lead['service']} | "
                f"score {lead['score']}<p>{escape(lead['reasons'])}"
                f"<h2>Run log</h2><ol>{log}</ol>")


@app.get("/board", response_class=HTMLResponse)
def board(category: str = "buyer") -> str:
    """Show leads of one category in pipeline columns."""
    with connect() as conn:
        leads = conn.execute(
            "SELECT * FROM leads WHERE category = %s ORDER BY score DESC",
            (category,)).fetchall()
    filters = " | ".join(
        f"<a href='/board?category={c}'>{c}</a>" for c in CATEGORIES)
    columns = ""
    for status in STATUSES:
        cards = ""
        for lead in (x for x in leads if x["status"] == status):
            options = "".join(
                f"<option {'selected' if s == status else ''}>{s}</option>"
                for s in STATUSES)
            cards += (
                f"<p><a href='/leads/{lead['id']}'>{escape(lead['name'])}</a> "
                f"({lead['score']})<form method='post' "
                f"action='/leads/{lead['id']}/status'>"
                f"<select name='status'>{options}</select> "
                f"<button>Move</button></form>")
        columns += (f"<div style='min-width:170px'><h3>{status.title()}</h3>"
                    f"{cards or '<p>No leads.'}</div>")
    return page("Pipeline board", f"<p>{filters}<div style='display:flex;"
                f"gap:16px;overflow-x:auto'>{columns}</div>")


@app.post("/leads/{lead_id}/status")
def move_lead(lead_id: int, status: str = Form(...)) -> RedirectResponse:
    """Move a lead to another pipeline stage and log the change."""
    if status not in STATUSES:
        raise HTTPException(422, "Unknown status.")
    with connect() as conn:
        updated = conn.execute(
            "UPDATE leads SET status = %s WHERE id = %s RETURNING id",
            (status, lead_id)).fetchone()
        if not updated:
            raise HTTPException(404, "Lead not found.")
        log_step(conn, lead_id, "status change", status, "Saved.")
    return RedirectResponse("/board", status_code=303)
