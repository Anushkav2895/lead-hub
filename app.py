from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI(title="Lead Hub")


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    """Show a start page to confirm that the app is running."""
    return "<h1>Lead Hub</h1><p>The app is running.</p>"


@app.get("/health")
def health() -> dict[str, str]:
    """Report that the service is up."""
    return {"status": "ok"}
