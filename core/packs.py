"""Phase 2 application-pack generator.

Builds a preparation pack for one opportunity from the verified
opportunity data + the user's profile:
- eligibility checklist (met / missing / unknown - never guessed),
- required documents list,
- step-by-step apply steps with the official link,
- a personalised cover-letter DRAFT the user must review and edit,
- the consent section: CNIC/passport only after explicit approval,
  final Submit always by the user (assisted apply, never auto-apply).
"""
import re

from django.utils import timezone

from .matching import match_score

CONSENT_TEXT = (
    "CONSENT RULE (please read carefully):\n"
    "- Your CNIC and passport will NEVER be uploaded automatically. "
    "Before every application the system will ask for your separate "
    "permission, showing the organisation name, official website and purpose.\n"
    "- You always press the final Submit yourself on the official website. "
    "The system only prepares and tracks; it never submits "
    "on your behalf.\n"
    "- Never pay anyone for a scholarship, internship or job. "
    "Real applications happen only on the official website."
)


def _checklist(profile, opp):
    """(label, status, detail) rows; status = met/missing/unknown."""
    rows = []
    today = timezone.localdate()
    eligibility = (opp.eligibility or "").lower()

    rows.append(("Degree / programme",
                 "met" if profile.degree.strip() else "missing",
                 profile.degree or "Add your degree in your profile."))
    rows.append(("Current semester",
                 "met" if profile.semester else "missing",
                 f"Semester {profile.semester}" if profile.semester
                 else "Add your semester in your profile."))

    # CGPA: compare only if the official text states a minimum.
    cgpa_match = re.search(r"(?:cgpa|gpa)[^0-9]{0,20}([0-4]\.\d{1,2})", eligibility)
    if cgpa_match:
        required = float(cgpa_match.group(1))
        if profile.cgpa is None:
            rows.append(("CGPA", "unknown",
                         f"The official page requires a minimum CGPA of {required}. "
                         "Add your CGPA to your profile so this can be checked."))
        elif float(profile.cgpa) >= required:
            rows.append(("CGPA", "met",
                         f"Your CGPA is {profile.cgpa}, required {required} - you meet this."))
        else:
            rows.append(("CGPA", "missing",
                         f"Your CGPA is {profile.cgpa}, required {required} - "
                         "you do not meet this requirement; re-check the official page."))
    elif profile.cgpa is None:
        rows.append(("CGPA", "unknown",
                     "The official text does not state a CGPA requirement clearly. "
                     "Add your CGPA to your profile anyway; it is often asked."))
    else:
        rows.append(("CGPA", "met", f"Your CGPA ({profile.cgpa}) is saved in your profile."))

    text = " ".join([opp.title, opp.organisation, opp.eligibility,
                     opp.funding_detail]).lower()
    matched = [s for s in profile.skill_list() if s and s in text]
    if matched:
        rows.append(("Skills match", "met",
                     f"Your matching skills: {', '.join(matched)}."))
    elif profile.skills.strip():
        rows.append(("Skills match", "unknown",
                     "Your skills were not clearly found in this opportunity text. "
                     "Please read the official eligibility yourself."))
    else:
        rows.append(("Skills", "missing", "Add your skills in your profile."))

    if "pakistan" in eligibility or "pakistani" in eligibility:
        rows.append(("Pakistani students eligible",
                     "met" if profile.country.lower() == "pakistan" else "unknown",
                     f"The official text mentions Pakistan; your country: {profile.country}."))
    else:
        rows.append(("Nationality / country eligibility", "unknown",
                     "Check on the official page whether Pakistani students "
                     "are eligible to apply."))

    if any(w in eligibility for w in ("ielts", "toefl", "english test",
                                      "english proficiency", "duolingo")):
        rows.append(("English test (IELTS/TOEFL)", "unknown",
                     "The official text mentions an English test. Confirm the score "
                     "and any exemption on the official page - the system never guesses."))
    else:
        rows.append(("English test (IELTS/TOEFL)", "unknown",
                     "Not stated clearly in the official text. Always check the "
                     "official page; it is often required for master's programmes."))

    if opp.deadline is None:
        rows.append(("Deadline", "unknown",
                     "No clear deadline on the official page - apply soon."))
    elif opp.deadline >= today:
        rows.append(("Deadline", "met",
                     f"Deadline {opp.deadline} - {(opp.deadline - today).days} days left."))
    else:
        rows.append(("Deadline", "missing",
                     f"Deadline {opp.deadline} has passed - wait for the next cycle."))

    rows.append(("Funding understood", "unknown",
                 f"{opp.get_funding_type_display()}: "
                 f"{opp.funding_detail or 'check the details on the official page.'} "
                 "Understand first what costs you must pay yourself."))
    rows.append(("Official source verified",
                 "met" if opp.verified else "missing",
                 "Verified against the official page." if opp.verified
                 else "Not verified yet - check the official page first."))
    return rows


