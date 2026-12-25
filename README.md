# Government & International Job Alert — starter v2

This is a fresh starter project based on the profile and priorities discussed:
- Male applicant, age 18–20 (update exact age in `profile.json`)
- Completed Class 12; currently in BCA semester 1
- Based in Meerut, Uttar Pradesh
- Priority order: Uttar Pradesh, Uttarakhand, India-wide, then international
- Open to relocating abroad and applying for a visa/work permit if the employer supports it

## Important limitations
This project is a **lead finder and rough screening tool**, not an eligibility guarantee.
Government recruitment rules often depend on exact age on a cut-off date, category, domicile, physical standards, subject combinations, marks, and whether a candidate may be enrolled in a regular course. The monitor cannot reliably extract all of those details from every portal.
International opportunities may require citizenship, language ability, existing work authorization, security clearance, or employer sponsorship. The code flags uncertainty rather than assuming a visa will be provided.
Some portals block automated requests, use JavaScript, or change their page layout. Add a custom parser for such sites and respect each site's terms and robots policy. Do not reduce the check interval below 10 minutes.

## 1. Install Python
Install Python 3.11 or newer from https://www.python.org/downloads/.
During Windows installation, tick **Add Python to PATH**.

## 2. Open the project folder in a terminal
Extract the ZIP. Open the extracted `govt_job_alert_v2` folder.
In File Explorer, click the address bar, type `cmd`, and press Enter.

## 3. Install dependencies
Run:
```bash
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
```

## 4. Set up Telegram privately
1. Copy `.env.example` and rename the copy to `.env`.
2. Open `.env` in Notepad.
3. Paste your BotFather token after `TELEGRAM_BOT_TOKEN=`.
4. Paste your numeric chat ID after `TELEGRAM_CHAT_ID=`.
5. Save the file.

**Never upload or share `.env`. Never commit it to a public GitHub repository.**

## 5. Update your profile
Open `profile.json` in Notepad.
Set `age` to your exact current age. Do not guess. Keep `currently_studying` as `BCA` and `current_semester` as `1` unless that changes.

## 6. Start the dashboard
```bash
.venv\Scripts\activate
py -m uvicorn app:app --reload
```
Open http://127.0.0.1:8000 in your browser.

## 7. Start Telegram monitoring
Open a second Command Prompt in the same folder and run:
```bash
.venv\Scripts\activate
py monitor.py
```
The monitor checks sources every 30 minutes by default. Keep this window open while monitoring.

## 8. Add or remove sources
Edit `sources.json`. Use official recruitment websites wherever possible. Each entry needs `name`, `region`, `url`, and `kind`.
The initial source list includes Uttar Pradesh, Uttarakhand, central Indian recruitment, and selected international official portals. It is not exhaustive.

## Eligibility screening logic
`eligibility.py` labels each lead:
- `POTENTIALLY ELIGIBLE`: available text did not reveal a blocker and showed some compatible clues.
- `NEEDS VERIFICATION`: key information such as age cut-off, BCA enrolment permission, or visa sponsorship is unclear.
- `NOT ELIGIBLE — REVIEW`: available text appears to contain a clear blocker.

The monitor currently detects new candidate links on source landing pages. It does not parse every detailed notification PDF or guarantee that every vacancy is found. It may miss jobs or surface irrelevant links. Treat alerts as leads and open the official notification.

## GitHub / repository update
For a new repository, upload the extracted project files except `.env`, `.venv`, `state.json`, and `__pycache__`.
For an existing repository, back it up first, then replace/add the project files. Add this `.gitignore` content:
```
.env
.venv/
__pycache__/
state.json
*.pyc
```

## Android
The dashboard is mobile-friendly but this ZIP does not contain a signed Android APK. You can open the dashboard on your phone only after hosting it securely. For 24/7 alerts, deploy the monitor on an always-on server. Do not expose the local dashboard publicly without authentication and HTTPS.
