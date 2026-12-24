"""Notification generation and the grounded rule-based chat.

Site language rule (user feedback, 2026-12-21): everything the SITE
shows is in English only. The chat still UNDERSTANDS questions in
English, Roman Urdu and Urdu script, but every answer is clean,
professional English.

The chat answers ONLY from verified rows in the database and always
shows the official link. Pending/rejected leads never appear here.
Phase 2 adds more intents and an optional local Ollama rephrase hook
(core/ollama.py) that can never break or invent facts.
"""
import calendar as calendar_module
import re
import datetime

from django.contrib.auth import get_user_model
from django.utils import timezone

from .matching import match_score
from .models import Notification, Opportunity, Profile


def notify_all_users(opp):
    """Create the 'new opportunity' alert for EVERY user right away.

    Called when an opportunity becomes verified, so the notification
    (with sound/voice in the browser, Telegram on mobile) fires even
    before the user next opens the dashboard. Deduped per user.
    """
    created = 0
    for user in get_user_model().objects.all():
        _, was_created = Notification.objects.get_or_create(
            user=user, dedupe_key=f"opp-{opp.id}-new",
            defaults={
                "opportunity": opp,
                "title": f"New {opp.get_kind_display()}: {opp.title}",
                "message": f"{opp.organisation}, {opp.country}. "
                           f"Deadline: {opp.deadline or 'not stated'}. "
                           f"Official link: {opp.official_link}",
            },
        )
        created += int(was_created)
    return created


def generate_notifications(user):
    """Create deduped alerts: new verified items + 30/14/7-day deadlines."""
    today = timezone.localdate()
    created = 0
    for opp in Opportunity.objects.filter(verified=True):
        _, was_created = Notification.objects.get_or_create(
            user=user, dedupe_key=f"opp-{opp.id}-new",
            defaults={
                "opportunity": opp,
                "title": f"New {opp.get_kind_display()}: {opp.title}",
                "message": f"{opp.organisation}, {opp.country}. "
                           f"Deadline: {opp.deadline or 'not stated'}. "
                           f"Official link: {opp.official_link}",
            },
        )
        created += int(was_created)
        if opp.deadline:
            days = (opp.deadline - today).days
            for threshold in (7, 14, 30):
                if 0 <= days <= threshold:
                    _, was_created = Notification.objects.get_or_create(
                        user=user, dedupe_key=f"opp-{opp.id}-deadline-{threshold}",
                        defaults={
                            "opportunity": opp,
                            "title": f"Deadline in {days} days: {opp.title}",
                            "message": f"Apply before {opp.deadline}. "
                                       f"Official link: {opp.official_link}",
                        },
                    )
                    created += int(was_created)
                    break
    return created


EXAMPLE_QUESTIONS = [
    "fully funded scholarships",
    "best matches for me",
    "what is new today?",
    "how many scholarships are there?",
    "scholarships in Germany",
    "deadlines this month",
    "jobs in Pakistan",
    "how do I apply?",
]


def _format_list(opps, heading, scores=None):
    opps = list(opps)
    if not opps:
        return heading + "\nNone found in the verified database right now."
    lines = [heading]
    for o in opps:
        score_text = f" | match: {scores[o.id]}%" if scores and o.id in scores else ""
        lines.append(
            f"- {o.title} | {o.organisation} | {o.country} | "
            f"{o.get_funding_type_display()} | deadline: "
            f"{o.deadline or 'not stated'}{score_text} | {o.official_link}")
    return "\n".join(lines)


def _counts(base, today):
    return {
        "scholarships": base.filter(kind="scholarship", deadline__gte=today).count(),
        "internships": base.filter(kind="internship", deadline__gte=today).count(),
        "jobs": base.filter(kind="job").count(),
    }


def _help_text(base, today):
    counts = _counts(base, today)
    examples = "\n".join(f"- {q}" for q in EXAMPLE_QUESTIONS)
    return (
        "I am your Opportunity Assistant. I answer only from the verified "
        "database, with official links - I never invent information.\n"
        f"Right now the database has {counts['scholarships']} open "
        f"scholarships, {counts['internships']} open internships and "
        f"{counts['jobs']} jobs.\n"
        "You can ask me questions like:\n" + examples)


