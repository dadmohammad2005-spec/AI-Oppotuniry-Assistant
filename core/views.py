import hmac
import io
import json
import os
import zipfile
from collections import OrderedDict

from django.conf import settings
from django.contrib import messages
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .documents import (LABELS, RECOMMENDED_BY_KIND, REQUIRED_BY_KIND,
                        completeness as document_completeness, latest_by_type,
                        slot_rows)
from .forms import DocumentForm, OpportunityLeadForm, ProfileForm, RegisterForm
from .matching import match_score
from .models import (ApplicationPack, ApplicationTracker, ChatMessage,
                     DocumentVault, Notification, Opportunity, Profile)
from .ollama import maybe_rephrase
from .packs import build_pack
from .services import answer_question, generate_notifications, notify_all_users, spoken_answer
from .telegram import (TelegramError, TelegramNotConfigured, is_configured,
                       send_pending_notifications, send_telegram_message)
from .verification import classify_link, find_duplicates


def _profile(user):
    profile, _ = Profile.objects.get_or_create(user=user)
    return profile


def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        Profile.objects.create(user=user)
        login(request, user)
        messages.success(request, "Account created. Now complete your profile so matching works well.")
        return redirect("profile_edit")
    return render(request, "core/register.html", {"form": form})


@login_required
def dashboard(request):
    generate_notifications(request.user)
    today = timezone.localdate()
    verified = Opportunity.objects.filter(verified=True)
    profile = _profile(request.user)
    upcoming = list(verified.filter(deadline__gte=today).order_by("deadline")[:5])
    for opp in upcoming:
        opp.score, opp.reasons = match_score(profile, opp)
    # Best matches across all open verified opportunities (dashboard cards).
    open_opps = list(verified.filter(deadline__gte=today))
    for opp in open_opps:
        opp.score, opp.reasons = match_score(profile, opp)
    top_matches = sorted(open_opps, key=lambda o: -o.score)[:3]
    completeness, missing_fields = profile.completeness()
    doc_percent, doc_done, doc_total, doc_missing = document_completeness(request.user)
    counts = {
        "scholarships": verified.filter(kind="scholarship", deadline__gte=today).count(),
        "internships": verified.filter(kind="internship", deadline__gte=today).count(),
        "jobs": verified.filter(kind="job").count(),
        "unread": Notification.objects.filter(user=request.user, is_read=False).count(),
        "applications": ApplicationTracker.objects.filter(user=request.user).count(),
        "documents": DocumentVault.objects.filter(user=request.user).count(),
    }
    # v1.2 dashboard charts: pure-SVG donut + bars + completeness rings.
    # Donut r=52 -> C=326.7; rings r=34 -> C=213.6.
    chart_total = max(1, counts["scholarships"] + counts["internships"] + counts["jobs"])
    donut_c = 326.7
    seg_s = round(donut_c * counts["scholarships"] / chart_total, 1)
    seg_i = round(donut_c * counts["internships"] / chart_total, 1)
    seg_j = round(donut_c - seg_s - seg_i, 1)
    bar_max = max(1, counts["scholarships"], counts["internships"], counts["jobs"])
    chart = {
        "total": counts["scholarships"] + counts["internships"] + counts["jobs"],
        "seg_s": seg_s, "seg_i": seg_i, "seg_j": seg_j,
        "off_i": round(-seg_s, 1), "off_j": round(-(seg_s + seg_i), 1),
        "bar_s": round(100 * counts["scholarships"] / bar_max),
        "bar_i": round(100 * counts["internships"] / bar_max),
        "bar_j": round(100 * counts["jobs"] / bar_max),
        "profile_ring": round(213.6 * (1 - completeness / 100), 1),
        "doc_ring": round(213.6 * (1 - doc_percent / 100), 1),
    }
    context = {
        "chart": chart,
        "profile": profile,
        "profile_completeness": completeness,
        "profile_missing": missing_fields,
        "doc_completeness": doc_percent, "doc_done": doc_done,
        "doc_total": doc_total, "doc_missing": doc_missing,
        "pending_verification": Opportunity.objects.filter(
            verification_status=Opportunity.Verification.PENDING).count(),
        "counts": counts,
        "upcoming": upcoming,
        "top_matches": top_matches,
        "notifications": Notification.objects.filter(user=request.user)[:5],
    }
    return render(request, "core/dashboard.html", context)


