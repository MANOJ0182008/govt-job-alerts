import os, json, time, hashlib, re
from pathlib import Path
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from eligibility import assess

BASE = Path(__file__).resolve().parent
load_dotenv(BASE / ".env")
STATE_FILE = BASE / "state.json"
PROFILE_FILE = BASE / "profile.json"
SOURCES_FILE = BASE / "sources.json"

KEYWORDS = [
    "recruitment", "vacancy", "notification", "advertisement", "apply online",
    "admit card", "apprentice", "constable", "clerk", "assistant", "stenographer",
    "technician", "group c", "group d", "12th pass", "10th pass", "internship",
    "trainee", "entry level", "job opening", "career"
]

def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default

def save_json(path, data):
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")

def telegram_send(message):
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id or "PASTE_" in token or "PASTE_" in chat_id:
        print("Telegram is not configured. Alert printed in terminal instead.")
        print(message)
        return
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        r = requests.post(url, data={"chat_id": chat_id, "text": message, "disable_web_page_preview": True}, timeout=20)
        r.raise_for_status()
    except Exception as e:
        print("Telegram send failed:", e)

def extract_items(html, source):
    soup = BeautifulSoup(html, "html.parser")
    items = []
    # Extract visible page text snippets and links. Keep this deliberately broad;
    # official sites often have different layouts and some need custom parsers.
    for a in soup.find_all("a", href=True):
        title = " ".join(a.get_text(" ", strip=True).split())
        if len(title) < 8:
            continue
        context = a.parent.get_text(" ", strip=True) if a.parent else title
        context = " ".join(context.split())[:500]
        combined = (title + " " + context).lower()
        if any(k in combined for k in KEYWORDS):
            href = a["href"]
            from urllib.parse import urljoin
            items.append({
                "title": title[:180],
                "snippet": context,
                "url": urljoin(source["url"], href),
                "region": source.get("region", "Unknown"),
                "source": source["name"]
            })
    # De-duplicate URLs on each scan.
    unique = {}
    for item in items:
        unique[item["url"]] = item
    return list(unique.values())[:40]

def run_once():
    profile = load_json(PROFILE_FILE, {})
    sources = load_json(SOURCES_FILE, [])
    state = load_json(STATE_FILE, {"seen": []})
    seen = set(state.get("seen", []))
    newly_seen = []

    headers = {"User-Agent": "Mozilla/5.0 (compatible; JobAlertResearchBot/1.0; +respectful monitoring)"}
    for source in sources:
        try:
            response = requests.get(source["url"], headers=headers, timeout=25)
            response.raise_for_status()
            items = extract_items(response.text, source)
            for item in items:
                key = hashlib.sha256(item["url"].encode("utf-8")).hexdigest()
                if key in seen:
                    continue
                seen.add(key)
                newly_seen.append((item, assess(item, profile)))
            print(f"Checked {source['name']}: found {len(items)} candidate links.")
        except Exception as e:
            print(f"Could not check {source.get('name', source.get('url'))}: {e}")

    # Keep state bounded.
    state["seen"] = list(seen)[-10000:]
    save_json(STATE_FILE, state)

    for item, result in newly_seen:
        region = item.get("region", "Unknown")
        priority = next((p["priority"] for p in profile.get("preferred_regions", []) if p["name"].lower() in region.lower() or region.lower() in p["name"].lower()), 9)
        msg = (
            f"JOB LEAD — {result['status']}\n"
            f"Priority: {priority} | Region: {region}\n"
            f"Post/link: {item['title']}\n"
            f"Source: {item['source']}\n"
            f"URL: {item['url']}\n"
        )
        if result["reasons"]:
            msg += "\nPossible matches:\n- " + "\n- ".join(result["reasons"])
        if result["blockers"]:
            msg += "\nPossible blockers:\n- " + "\n- ".join(result["blockers"])
        if result["unknown"]:
            msg += "\nPlease verify:\n- " + "\n- ".join(result["unknown"])
        msg += "\n\nThis is an automated screening lead, not a confirmed eligibility decision. Read the official notification."
        telegram_send(msg)

if __name__ == "__main__":
    interval = max(10, int(os.getenv("CHECK_INTERVAL_MINUTES", "30"))) * 60
    print("Job alert monitor started. Press Ctrl+C to stop.")
    while True:
        run_once()
        time.sleep(interval)
