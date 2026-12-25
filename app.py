from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pathlib import Path
import json

BASE = Path(__file__).resolve().parent
app = FastAPI(title="Government & International Job Alert")

@app.get("/api/profile")
def profile():
    return json.loads((BASE / "profile.json").read_text(encoding="utf-8"))

@app.get("/api/sources")
def sources():
    return json.loads((BASE / "sources.json").read_text(encoding="utf-8"))

@app.get("/", response_class=HTMLResponse)
def home():
    return (BASE / "static" / "index.html").read_text(encoding="utf-8")