@login_required
def profile_edit(request):
    profile = _profile(request.user)
    form = ProfileForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profile saved.")
        return redirect("dashboard")
    doc_percent, doc_done, doc_total, doc_missing = document_completeness(request.user)
    return render(request, "core/profile.html", {
        "form": form, "profile": profile,
        "doc_completeness": doc_percent, "doc_done": doc_done,
        "doc_total": doc_total, "doc_missing": doc_missing})


@login_required
def opportunity_list(request):
    opps = Opportunity.objects.filter(verified=True)
    kind = request.GET.get("kind", "")
    country = request.GET.get("country", "")
    funding = request.GET.get("funding", "")
    search = request.GET.get("q", "")
    if kind:
        opps = opps.filter(kind=kind)
    if country:
        opps = opps.filter(country__icontains=country)
    if funding:
        opps = opps.filter(funding_type=funding)
    if search:
        opps = opps.filter(Q(title__icontains=search) | Q(organisation__icontains=search)
                           | Q(eligibility__icontains=search))
    profile = _profile(request.user)
    opps = list(opps.order_by("deadline", "title"))
    for opp in opps:
        opp.score, opp.reasons = match_score(profile, opp)
    opps.sort(key=lambda o: -o.score)
    countries = Opportunity.objects.filter(verified=True).values_list("country", flat=True).distinct().order_by("country")
    return render(request, "core/opportunity_list.html", {
        "opportunities": opps, "kind": kind, "country": country,
        "funding": funding, "q": search, "countries": countries,
        "kinds": Opportunity.Kind.choices, "fundings": Opportunity.Funding.choices,
    })


SECTION_META = {
    "scholarship": ("Scholarships", "Fully and partially funded scholarships that accept Pakistani students"),
    "internship": ("Internships", "Paid and free internships in Pakistan and abroad"),
    "job": ("Jobs", "Technology jobs in Pakistan and remote jobs worldwide"),
}


@login_required
def opportunity_section(request, kind):
    """Separate page per type: Scholarships / Internships / Jobs."""
    if kind not in SECTION_META:
        raise Http404("Unknown section.")
    generate_notifications(request.user)
    today = timezone.localdate()
    opps = list(Opportunity.objects.filter(verified=True, kind=kind)
                .order_by("deadline", "title"))
    profile = _profile(request.user)
    for opp in opps:
        opp.score, opp.reasons = match_score(profile, opp)
    opps.sort(key=lambda o: -o.score)
    title, subtitle = SECTION_META[kind]
    open_count = sum(1 for o in opps if not o.deadline or o.deadline >= today)
    return render(request, "core/section_list.html", {
        "opportunities": opps, "kind": kind, "section_title": title,
        "section_subtitle": subtitle, "open_count": open_count,
    })


@login_required
def notifications_api(request):
    """Polling endpoint for live sound/voice alerts in the browser.

    GET /notifications/api/?since=<last_id> returns notifications newer
    than that id (plus the unread count), so the page can chime, speak
    and show a toast the moment a new scholarship/internship/job alert
    arrives - without refreshing.
    """
    generate_notifications(request.user)
    try:
        since = int(request.GET.get("since", "0") or 0)
    except ValueError:
        since = 0
    notes = (Notification.objects.filter(user=request.user, id__gt=since)
             .select_related("opportunity").order_by("id")[:20])
    items = [{
        "id": n.id, "title": n.title, "message": n.message,
        "kind": n.opportunity.kind if n.opportunity_id else "",
        "kind_label": (n.opportunity.get_kind_display()
                       if n.opportunity_id else "Notification"),
        "url": (f"/opportunities/{n.opportunity_id}/"
                if n.opportunity_id else "/notifications/"),
        "official_link": n.opportunity.official_link if n.opportunity_id else "",
        "is_read": n.is_read,
    } for n in notes]
    latest = Notification.objects.filter(user=request.user).order_by("-id").first()
    return JsonResponse({
        "notifications": items,
        "unread_count": Notification.objects.filter(
            user=request.user, is_read=False).count(),
        "latest_id": latest.id if latest else 0,
    })


