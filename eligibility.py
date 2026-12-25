import re

def _has_any(text, phrases):
    return any(p in text for p in phrases)

def assess(item, profile):
    """
    Conservative screening from text found on a source page.
    It is NOT a legal eligibility decision. Unknown requirements are flagged.
    """
    text = (item.get("title", "") + " " + item.get("snippet", "")).lower()
    reasons, blockers, unknown = [], [], []

    age = int(profile.get("age", 0) or 0)
    gender = profile.get("gender", "").lower()
    completed = [x.lower() for x in profile.get("completed_education", [])]
    studying = (profile.get("currently_studying") or "").lower()
    has_work_permit = bool(profile.get("has_foreign_work_permit", False))

    # Gender restrictions: only mark a blocker when text clearly says women/female only.
    if gender == "male" and _has_any(text, ["female candidates only", "women candidates only", "only for female", "only women"]):
        blockers.append("Notification appears restricted to female candidates.")

    # Education clues. A 12th-pass requirement is compatible with completed 12th,
    # but degree-only requirements are not compatible with a first-semester BCA student.
    degree_only = _has_any(text, [
        "graduate degree required", "bachelor's degree required", "degree holders only",
        "any degree", "graduation is essential", "must possess a degree"
    ])
    if degree_only and "12th" in completed:
        blockers.append("The available text indicates a completed degree is required; BCA 1st semester is not a completed degree.")

    if _has_any(text, ["10th pass", "class 10", "matriculation"]) and "10th" in completed:
        reasons.append("Completed 10th appears to meet the stated school-level requirement.")
    if _has_any(text, ["12th pass", "12th standard", "class 12", "intermediate"]) and "12th" in completed:
        reasons.append("Completed 12th appears to meet the stated school-level requirement.")

    if studying and _has_any(text, ["currently enrolled", "pursuing", "regular students", "appearing candidates"]):
        unknown.append("Check whether candidates currently pursuing BCA are permitted and whether attendance/availability rules apply.")

    # Detect age range where it is explicitly stated in simple forms.
    age_match = re.search(r"(?:age|between)\D{0,15}(\d{1,2})\s*(?:to|-|and)\s*(\d{1,2})", text)
    if age_match:
        low, high = int(age_match.group(1)), int(age_match.group(2))
        if age < low or age > high:
            blockers.append(f"Your saved age ({age}) appears outside the detected age range ({low}–{high}).")
        else:
            reasons.append(f"Your saved age ({age}) appears within the detected range ({low}–{high}); check category relaxations and cut-off date.")
    elif _has_any(text, ["age limit", "upper age", "minimum age", "maximum age"]):
        unknown.append("Age rules are mentioned but could not be reliably extracted. Check the notification and cut-off date.")

    # Overseas work permission.
    overseas = item.get("region", "").lower() == "international"
    if overseas and not has_work_permit:
        if _has_any(text, ["must already have the right to work", "existing work authorization required",
                           "must have work permit", "must be legally entitled to work in"]):
            blockers.append("The opportunity appears to require existing work authorization.")
        elif _has_any(text, ["visa sponsorship", "work visa provided", "relocation assistance", "international applicants welcome"]):
            reasons.append("The listing mentions sponsorship, relocation, or international applicants; verify the exact visa route.")
        else:
            unknown.append("Visa sponsorship/work-permit eligibility is not clear. Apply only if the employer confirms they can sponsor or support the required visa.")

    if blockers:
        status = "NOT ELIGIBLE — REVIEW"
    elif unknown:
        status = "NEEDS VERIFICATION"
    elif reasons:
        status = "POTENTIALLY ELIGIBLE"
    else:
        status = "NEEDS VERIFICATION"

    return {"status": status, "reasons": reasons, "blockers": blockers, "unknown": unknown}
