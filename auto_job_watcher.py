import os
import re
import json
import requests
from bs4 import BeautifulSoup
from datetime import datetime, date

# --- YOUR PROFILE (Auto-updates every day!) ---
DOB = date(2008, 1, 18)             # Your Date of Birth: 18/01/2008
GRADUATION_DATE = date(2028, 6, 1)  # When your degree likely completes

# --- TELEGRAM SECRETS ---
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "").strip()
SEEN_FILE = "seen_jobs.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9"
}

def get_live_age(dob, ref_date=None):
    if ref_date is None:
        ref_date = date.today()
    years = ref_date.year - dob.year - ((ref_date.month, ref_date.day) < (dob.month, dob.day))
    months = ref_date.month - dob.month - (ref_date.day < dob.day)
    if months < 0:
        months += 12
    return years, months

def is_graduate_yet():
    return date.today() >= GRADUATION_DATE

def load_seen_jobs():
    if os.path.exists(SEEN_FILE):
        try:
            with open(SEEN_FILE, "r") as f:
                return set(json.load(f))
        except Exception:
            return set()
    return set()

def save_seen_jobs(seen_set):
    with open(SEEN_FILE, "w") as f:
        json.dump(list(seen_set)[-500:], f, indent=2)

def clean_text(text):
    return re.sub(r"\s+", " ", text).strip()

def infer_job_role(title):
    t = title.lower()
    roles = {
        "constable": "Police / Paramilitary Constable (Uniformed Force)",
        "sub inspector": "Sub-Inspector (SI) — Officer Role",
        " si ": "Sub-Inspector (SI) — Officer Role",
        "chsl": "LDC / JSA / Postal Assistant / DEO (Central Govt Office)",
        "mts": "Multi-Tasking Staff (Central Govt Office Support)",
        "ntpc": "Railway Ticket Clerk / Junior Clerk / Accounts Clerk",
        "group d": "Railway Track Maintainer / Helper / Assistant",
        "gds": "Gramin Dak Sevak (India Post Branch Postmaster / ABPM)",
        "nda": "Commissioned Officer in Indian Army / Navy / Air Force",
        "agniveer": "Agniveer Soldier / Sailor / Airman (Defence Forces)",
        "clerk": "Clerical / Administrative Assistant (Govt Office)",
        "junior assistant": "Junior Assistant / Office Clerk (State Dept.)",
        "stenographer": "Stenographer Grade C/D (Ministries & Courts)",
        "apprentice": "Paid Technical / Trade Apprentice (PSU / Railways)",
        "fireman": "Fireman / Fire Safety Staff",
        "forest guard": "Forest Guard (State Forest Department)",
        "patwari": "Patwari / Lekhpal (Land Revenue Department)",
        "lekhpal": "Lekhpal (Land Revenue Department)",
        "driver": "Government Vehicle Driver",
        "cgl": "Inspector / Assistant Section Officer / Auditor (Central Govt)",
        "po ": "Bank Probationary Officer (Managerial Track)",
    }
    for key, role in roles.items():
        if key in t:
            return role
    return "See Post / Vacancy Details inside official notification"

def extract_age_range(text):
    min_age = re.search(r"Minimum Age\s*[:\-]?\s*(\d{2})\s*Years?", text, re.I)
    max_age = re.search(r"Maximum Age\s*[:\-]?\s*(\d{2}(?:\s*-\s*\d{2})?)\s*Years?", text, re.I)
    if min_age and max_age:
        return min_age.group(1), max_age.group(1), f"{min_age.group(1)} – {max_age.group(1)} Years"
    elif max_age:
        return None, max_age.group(1), f"Up to {max_age.group(1)} Years"
    elif min_age:
        return min_age.group(1), None, f"Minimum {min_age.group(1)} Years"
    return None, None, "Check official notification"