@login_required
def opportunity_detail(request, pk):
    opp = get_object_or_404(Opportunity, pk=pk)
    if not opp.verified and not (request.user.is_staff
                                 or opp.submitted_by_id == request.user.id):
        raise Http404("This opportunity is still pending verification.")
    score, reasons = match_score(_profile(request.user), opp)
    application = ApplicationTracker.objects.filter(user=request.user, opportunity=opp).first()
    return render(request, "core/opportunity_detail.html", {
        "opp": opp, "score": score, "reasons": reasons, "application": application,
    })


@login_required
def track_application(request, pk):
    """Add an opportunity to the tracker. Never submits anything."""
    opp = get_object_or_404(Opportunity, pk=pk, verified=True)
    if request.method == "POST":
        ApplicationTracker.objects.get_or_create(user=request.user, opportunity=opp)
        messages.success(request, "Added to your application tracker. Nothing has been submitted.")
    return redirect("opportunity_detail", pk=pk)


@login_required
def application_list(request):
    if request.method == "POST":
        app = get_object_or_404(ApplicationTracker, pk=request.POST.get("application_id"), user=request.user)
        new_status = request.POST.get("status")
        # Assisted-apply rule: only the user can mark an application as
        # submitted, and only with an explicit confirmation tick.
        if new_status == ApplicationTracker.Status.SUBMITTED and request.POST.get("confirm_submit") != "yes":
            messages.error(request, "To mark as submitted, tick the confirmation box. "
                                    "The system never submits for you.")
            return redirect("applications")
        if new_status in ApplicationTracker.Status.values:
            app.status = new_status
            app.notes = request.POST.get("notes", app.notes)
            app.save()
            messages.success(request, f"Status updated: {app.get_status_display()}")
        return redirect("applications")
    apps = list(ApplicationTracker.objects.filter(user=request.user)
                .select_related("opportunity"))
    for app in apps:
        app.latest_pack = app.packs.first()
    return render(request, "core/applications.html",
                  {"applications": apps, "statuses": ApplicationTracker.Status.choices})


@login_required
def notification_list(request):
    generate_notifications(request.user)
    if request.method == "POST":
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return redirect("notifications")
    notes = Notification.objects.filter(user=request.user).select_related("opportunity")
    unread = notes.filter(is_read=False)
    latest_unread = unread.first()
    return render(request, "core/notifications.html", {
        "notifications": notes,
        "unread_count": unread.count(),
        "latest_unread_title": latest_unread.title if latest_unread else "",
    })


@login_required
def document_list(request):
    """Document vault with one clear slot per document type.

    Uploading into a slot replaces the previous file in that slot, so
    there is always exactly one current CV, one transcript, and so on
    (extra 'Other' files are kept). CNIC/passport are forced RESTRICTED
    by the model and are never uploaded anywhere automatically.
    """
    initial = {}
    preselect = request.GET.get("slot", "")
    if preselect in LABELS:
        initial = {"doc_type": preselect, "name": LABELS[preselect]}
    form = DocumentForm(request.POST or None, request.FILES or None,
                        initial=initial)
    if request.method == "POST" and form.is_valid():
        doc = form.save(commit=False)
        doc.user = request.user
        if doc.doc_type != "other":
            # Replace: remove the older file in this slot first.
            for old in DocumentVault.objects.filter(
                    user=request.user, doc_type=doc.doc_type):
                old.file.delete(save=False)
                old.delete()
        doc.save()  # model forces CNIC/passport to restricted
        if doc.sensitivity == DocumentVault.Sensitivity.RESTRICTED:
            messages.warning(request, "Saved as RESTRICTED. This document will never be "
                                      "auto-uploaded; you will be asked before every use.")
        else:
            messages.success(request, f"{doc.get_doc_type_display()} saved in your vault.")
        return redirect("documents")
    doc_percent, doc_done, doc_total, doc_missing = document_completeness(request.user)
    return render(request, "core/documents.html", {
        "form": form, "slots": slot_rows(request.user),
        "documents": DocumentVault.objects.filter(user=request.user),
        "doc_completeness": doc_percent, "doc_done": doc_done,
        "doc_total": doc_total, "doc_missing": doc_missing,
        "preselect": preselect,
    })


