def page(title: str, body: str) -> str:
    """Wrap page content in the shared layout."""
    return (f"<!doctype html><meta name='viewport' content='width=device-width'>"
            f"<title>{title}</title><body style='font-family:sans-serif;"
            f"max-width:900px;margin:auto;padding:16px'>"
            f"<a href='/'>New lead</a> | <a href='/leads'>All leads</a> | "
            f"<a href='/board'>Board</a> | <a href='/drafts'>Drafts</a> | "
            f"<a href='/outbox'>Sent</a><h1>{title}</h1>{body}")


def log_step(conn, lead_id: int, name: str, text: str, output: str,
             duration: float = 0) -> None:
    """Add one entry to a lead's run log."""
    conn.execute(
        "INSERT INTO steps (lead_id, name, input, output, duration_ms) "
        "VALUES (%s, %s, %s, %s, %s)",
        (lead_id, name, text, output, duration))