def check_age_eligibility(min_str, max_str, user_age_years):
    try:
        min_v = int(min_str) if min_str else 18
        max_nums = re.findall(r"\d+", max_str) if max_str else []
        max_v = int(max_nums[-1]) if max_nums else 99
        if min_v <= user_age_years <= max_v:
            return f"Eligible ✅ (Your age: {user_age_years} yrs)"
        elif user_age_years < min_v:
            return f"Too young yet ⏳ (Min: {min_v}, You: {user_age_years})"
        else:
            return f"Above upper limit ❌ (Max: {max_v}, You: {user_age_years})"
    except Exception:
        return f"Your age: {user_age_years} yrs (Verify cutoff date)"

def fetch_sarkari_details(url):
    details = {
        "open_date": "Not listed",
        "close_date": "Not listed",
        "fee": "Not listed",
        "age_text": "Check notification",
        "min_age": None,
        "max_age": None,
        "total_posts": "See notification",
        "eligibility": "Check notification"
    }
    try:
        r = requests.get(url, headers=HEADERS, timeout=20)
        soup = BeautifulSoup(r.text, "html.parser")
        full_text = clean_text(soup.get_text(" "))

        m_open = re.search(r"Application Begin\s*[:\-]?\s*([0-9]{2}/[0-9]{2}/[0-9]{4})", full_text, re.I)
        if m_open:
            details["open_date"] = m_open.group(1)

        m_close = re.search(r"Last Date for Apply Online\s*[:\-]?\s*([0-9]{2}/[0-9]{2}/[0-9]{4}(?:\s*upto\s*[0-9:]+\s*[AP]M)?)", full_text, re.I)
        if m_close:
            details["close_date"] = m_close.group(1)

        m_post = re.search(r"Total\s*[:\-]?\s*(\d{1,6})\s*Post", full_text, re.I)
        if m_post:
            details["total_posts"] = f"{m_post.group(1)} Posts"

        min_a, max_a, age_t = extract_age_range(full_text)
        details["min_age"], details["max_age"], details["age_text"] = min_a, max_a, age_t

        fee_lines = []
        for li in soup.find_all("li"):
            t = clean_text(li.get_text(" "))
            if any(k in t.lower() for k in ["general / obc", "sc / st", "all category", "gen / obc", "application fee"]) and len(t) < 90:
                if "₹" in t or "/-" in t or "0/-" in t or "nil" in t.lower() or "free" in t.lower():
                    fee_lines.append(t)
        if fee_lines:
            details["fee"] = " | ".join(list(dict.fromkeys(fee_lines))[:3])

        elig_lines = []
        for li in soup.find_all("li"):
            t = clean_text(li.get_text(" "))
            tl = t.lower()
            if any(k in tl for k in ["10+2", "intermediate", "12th", "class 10", "high school", "bachelor", "degree", "diploma", "iti"]) and 15 < len(t) < 160:
                elig_lines.append(t)
        if elig_lines:
            details["eligibility"] = elig_lines[0]
    except Exception as e:
        print(f"Detail scrape skipped for {url}: {e}")
    return details

def is_qualified_for_user(title, eligibility_text, graduated):
    combined = (title + " " + eligibility_text).lower()
    if graduated:
        pg_only = ["mbbs", "md ", "ms ", "m.tech", "llb", "phd", "professor", "medical officer"]
        return not any(b in combined for b in pg_only)
    else:
        degree_only = [
            "po ", "probationary", "cgl", "pcs", "ias", "ips", "upsc cse", "b.tech", "btech",
            "mba", "mbbs", "b.ed", "bed", "llb", "pg ", "master", "professor", "lecturer",
            "scientist", "specialist officer", "medical officer", "trainee engineer",
            "graduate", "bachelor degree", "bachelor's"
        ]
        if any(b in title.lower() for b in degree_only):
            return False
        include = [
            "12th", "10+2", "inter", "intermediate", "10th", "matric", "chsl", "mts", "gd",
            "constable", "group d", "group c", "ntpc", "gds", "post office", "nda", "agniveer",
            "airforce", "navy", "army", "stenographer", "clerk", "junior assistant", "pet",
            "apprentice", "fireman", "tradesman", "driver", "forest guard", "patwari",
            "lekhpal", "deo", "ldc", "ssc", "rrb", "rrc", "upsssc", "up police", "bsf",
            "cisf", "crpf", "itbp", "ssb", "anganwadi"
        ]
        return any(g in combined for g in include)