@login_required
def document_file(request, pk, action):
    """View (inline) or download (attachment) one of MY documents only."""
    doc = get_object_or_404(DocumentVault, pk=pk, user=request.user)
    if not doc.file or not os.path.exists(doc.file.path):
        raise Http404("This file is missing from the vault folder.")
    return FileResponse(
        open(doc.file.path, "rb"),
        as_attachment=(action == "download"),
        filename=os.path.basename(doc.file.name))


@login_required
def document_delete(request, pk):
    doc = get_object_or_404(DocumentVault, pk=pk, user=request.user)
    if request.method == "POST":
        label = doc.get_doc_type_display()
        doc.file.delete(save=False)
        doc.delete()
        messages.success(request, f"{label} deleted from your vault.")
    return redirect("documents")


@login_required
def chat(request):
    """Chat page. Plain form POST (no JavaScript needed): the question and
    its answer are rendered on the same page, latest first-class and
    highlighted, so the user always sees a response - even for an empty
    or unknown question."""
    latest = None
    if request.method == "POST":
        question = request.POST.get("question", "").strip()
        latest = ChatMessage.objects.create(
            user=request.user,
            question=question or "(empty question)",
            answer=maybe_rephrase(question, answer_question(question, user=request.user)))
    history = list(ChatMessage.objects.filter(user=request.user)
                   .order_by("-created_at", "-id")[:20])[::-1]
    return render(request, "core/chat.html",
                  {"history": history, "latest_id": latest.id if latest else None})


# ---------------------------------------------------------------- Phase 2

@login_required
def deadline_calendar(request):
    """Verified opportunities grouped by deadline month."""
    kind = request.GET.get("kind", "")
    today = timezone.localdate()
    opps = Opportunity.objects.filter(verified=True, deadline__gte=today)
    if kind:
        opps = opps.filter(kind=kind)
    profile = _profile(request.user)
    months = OrderedDict()
    for opp in opps.order_by("deadline", "title"):
        opp.score, opp.reasons = match_score(profile, opp)
        months.setdefault(opp.deadline.strftime("%B %Y"), []).append(opp)
    no_deadline = Opportunity.objects.filter(
        verified=True, deadline__isnull=True)
    if kind:
        no_deadline = no_deadline.filter(kind=kind)
    return render(request, "core/calendar.html", {
        "months": months, "kind": kind, "kinds": Opportunity.Kind.choices,
        "no_deadline": list(no_deadline.order_by("title")),
    })