def _documents(profile, opp):
    eligibility = (opp.eligibility or "").lower()
    if opp.kind == "job":
        docs = ["Updated CV / Resume (PDF)",
                "Copy of degree or latest transcript",
                "CNIC copy - RESTRICTED: only with your permission, only to the official employer"]
    elif opp.kind == "internship":
        docs = ["Updated CV / Resume (PDF)",
                "Latest transcript",
                "University enrollment / bonafide letter",
                "Passport - RESTRICTED: only with your permission, only on the official portal",
                "Passport-size photo (white background)"]
    else:  # scholarship
        docs = ["Updated CV / Resume (PDF)",
                "Latest transcript (keep an attested copy ready)",
                "Degree / provisional certificate (if completed)",
                "Passport - RESTRICTED: only with your permission, only on the official portal",
                "CNIC - RESTRICTED: only with your permission",
                "Passport-size photo (white background)",
                "Motivation / cover letter (a draft is included in this pack)",
                "Recommendation letters (ask your teachers in advance)"]
    if any(w in eligibility for w in ("ielts", "toefl", "english")):
        docs.append("English test result (IELTS/TOEFL) - confirm on the official page")
    docs.append("Use files already saved in your Documents vault - "
                "remember the permission rule before uploading anywhere again.")
    return docs


def _steps(opp):
    deadline = opp.deadline or "check the official page"
    return [
        f"Open the official page and read the full eligibility: {opp.official_link}",
        f"Note the deadline: {deadline}. Do not wait for the last day.",
        "Prepare the documents listed above (PDF, clean scans, clear file names).",
        "Read the cover-letter draft and rewrite it in your own words - never write anything untrue.",
        "Create your account on the official portal (never share your password).",
        "Fill the form and upload documents. Before uploading CNIC/passport, "
        "stop and confirm: is this really the official website? The permission is yours alone.",
        "Check the whole form again before submitting, then press the final "
        "Submit yourself.",
        "Save the confirmation email / application number and mark this "
        "application as 'Submitted by me' in the tracker.",
    ]


def _cover_letter(profile, opp):
    name = profile.full_name.strip() or profile.user.username
    skills = profile.skills.strip() or "Python, Django and web development"
    interests = profile.interests.strip()
    interest_line = (f" My interests include {interests}, which align well "
                     f"with this opportunity." if interests else "")
    kind_line = {
        "scholarship": f"I am writing to apply for the {opp.title} at {opp.organisation}.",
        "internship": f"I am writing to apply for the {opp.title} internship at {opp.organisation}.",
        "job": f"I am writing to apply for the {opp.title} position at {opp.organisation}.",
    }[opp.kind]
    return (
        f"Dear Selection Committee,\n\n"
        f"{kind_line} I am currently in semester {profile.semester} of "
        f"{profile.degree} in {profile.country}, with practical skills in "
        f"{skills}.{interest_line}\n\n"
        f"I am a hardworking student who learns by building real projects. "
        f"This opportunity in {opp.country} would help me grow my technical "
        f"skills and contribute honestly to your programme. I have read the "
        f"eligibility requirements on the official page and I am preparing "
        f"my documents carefully.\n\n"
        f"Thank you for your time and consideration. I would be grateful "
        f"for the opportunity to discuss my application.\n\n"
        f"Sincerely,\n{name}\n"
        f"{profile.degree}, Semester {profile.semester}, {profile.country}\n\n"
        f"[DRAFT - before submitting, read this and rewrite it in your own words "
        f"and real experience. Remove anything that is not true.]"
    )


def build_pack(profile, opp, cover_letter=None):
    """Return dict with checklist/documents/steps/cover_letter/text."""
    checklist = _checklist(profile, opp)
    documents = _documents(profile, opp)
    steps = _steps(opp)
    letter = cover_letter if cover_letter is not None else _cover_letter(profile, opp)
    score, reasons = match_score(profile, opp)
    status_mark = {"met": "[OK]", "missing": "[MISSING]", "unknown": "[CHECK]"}
    lines = [
        "AI OPPORTUNITY ASSISTANT - APPLICATION PACK",
        "=" * 55,
        f"Opportunity : {opp.title}",
        f"Organisation: {opp.organisation} ({opp.country})",
        f"Type        : {opp.get_kind_display()} | {opp.get_funding_type_display()}",
        f"Deadline    : {opp.deadline or 'Not stated on official page'}",
        f"Official    : {opp.official_link}",
        f"Match score : {score}% ({'; '.join(reasons)})",
        f"Pack created: {timezone.localdate()}",
        "",
        "1) ELIGIBILITY CHECKLIST",
        "-" * 55,
    ]
    lines += [f"{status_mark[s]} {label}: {detail}" for label, s, detail in checklist]
    lines += ["", "2) REQUIRED DOCUMENTS", "-" * 55]
    lines += [f"- {d}" for d in documents]
    lines += ["", "3) HOW TO APPLY - STEP BY STEP", "-" * 55]
    lines += [f"{i}. {s}" for i, s in enumerate(steps, 1)]
    lines += ["", "4) COVER LETTER DRAFT (review and edit before use)", "-" * 55,
              letter, "", "5) " + CONSENT_TEXT, ""]
    return {"checklist": checklist, "documents": documents, "steps": steps,
            "cover_letter": letter, "consent": CONSENT_TEXT,
            "score": score, "reasons": reasons, "text": "\n".join(lines)}