# Country names the chat recognises even when none is in the database yet,
# so "scholarships in Germany" gets an honest, specific answer.
KNOWN_COUNTRIES = [
    "germany", "qatar", "hungary", "united kingdom", "uk", "england",
    "united states", "usa", "america", "canada", "australia", "italy",
    "france", "netherlands", "holland", "sweden", "norway", "finland",
    "denmark", "spain", "portugal", "austria", "switzerland", "belgium",
    "ireland", "poland", "czech", "turkey", "china", "japan", "korea",
    "malaysia", "singapore", "uae", "dubai", "saudi", "europe", "pakistan",
]



def spoken_answer(answer):
    """Short spoken reply for the voice call: 2-3 sentences, only the
    exact topic asked. Full list + official links stay on screen."""
    text = re.sub(r"https?://\S+", " ", answer or "")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    items = [ln[2:] for ln in lines if ln.startswith("- ")]
    if items:
        heading = (lines[0].rstrip(":") if lines else "Here is what I found")
        heading = re.sub(r"\(verified[^)]*\)", "", heading).strip().rstrip(":")
        parts = [part.strip() for part in items[0].split("|")]
        first = parts[0]
        detail = ""
        if len(parts) >= 3 and parts[2]:
            detail += f" in {parts[2]}"
        for part in parts:
            if part.lower().startswith("deadline:"):
                detail += f", {part.lower()}"
                break
        return (f"{heading}: I found {len(items)}. "
                f"First: {first}{detail}. "
                "Official links are on your screen.")
    flat = " ".join(lines)
    sentences = re.findall(r"[^.!?]+[.!?]+", flat) or ([flat] if flat else [])
    spoken = " ".join(sentences[:3]).strip()
    return spoken[:320].strip()