@login_required
def verification_queue(request):
    """Add leads and verify/reject them against the official page.

    Pending and rejected items never appear in the main opportunity
    list, chat answers or notifications - only verified ones do.
    """
    form = OpportunityLeadForm(request.POST or None)
    duplicates = []
    if request.method == "POST" and "verify_id" in request.POST:
        opp = get_object_or_404(Opportunity, pk=request.POST["verify_id"])
        info = classify_link(opp.official_link)
        if not info["is_https"] or info["lead_only"]:
            messages.error(request, "Cannot verify yet: " + info["message"])
        else:
            opp.verification_status = Opportunity.Verification.VERIFIED
            opp.last_verified = timezone.localdate()
            opp.verification_notes = request.POST.get("notes", "")
            opp.save()
            notify_all_users(opp)  # sound/voice + mobile alert for everyone
            messages.success(
                request, f"Verified and now visible everywhere: {opp.title}")
        return redirect("verification_queue")
    if request.method == "POST" and "reject_id" in request.POST:
        opp = get_object_or_404(Opportunity, pk=request.POST["reject_id"])
        opp.verification_status = Opportunity.Verification.REJECTED
        opp.verification_notes = request.POST.get("notes", "")
        opp.save()
        messages.warning(request, f"Rejected (stays hidden): {opp.title}")
        return redirect("verification_queue")
    if request.method == "POST" and form.is_valid():
        duplicates = find_duplicates(form.cleaned_data["title"],
                                     form.cleaned_data["official_link"])
        exact = [d for d in duplicates if d[1] == "same official link"
                 and d[0].title.lower() == form.cleaned_data["title"].lower()]
        if exact:
            messages.error(
                request, "This exact opportunity already exists "
                         f"({exact[0][0].title}) - not saved again.")
        elif duplicates and request.POST.get("confirm_duplicate") != "yes":
            messages.warning(
                request, "Possible duplicate found. Please check below and "
                         "tick the confirmation box to save it anyway.")
        else:
            opp = form.save(commit=False)
            opp.verification_status = Opportunity.Verification.PENDING
            opp.verified = False
            opp.submitted_by = request.user
            opp.save()
            info = classify_link(opp.official_link)
            messages.success(
                request, "Lead saved as pending verification. It will stay "
                         "hidden until you verify it against the official page.")
            if info["lead_only"]:
                messages.warning(request, info["message"])
            return redirect("verification_queue")
    pending = list(Opportunity.objects.filter(
        verification_status=Opportunity.Verification.PENDING)
        .order_by("-created_at"))
    for opp in pending:
        opp.link_info = classify_link(opp.official_link)
    decided = Opportunity.objects.exclude(
        verification_status=Opportunity.Verification.PENDING)         .order_by("-created_at")[:10]
    return render(request, "core/verification.html", {
        "form": form, "pending": pending, "decided": decided,
        "duplicates": duplicates,
    })


def _make_pack(request, application):
    profile = _profile(request.user)
    built = build_pack(profile, application.opportunity)
    pack = ApplicationPack.objects.create(
        application=application, cover_letter=built["cover_letter"],
        pack_text=built["text"])
    if application.status == ApplicationTracker.Status.INTERESTED:
        application.status = ApplicationTracker.Status.PREPARING
        application.save(update_fields=["status", "updated_at"])
    return pack


@login_required
def generate_pack(request, pk):
    """Generate an application pack from an opportunity (POST only)."""
    opp = get_object_or_404(Opportunity, pk=pk, verified=True)
    if request.method != "POST":
        return redirect("opportunity_detail", pk=pk)
    application, _ = ApplicationTracker.objects.get_or_create(
        user=request.user, opportunity=opp)
    pack = _make_pack(request, application)
    messages.success(request, "Application pack generated. Review the "
                              "cover-letter draft before using it.")
    return redirect("pack_detail", pk=pack.pk)


@login_required
def generate_pack_for_application(request, app_pk):
    application = get_object_or_404(
        ApplicationTracker, pk=app_pk, user=request.user)
    if request.method != "POST":
        return redirect("applications")
    pack = _make_pack(request, application)
    messages.success(request, "Application pack generated. Review the "
                              "cover-letter draft before using it.")
    return redirect("pack_detail", pk=pack.pk)