def send_telegram_alert(text):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("ERROR: TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID is EMPTY!")
        return False

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    try:
        r = requests.post(url, json=payload, timeout=15)
        print(f"Telegram API status: {r.status_code}")
        return r.status_code == 200
    except Exception as e:
        print(f"Telegram request failed: {e}")
        return False

def fetch_sarkari_result():
    jobs = []
    try:
        res = requests.get("https://www.sarkariresult.com/latestjob/", headers=HEADERS, timeout=20)
        soup = BeautifulSoup(res.text, "html.parser")
        for a in soup.find_all("a", href=True):
            title = clean_text(a.get_text(" "))
            link = a["href"]
            if len(title) > 15 and "online form" in title.lower() and link.startswith("http"):
                jobs.append((title, link, "Sarkari Result"))
    except Exception as e:
        print(f"Error scraping Sarkari Result: {e}")
    return jobs

def main():
    years, months = get_live_age(DOB)
    graduated = is_graduate_yet()
    edu_label = "Graduate" if graduated else "12th Pass (Undergraduate Pursuing)"

    print(f"Live Age: {years} yrs {months} mos | Mode: {edu_label}")
    seen = load_seen_jobs()

    first_run = not os.path.exists(SEEN_FILE)
    if first_run:
        welcome = (
            "<b>🤖 Govt Job Alert Bot Connected & Ready!</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            f"<b>🎂 Your Live Age:</b> {years} years, {months} months\n"
            f"<b>🎓 Active Filter:</b> {edu_label}\n"
            f"<b>🔄 Auto-Upgrade to Graduate:</b> {GRADUATION_DATE.strftime('%d %b %Y')}\n"
            "━━━━━━━━━━━━━━━━━━\n"
            "<i>Every new alert will include form dates, age limit, fee, vacancies, eligibility, and job role.</i>"
        )
        send_telegram_alert(welcome)

    all_jobs = fetch_sarkari_result()
    print(f"Total job links found: {len(all_jobs)}")

    new_matches = 0
    for title, link, source in all_jobs:
        if link not in seen:
            seen.add(link)
            if not is_qualified_for_user(title, "", graduated):
                continue

            d = fetch_sarkari_details(link)
            if not is_qualified_for_user(title, d["eligibility"], graduated):
                continue

            age_status = check_age_eligibility(d["min_age"], d["max_age"], years)
            role = infer_job_role(title)

            msg = (
                f"<b>🏛 NEW GOVERNMENT JOB NOTIFICATION</b>\n"
                f"<b>{title}</b>\n"
                f"━━━━━━━━━━━━━━━━━━\n"
                f"<b>🗓 Form Opening Date:</b> {d['open_date']}\n"
                f"<b>⏳ Form Closing Date:</b> {d['close_date']}\n"
                f"<b>🎂 Age Limit:</b> {d['age_text']}\n"
                f"<b>🔎 Age Check:</b> {age_status}\n"
                f"<b>💳 Application Fee:</b> {d['fee']}\n"
                f"<b>👥 Total Vacancies:</b> {d['total_posts']}\n"
                f"<b>🎓 Eligibility:</b> {d['eligibility']}\n"
                f"<b>💼 Job After Clearing:</b> {role}\n"
                f"━━━━━━━━━━━━━━━━━━\n"
                f"🔗 <a href='{link}'>View Official Details & Apply</a>\n"
                f"<i>Source: {source} | {datetime.now().strftime('%d %b %Y, %I:%M %p')}</i>"
            )
            if send_telegram_alert(msg):
                new_matches += 1
                if new_matches >= 6:
                    break

    save_seen_jobs(seen)
    print(f"Scan complete. Professional alerts sent: {new_matches}")

if __name__ == "__main__":
    main()