def answer_question(question, user=None):
    """Grounded chat. Understands English + Roman Urdu + Urdu script;
    always answers in professional English, always with a visible reply.
    """
    q = (question or "").strip().lower()
    base = Opportunity.objects.filter(verified=True)
    today = timezone.localdate()

    if not q:
        return ("Please ask a question - for example, scholarships, "
                "jobs in Pakistan, or nearest deadlines.")

    def has(*words):
        return any(w in q for w in words)

    wants_job = has("job", "naukri", "naukriyan", "nokri", "rozgar",
                    "نوکری", "نوکریاں", "جاب", "جابز", "روزگار")
    wants_internship = has("internship", "internships", "intern ",
                           "انٹرن شپ", "انٹرنشپ", "انٹرن")
    wants_scholarship = has("scholarship", "scholarships", "scholar ship",
                            "fully funded", "fully-funded", "wazifa",
                            "wazeefa", "muft parhai", "اسکالرشپ", "وظیفہ",
                            "وظیفے")
    wants_deadline = has("deadline", "nearest", "soon", "qareeb", "karib",
                         "sab se pehle", "last date", "aakhri", "kab tak",
                         "kab hai", "ڈیڈ لائن", "آخری تاریخ", "قریب",
                         "کب تک")
    wants_pakistan = has("pakistan", "پاکستان")
    wants_documents = has("document", "documents", "dastavezat", "kagaz",
                          "cnic", "passport", "transcript", "cv chahiye",
                          "دستاویز", "کاغذ", "شناختی کارڈ")
    wants_notification = has("notification", "notifications", "alert",
                             "khabar kaise", "telegram", "نوٹیفکیشن",
                             "اطلاع")
    wants_fully = has("fully", "mukammal", "فلی فنڈڈ", "فلی فنڈ",
                      "مکمل فنڈڈ", "مکمل")

    # 1) Funding difference must win over the generic scholarship intent.
    if has("fully vs", "fully funded vs", "partially", "difference between",
           "farq", "فرق") and has("fund", "scholarship", "partially"):
        fully = base.filter(kind="scholarship", funding_type="fully",
                            deadline__gte=today).count()
        partially = base.filter(kind="scholarship", funding_type="partially",
                                deadline__gte=today).count()
        return (
            "Fully funded vs partially funded - the difference:\n"
            "- Fully funded: tuition is covered and you usually also get a "
            "monthly living stipend, and often travel/health cover. You pay "
            "little or nothing yourself.\n"
            "- Partially funded: only part of the cost is covered (for "
            "example tuition only, or a small stipend). The rest - living "
            "costs, travel, visa - you must pay yourself, so always "
            "calculate the remaining cost before applying.\n"
            f"Right now the database has {fully} open fully funded and "
            f"{partially} open partially funded scholarships.")

    # 2) How to apply / application pack help.
    if has("how do i apply", "how to apply", "apply kaise", "apply kese",
           "apply karoon", "apply karun", "apply karna", "apply ka tareeqa",
           "apply ka tariqa", "tareeqa bata", "procedure", "application pack",
           "apply کرنا", "درخواست کیسے", "اپلائی کیسے", "طریقہ"):
        return (
            "How to apply, step by step:\n"
            "1. Open the opportunity from the Opportunities page and read "
            "the eligibility and deadline.\n"
            "2. Click \"Generate Application Pack\" - you will get an "
            "eligibility checklist, the documents list, apply steps and a "
            "cover-letter draft you can edit.\n"
            "3. Prepare your documents (CV, transcript, photo) from your "
            "Documents vault.\n"
            "4. Open the official link from the pack and complete the form "
            "on the official website.\n"
            "5. Your CNIC/passport is never uploaded automatically - only "
            "you upload it, only on the official website, only when you "
            "decide.\n"
            "6. Press the final Submit yourself on the official website, "
            "then mark it \"Submitted by me\" in My Applications.\n"
            "Start here: /opportunities/ and your packs live in "
            "/applications/.")

    # 2b) Documents question.
    if wants_documents:
        return (
            "Documents you should prepare once, in your Documents vault:\n"
            "- CV, transcript and degree (or last result card).\n"
            "- Photo, and IELTS result if you have one.\n"
            "- CNIC and passport stay RESTRICTED: they are never uploaded "
            "automatically, only by you, only on the official website, "
            "only after your permission.\n"
            "Open the Documents page to upload each file once; the "
            "application pack then checks what is missing for each "
            "opportunity.")

    # 2c) Notification question.
    if wants_notification:
        return (
            "Notifications work like this: when a new verified scholarship, "
            "internship or job is added, and when a deadline is 30, 14 or "
            "7 days away, you get an alert with a sound and a spoken "
            "announcement while the site is open, plus a Telegram message "
            "on your mobile if you set it up on the Mobile Notifications "
            "page. Sound and voice can be switched on or off at the top "
            "of the page.")

    # 3) Best matches for my profile.
    if has("best", "mere liye", "meray liye", "suitable", "recommend",
           "میرے لیے", "بہترین"):
        profile = None
        if user is not None and getattr(user, "is_authenticated", False):
            profile, _ = Profile.objects.get_or_create(user=user)
        if profile is None:
            return ("Please log in and complete your profile first, then "
                    "ask me \"best matches for me\" and I will rank "
                    "opportunities by your skills and interests.")
        open_opps = list(base.filter(deadline__gte=today)) + \
            list(base.filter(kind="job", deadline__isnull=True))
        scored = []
        for opp in open_opps:
            score, _reasons = match_score(profile, opp)
            scored.append((score, opp))
        scored.sort(key=lambda pair: -pair[0])
        top = [opp for _score, opp in scored[:5]]
        scores = {opp.id: score for score, opp in scored[:5]}
        return _format_list(
            top, "Best matches for your profile (highest match score first):",
            scores=scores)

    # 4) What is new today / recently added.
    if has("what is new", "what's new", "new today", "aaj kya naya",
           "aj kya naya", "naya kya", "recently added", "latest",
           "آج کیا نیا", "نیا کیا"):
        since = timezone.now() - datetime.timedelta(days=7)
        recent = base.filter(created_at__gte=since).order_by("-created_at")[:5]
        if recent:
            return _format_list(
                recent, "Recently added verified opportunities (last 7 days):")
        latest = base.order_by("-created_at")[:5]
        return _format_list(
            latest, "Nothing new was added in the last 7 days. "
                    "These are the most recently added verified opportunities:")

    # 5) Count questions.
    if has("how many", "kitni", "kitne", "kitna", "count", "total",
           "کتنی", "کتنے"):
        counts = _counts(base, today)
        if wants_scholarship:
            answer = (f"There are {counts['scholarships']} open verified "
                      f"scholarships in the database right now.")
        elif wants_internship:
            answer = (f"There are {counts['internships']} open verified "
                      f"internships in the database right now.")
        elif wants_job:
            answer = (f"There are {counts['jobs']} verified jobs in the "
                      f"database right now.")
        else:
            answer = (f"Right now the database has {counts['scholarships']} "
                      f"open scholarships, {counts['internships']} open "
                      f"internships and {counts['jobs']} jobs - all verified "
                      f"with official links.")
        return answer

    # 6) Deadlines this month.
    if has("this month", "is mahine", "is maheenay", "mahine mein",
           "اس مہینے"):
        last_day = calendar_module.monthrange(today.year, today.month)[1]
        month_end = today.replace(day=last_day)
        opps = base.filter(deadline__gte=today, deadline__lte=month_end) \
            .order_by("deadline")[:5]
        return _format_list(
            opps, f"Deadlines this month ({today.strftime('%B %Y')}):")

    # 7) Country questions (before generic kind lists).
    country_found = None
    for urdu_name, english_name in {
            "جرمنی": "germany", "قطر": "qatar", "ہنگری": "hungary",
            "برطانیہ": "united kingdom", "امریکہ": "united states",
            "کینیڈا": "canada", "آسٹریلیا": "australia",
            "اٹلی": "italy", "فرانس": "france", "چین": "china",
            "ترکی": "turkey", "سعودی": "saudi", "یورپ": "europe",
    }.items():
        if urdu_name in q:
            country_found = english_name
            break
    for country in KNOWN_COUNTRIES if not country_found else []:
        if re.search(r"\b" + re.escape(country) + r"\b", q):
            country_found = country
            break
    if country_found and not (wants_job and country_found == "pakistan"):
        opps = base.filter(country__icontains=country_found)
        if wants_scholarship:
            opps = opps.filter(kind="scholarship")
            if wants_fully:
                opps = opps.filter(funding_type="fully")
            label = "fully funded scholarships" if wants_fully else "scholarships"
        elif wants_internship:
            opps = opps.filter(kind="internship")
            label = "internships"
        elif wants_job:
            opps = opps.filter(kind="job")
            label = "jobs"
        else:
            label = "opportunities"
        opps = opps.filter(deadline__gte=today).order_by("deadline")[:5] \
            if label != "jobs" else opps.order_by("deadline")[:5]
        return _format_list(
            opps, f"Verified {label} in {country_found.title()}:")

    # 8) Classic intents from Phase 1.
    if wants_job and wants_pakistan:
        opps = base.filter(kind="job", country__icontains="Pakistan") \
            .order_by("deadline")[:5]
        return _format_list(opps, "Jobs in Pakistan (verified):")

    if wants_scholarship:
        opps = base.filter(kind="scholarship")
        if wants_fully:
            opps = opps.filter(funding_type="fully")
            heading = "Fully funded scholarships (verified, deadline open):"
        else:
            heading = "Scholarships (verified, deadline open):"
        opps = opps.filter(deadline__gte=today).order_by("deadline")[:5]
        return _format_list(opps, heading)

    if wants_internship:
        opps = base.filter(kind="internship", deadline__gte=today) \
            .order_by("deadline")[:5]
        return _format_list(opps, "Internships (verified, deadline open):")

    if wants_job:
        opps = base.filter(kind="job").order_by("deadline")[:5]
        return _format_list(opps, "Jobs (verified):")

    if wants_deadline or has("today", "aaj", "aj ", "آج"):
        opps = base.filter(deadline__gte=today).order_by("deadline")[:5]
        return _format_list(
            opps, "Nearest deadlines first - apply to these first:")

    if has("help", "madad", "kya kar sakte", "مدد"):
        return _help_text(base, today)

    if has("salam", "assalam", "hello", "hi ", "السلام", "ہیلو",
           "السلام علیکم"):
        return ("Hello! Ask me about scholarships, internships, jobs in "
                "Pakistan, or nearest deadlines.")

    return ("Sorry, I did not understand. Please ask about scholarships, "
            "internships, jobs, deadlines, documents, or how to apply.")