@login_required
def pack_detail(request, pk):
    pack = get_object_or_404(
        ApplicationPack.objects.select_related(
            "application__opportunity", "application__user"),
        pk=pk, application__user=request.user)
    profile = _profile(request.user)
    if request.method == "POST":
        if "regenerate" in request.POST:
            built = build_pack(profile, pack.application.opportunity)
            pack.cover_letter = built["cover_letter"]
            pack.pack_text = built["text"]
            pack.save()
            messages.success(request, "Pack regenerated from your latest profile.")
        else:
            letter = request.POST.get("cover_letter", "").strip()
            if letter:
                pack.cover_letter = letter
                built = build_pack(profile, pack.application.opportunity,
                                   cover_letter=letter)
                pack.pack_text = built["text"]
                pack.save()
                messages.success(request, "Cover letter saved. The download "
                                          "now contains your edited version.")
        return redirect("pack_detail", pk=pack.pk)
    built = build_pack(profile, pack.application.opportunity,
                       cover_letter=pack.cover_letter)
    return render(request, "core/pack_detail.html", {
        "pack": pack, "opp": pack.application.opportunity,
        "application": pack.application, "built": built,
    })


@login_required
def pack_download(request, pk):
    pack = get_object_or_404(
        ApplicationPack, pk=pk, application__user=request.user)
    filename = f"application-pack-{pack.application.opportunity_id}.txt"
    response = HttpResponse(pack.pack_text,
                            content_type="text/plain; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


# ---------------------------------------------------------------- Phase 2.2

@login_required
def chat_api(request):
    """AJAX chat endpoint used by the Voice Call screen (and available to
    any future client). Accepts a JSON body {"question": "..."} or a normal
    form field, saves the exchange like the chat page does, and returns
    JSON. Answers are always in English, with official links included."""
    if request.method != "POST":
        return JsonResponse({"error": "Please send your question with POST."},
                            status=405)
    question = ""
    if request.content_type and "application/json" in request.content_type:
        try:
            question = str(json.loads(request.body or b"{}").get("question", ""))
        except (ValueError, UnicodeDecodeError):
            question = ""
    if not question:
        question = request.POST.get("question", "")
    question = question.strip()
    answer = maybe_rephrase(question, answer_question(question, user=request.user))
    message = ChatMessage.objects.create(
        user=request.user, question=question or "(empty question)", answer=answer)
    return JsonResponse({"id": message.id,
                         "question": message.question,
                         "answer": answer, "spoken": spoken_answer(answer)})


@login_required
def voice_call(request):
    """Voice Call screen: tap Call Assistant, speak the problem, and the
    assistant answers by voice (Web Speech API in the browser)."""
    return render(request, "core/call.html")


@login_required
def mobile_notifications(request):
    """Mobile Notifications page: Telegram status (never shows the token),
    step-by-step setup, and buttons to send a test message or all pending
    notifications right now. The token is read only from environment
    variables on the user's laptop; it is never accepted through this page."""
    generate_notifications(request.user)
    if request.method == "POST":
        action = request.POST.get("action", "")
        try:
            if action == "test":
                send_telegram_message(
                    "Hello! This is a test message from your AI Opportunity "
                    "Assistant. Scholarship, internship and job notifications "
                    "will now arrive directly on your mobile phone.")
                messages.success(
                    request, "Test message sent. Please check Telegram on "
                             "your mobile phone.")
            elif action == "send_pending":
                result = send_pending_notifications(user=request.user)
                if result["pending"] == 0:
                    messages.success(
                        request, "No new notifications to send. Everything "
                                 "has already been sent to your mobile.")
                elif result["failed"]:
                    messages.warning(
                        request, f"Sent {result['sent']} notification(s) to "
                                 f"your mobile, {result['failed']} failed. "
                                 "Please check your internet and try again.")
                else:
                    messages.success(
                        request, f"Sent {result['sent']} notification(s) to "
                                 "your mobile via Telegram.")
        except TelegramNotConfigured:
            messages.warning(
                request, "Telegram is not set up yet. Please follow the "
                         "steps on this page first, then try again.")
        except TelegramError as exc:
            messages.error(request, f"Could not send to Telegram: {exc}")
        return redirect("mobile_notifications")
    notes = Notification.objects.filter(user=request.user)
    return render(request, "core/mobile_notifications.html", {
        "telegram_configured": is_configured(),
        "pending_count": notes.filter(telegram_sent_at__isnull=True).count(),
        "sent_count": notes.filter(telegram_sent_at__isnull=False).count(),
    })


def auto_notify(request):
    """Automatic mobile alerts, called by a free external cron service.

    Protected by AUTO_NOTIFY_SECRET so only the owner's cron job can
    trigger it. Generates new/deadline notifications for every user
    and sends the pending ones to Telegram.
    """
    secret = getattr(settings, "AUTO_NOTIFY_SECRET", "")
    given = request.headers.get("X-Auto-Notify-Secret", "") or request.GET.get("key", "")
    if not secret or not hmac.compare_digest(given, secret):
        return JsonResponse({"ok": False, "error": "forbidden"}, status=403)
    from django.contrib.auth import get_user_model
    for user in get_user_model().objects.all():
        generate_notifications(user)
    try:
        result = send_pending_notifications()
    except TelegramNotConfigured:
        return JsonResponse({"ok": False, "error": "telegram not configured"}, status=503)
    return JsonResponse({"ok": True, **result})


# ---------------------------------------------------------------- FINAL

def _apply_context(request, opp, cover_letter=None):
    """Everything the Prepare & Submit page needs, checked live."""
    profile = _profile(request.user)
    have = latest_by_type(request.user)
    required = REQUIRED_BY_KIND.get(opp.kind, ["cv"])
    recommended = RECOMMENDED_BY_KIND.get(opp.kind, [])
    built = build_pack(profile, opp, cover_letter=cover_letter)
    application = ApplicationTracker.objects.filter(
        user=request.user, opportunity=opp).first()
    profile_percent, profile_missing = profile.completeness()
    return {
        "opp": opp, "profile": profile, "built": built,
        "application": application,
        "already_submitted": bool(application and application.submitted_at),
        "required_rows": [{"key": k, "label": LABELS[k], "doc": have.get(k),
                           "restricted": k in DocumentVault.RESTRICTED_TYPES}
                          for k in required],
        "recommended_rows": [{"key": k, "label": LABELS[k], "doc": have.get(k),
                              "restricted": k in DocumentVault.RESTRICTED_TYPES}
                             for k in recommended],
        "missing_required": [LABELS[k] for k in required if k not in have],
        "all_docs": list(DocumentVault.objects.filter(user=request.user)
                         .order_by("doc_type", "-uploaded_at")),
        "profile_percent": profile_percent, "profile_missing": profile_missing,
        "cover_letter": built["cover_letter"],
    }


@login_required
def apply_flow(request, pk):
    """Prepare & Submit: checklist -> documents -> cover letter ->
    consent -> big Submit button.

    HONEST DESIGN (also explained on the page): pressing Submit records
    the submission in THIS app, builds the complete downloadable pack
    (cover letter + selected documents), and then sends the user to the
    official website for the final step, because external portals need
    the user's own account and final click. CNIC/passport are included
    only if the user selects them AND ticks the consent box for this
    specific opportunity/institution. Nothing is ever uploaded to an
    external site automatically.
    """
    opp = get_object_or_404(Opportunity, pk=pk, verified=True)
    if request.method == "POST":
        cover_letter = request.POST.get("cover_letter", "").strip()
        ctx = _apply_context(request, opp, cover_letter=cover_letter or None)
        if ctx["already_submitted"]:
            messages.warning(
                request, "You have already submitted this application "
                         f"on {ctx['application'].submitted_at:%d %B %Y}. "
                         "Duplicate submission prevented - see it in "
                         "My Applications.")
            return redirect("apply_success", app_pk=ctx["application"].pk)
        if ctx["missing_required"]:
            messages.error(
                request, "Please upload the required document(s) first: "
                         + ", ".join(ctx["missing_required"])
                         + ". Use the Upload links below, then submit.")
            ctx["cover_letter"] = cover_letter or ctx["cover_letter"]
            return render(request, "core/apply.html", ctx)
        selected_ids = request.POST.getlist("include_document")
        selected = list(DocumentVault.objects.filter(
            user=request.user, pk__in=selected_ids))
        restricted_selected = [d for d in selected
                               if d.sensitivity == DocumentVault.Sensitivity.RESTRICTED]
        if restricted_selected and request.POST.get("restricted_consent") != "yes":
            names = ", ".join(sorted({d.get_doc_type_display()
                                      for d in restricted_selected}))
            messages.error(
                request, f"You selected restricted document(s): {names}. "
                         "Please tick the consent box for this opportunity "
                         "first, or untick those documents.")
            ctx["cover_letter"] = cover_letter or ctx["cover_letter"]
            ctx["selected_ids"] = {str(d.pk) for d in selected}
            return render(request, "core/apply.html", ctx)
        if not cover_letter:
            messages.error(request, "Please keep a cover letter in the box "
                                    "before submitting.")
            return render(request, "core/apply.html", ctx)
        # --- Submit: record it, build the pack, stamp consent. ---
        application, _ = ApplicationTracker.objects.get_or_create(
            user=request.user, opportunity=opp)
        built = build_pack(ctx["profile"], opp, cover_letter=cover_letter)
        included = "; ".join(
            f"{d.get_doc_type_display()}: {os.path.basename(d.file.name)}"
            for d in selected) or "No documents selected"
        pack_text = (built["text"]
                     + "\n\n6) SUBMISSION RECORD\n" + "-" * 55
                     + f"\nSubmitted in AI Opportunity Assistant: "
                       f"{timezone.now():%d %B %Y, %I:%M %p}"
                     + f"\nDocuments included: {included}"
                     + ("\nCNIC/passport consent: GIVEN by the user for "
                        f"{opp.organisation} ({opp.official_link}) only."
                        if restricted_selected else
                        "\nCNIC/passport consent: not given / not included.")
                     + "\nFinal step: complete the submission on the "
                       "official website with your own account.\n")
        ApplicationPack.objects.create(
            application=application, cover_letter=cover_letter,
            pack_text=pack_text)
        application.status = ApplicationTracker.Status.SUBMITTED
        application.submitted_at = timezone.now()
        application.included_documents = included
        if restricted_selected:
            application.restricted_consent_at = timezone.now()
        application.save()
        messages.success(
            request, "Application submitted and recorded. One last step: "
                     "complete the final submission on the official website.")
        return redirect("apply_success", app_pk=application.pk)
    return render(request, "core/apply.html", _apply_context(request, opp))


@login_required
def apply_success(request, app_pk):
    application = get_object_or_404(
        ApplicationTracker.objects.select_related("opportunity"),
        pk=app_pk, user=request.user)
    return render(request, "core/apply_success.html", {
        "application": application, "opp": application.opportunity,
        "pack": application.packs.first(),
    })


@login_required
def submission_zip(request, app_pk):
    """Downloadable ZIP: pack text + cover letter + selected documents.

    Restricted files are included only when consent was recorded for
    this application; otherwise they stay out of the ZIP completely.
    """
    application = get_object_or_404(
        ApplicationTracker.objects.select_related("opportunity"),
        pk=app_pk, user=request.user)
    pack = application.packs.first()
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("application-pack.txt",
                    pack.pack_text if pack else "No pack generated yet.")
        if pack:
            zf.writestr("cover-letter.txt", pack.cover_letter)
        included_names = application.included_documents or ""
        for doc in DocumentVault.objects.filter(user=request.user):
            base = os.path.basename(doc.file.name)
            if base not in included_names:
                continue
            if (doc.sensitivity == DocumentVault.Sensitivity.RESTRICTED
                    and not application.restricted_consent_at):
                continue  # never include restricted files without consent
            if doc.file and os.path.exists(doc.file.path):
                zf.write(doc.file.path, arcname=f"documents/{base}")
    buffer.seek(0)
    response = HttpResponse(buffer.read(), content_type="application/zip")
    response["Content-Disposition"] = (
        f'attachment; filename="application-{application.opportunity_id}.zip"')
    return response
