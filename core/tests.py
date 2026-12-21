import datetime
import io
import json
from unittest.mock import MagicMock, patch

from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from .models import ApplicationTracker, DocumentVault, Notification, Opportunity, Profile
from .services import generate_notifications


class Phase1Tests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("student", password="test-pass-123")
        Profile.objects.create(user=self.user, skills="Python, Django", interests="AI")
        self.opp = Opportunity.objects.create(
            kind="scholarship", title="AI Scholarship Test", organisation="Test University",
            country="Europe", deadline=timezone.localdate() + datetime.timedelta(days=5),
            funding_type="fully", funding_detail="Full funding",
            eligibility="Python and AI students", official_link="https://example.edu/scholarship",
            verified=True, source="Official page", last_verified=timezone.localdate(),
        )
        self.job = Opportunity.objects.create(
            kind="job", title="Python Developer Test", organisation="Test Co",
            country="Pakistan (Lahore)", deadline=None, funding_type="paid",
            eligibility="Python Django", official_link="https://example.pk/job",
            verified=True, source="Official page", last_verified=timezone.localdate(),
        )

    def test_register_creates_profile(self):
        response = self.client.post(reverse("register"), {
            "username": "newstudent", "email": "", "password1": "StrongPass123", "password2": "StrongPass123"})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Profile.objects.filter(user__username="newstudent").exists())

    def test_login_required_and_dashboard(self):
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)
        self.client.login(username="student", password="test-pass-123")
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "AI Scholarship Test")

    def test_list_filter_and_detail_match(self):
        self.client.login(username="student", password="test-pass-123")
        response = self.client.get(reverse("opportunity_list"), {"kind": "job", "country": "Pakistan"})
        self.assertContains(response, "Python Developer Test")
        self.assertNotContains(response, "AI Scholarship Test")
        detail = self.client.get(reverse("opportunity_detail", args=[self.opp.pk]))
        self.assertContains(detail, "match")
        self.assertContains(detail, "Fully funded")

    def test_notifications_deduped(self):
        generate_notifications(self.user)
        first = Notification.objects.filter(user=self.user).count()
        generate_notifications(self.user)
        self.assertEqual(Notification.objects.filter(user=self.user).count(), first)
        self.assertTrue(Notification.objects.filter(
            user=self.user, dedupe_key=f"opp-{self.opp.id}-deadline-7").exists())

    def test_chat_answers_from_database(self):
        self.client.login(username="student", password="test-pass-123")
        self.client.post(reverse("chat"), {"question": "jobs in Pakistan"})
        response = self.client.get(reverse("chat"))
        self.assertContains(response, "Python Developer Test")
        self.assertContains(response, "https://example.pk/job")

    def test_cnic_forced_restricted(self):
        self.client.login(username="student", password="test-pass-123")
        upload = SimpleUploadedFile("cnic.pdf", b"fake-test-file", content_type="application/pdf")
        self.client.post(reverse("documents"), {
            "name": "My CNIC", "doc_type": "cnic", "sensitivity": "normal",
            "file": upload, "consent_rule": DocumentVault.DEFAULT_CONSENT_RULE})
        doc = DocumentVault.objects.get(user=self.user, doc_type="cnic")
        self.assertEqual(doc.sensitivity, DocumentVault.Sensitivity.RESTRICTED)

    def test_submitted_requires_explicit_confirmation(self):
        app = ApplicationTracker.objects.create(user=self.user, opportunity=self.opp)
        self.client.login(username="student", password="test-pass-123")
        self.client.post(reverse("applications"),
                         {"application_id": app.pk, "status": "submitted_by_user", "notes": ""})
        app.refresh_from_db()
        self.assertNotEqual(app.status, "submitted_by_user")
        self.client.post(reverse("applications"), {
            "application_id": app.pk, "status": "submitted_by_user",
            "notes": "Submitted on official site", "confirm_submit": "yes"})
        app.refresh_from_db()
        self.assertEqual(app.status, "submitted_by_user")


class Phase11ChatTests(TestCase):
    """Chat must ALWAYS show a visible answer (the user's complaint)."""

    def setUp(self):
        self.user = User.objects.create_user("student", password="<redacted>")
        Profile.objects.create(user=self.user, skills="Python, Django", interests="AI")
        Opportunity.objects.create(
            kind="scholarship", title="AI Scholarship Test", organisation="Test University",
            country="Europe", deadline=timezone.localdate() + datetime.timedelta(days=5),
            funding_type="fully", eligibility="Python students",
            official_link="https://example.edu/scholarship", verified=True)
        Opportunity.objects.create(
            kind="job", title="Python Developer Test", organisation="Test Co",
            country="Pakistan (Lahore)", deadline=None, funding_type="paid",
            eligibility="Python Django", official_link="https://example.pk/job", verified=True)
        self.client.login(username="student", password="<redacted>")

    def test_chat_post_answers_visible_for_all_question_types(self):
        cases = [
            ("nearest deadlines", "AI Scholarship Test"),
            ("fully funded scholarships", "https://example.edu/scholarship"),
            ("jobs in Pakistan", "Python Developer Test"),
            ("Pakistan mein naukri hai?", "Python Developer Test"),
            ("koi ajeeb sa sawal xyz", "fully funded scholarships"),  # unknown -> examples
            ("", "example"),  # empty -> helpful reply, never silence
        ]
        for question, expected in cases:
            with self.subTest(question=question):
                response = self.client.post(reverse("chat"), {"question": question})
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, expected)
                self.assertContains(response, "latest-answer")

    def test_chat_page_has_voice_controls(self):
        response = self.client.get(reverse("chat"))
        self.assertContains(response, "mic-btn")
        self.assertContains(response, "SpeechRecognition")
        self.assertContains(response, "speechSynthesis")
        self.assertContains(response, "ur-PK")


def _fake_telegram_response():
    response = MagicMock()
    response.read.return_value = json.dumps({"ok": True, "result": {}}).encode()
    response.__enter__ = MagicMock(return_value=response)
    response.__exit__ = MagicMock(return_value=False)
    return response


@override_settings(TELEGRAM_BOT_TOKEN="test-token", TELEGRAM_CHAT_ID="12345")
class TelegramNotificationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("student", password="<redacted>")
        Profile.objects.create(user=self.user)
        self.opp = Opportunity.objects.create(
            kind="scholarship", title="AI Scholarship Test", organisation="Test University",
            country="Europe", deadline=timezone.localdate() + datetime.timedelta(days=5),
            funding_type="fully", eligibility="Python students",
            official_link="https://example.edu/scholarship", verified=True)

    def test_send_notifications_sends_and_marks_then_dedupes(self):
        with patch("core.telegram.urlrequest.urlopen",
                   return_value=_fake_telegram_response()) as mock_open:
            out = io.StringIO()
            call_command("send_notifications", stdout=out)
            self.assertIn("Sent", out.getvalue())
            self.assertGreater(mock_open.call_count, 0)
            # The request must go to Telegram with our chat id in the body.
            request = mock_open.call_args[0][0]
            self.assertIn("api.telegram.org", request.full_url)
            self.assertIn(b"chat_id=12345", request.data)
            sent_count = Notification.objects.filter(
                user=self.user, telegram_sent_at__isnull=False).count()
            self.assertGreater(sent_count, 0)
            # Second run: nothing new, no duplicate mobile messages.
            mock_open.reset_mock()
            out2 = io.StringIO()
            call_command("send_notifications", stdout=out2)
            self.assertEqual(mock_open.call_count, 0)
            self.assertIn("No new notifications", out2.getvalue())

    def test_test_telegram_command(self):
        with patch("core.telegram.urlrequest.urlopen",
                   return_value=_fake_telegram_response()):
            out = io.StringIO()
            call_command("test_telegram", stdout=out)
            self.assertIn("Test message sent", out.getvalue())


@override_settings(TELEGRAM_BOT_TOKEN="", TELEGRAM_CHAT_ID="")
class TelegramNotConfiguredTests(TestCase):
    def test_commands_explain_setup_instead_of_crashing(self):
        user = User.objects.create_user("student", password="<redacted>")
        Opportunity.objects.create(
            kind="job", title="Python Developer Test", organisation="Test Co",
            country="Pakistan", deadline=None, funding_type="paid",
            eligibility="Python", official_link="https://example.pk/job", verified=True)
        for command in ("test_telegram", "send_notifications"):
            with self.subTest(command=command):
                out = io.StringIO()
                call_command(command, stdout=out)  # must not raise
                self.assertIn("BotFather", out.getvalue())


class Phase2Tests(TestCase):
    """Phase 2: packs, verification queue, smarter chat, calendar,
    profile completeness, Ollama fallback, English-only site, Send button."""

    def setUp(self):
        self.user = User.objects.create_user("student", password="<redacted>")
        Profile.objects.create(user=self.user, full_name="Test Student",
                               skills="Python, Django", interests="AI")
        today = timezone.localdate()
        self.opp = Opportunity.objects.create(
            kind="scholarship", title="AI Scholarship Test",
            organisation="Test University", country="Germany",
            deadline=today + datetime.timedelta(days=20),
            funding_type="fully", funding_detail="Tuition plus stipend",
            eligibility="Pakistani students. Python and AI. IELTS required.",
            official_link="https://example.edu/scholarship", verified=True)
        self.partial = Opportunity.objects.create(
            kind="scholarship", title="Partial Grant Test",
            organisation="Other University", country="Hungary",
            deadline=today + datetime.timedelta(days=10),
            funding_type="partially", eligibility="Students",
            official_link="https://example.edu/partial", verified=True)
        self.job = Opportunity.objects.create(
            kind="job", title="Python Developer Test", organisation="Test Co",
            country="Pakistan (Lahore)", deadline=None, funding_type="paid",
            eligibility="Python Django", official_link="https://example.pk/job",
            verified=True)
        self.client.login(username="student", password="<redacted>")

    # ---- Application pack ----
    def test_pack_generation_consent_and_download(self):
        response = self.client.post(reverse("generate_pack", args=[self.opp.pk]))
        self.assertEqual(response.status_code, 302)
        from .models import ApplicationPack
        pack = ApplicationPack.objects.get(application__user=self.user)
        self.assertEqual(pack.application.opportunity, self.opp)
        self.assertEqual(pack.application.status, "preparing")
        # Personalised draft + consent rules travel in the pack text.
        self.assertIn("Test Student", pack.cover_letter)
        self.assertIn("BS Software Engineering", pack.cover_letter)
        self.assertIn("NEVER be uploaded automatically", pack.pack_text)
        self.assertIn("final Submit yourself", pack.pack_text)
        self.assertIn("ELIGIBILITY CHECKLIST", pack.pack_text)
        self.assertIn("https://example.edu/scholarship", pack.pack_text)
        page = self.client.get(reverse("pack_detail", args=[pack.pk]))
        self.assertContains(page, "Eligibility checklist")
        self.assertContains(page, "Consent rule")
        download = self.client.get(reverse("pack_download", args=[pack.pk]))
        self.assertEqual(download.status_code, 200)
        self.assertIn("attachment", download["Content-Disposition"])
        self.assertIn(b"APPLICATION PACK", download.content)
        # Editing the cover letter updates the download.
        self.client.post(reverse("pack_detail", args=[pack.pk]),
                         {"cover_letter": "My own edited letter."})
        pack.refresh_from_db()
        self.assertIn("My own edited letter.", pack.pack_text)

    def test_pack_checklist_statuses(self):
        from .packs import build_pack
        profile = Profile.objects.get(user=self.user)
        built = build_pack(profile, self.opp)
        statuses = {label: status for label, status, _ in built["checklist"]}
        self.assertEqual(statuses["Skills match"], "met")
        self.assertEqual(statuses["Deadline"], "met")
        self.assertEqual(statuses["English test (IELTS/TOEFL)"], "unknown")
        self.assertTrue(any("Passport - RESTRICTED" in d
                            for d in built["documents"]))

    # ---- Verification queue ----
    def _lead_data(self, **overrides):
        data = {"kind": "scholarship", "title": "New Lead Scholarship",
                "organisation": "Lead University", "country": "Italy",
                "deadline": str(timezone.localdate() + datetime.timedelta(days=40)),
                "funding_type": "fully", "funding_detail": "",
                "eligibility": "Students",
                "official_link": "https://lead.example.edu/apply",
                "source_type": "university", "source": "University page"}
        data.update(overrides)
        return data

    def test_pending_hidden_until_verified(self):
        self.client.post(reverse("verification_queue"), self._lead_data())
        lead = Opportunity.objects.get(title="New Lead Scholarship")
        self.assertEqual(lead.verification_status, "pending")
        self.assertFalse(lead.verified)
        # Hidden from list and chat while pending.
        listing = self.client.get(reverse("opportunity_list"))
        self.assertNotContains(listing, "New Lead Scholarship")
        chat = self.client.post(reverse("chat"),
                                {"question": "scholarships in Italy"})
        self.assertNotContains(chat, "New Lead Scholarship")
        # Verify it: now visible everywhere.
        self.client.post(reverse("verification_queue"), {"verify_id": lead.pk})
        lead.refresh_from_db()
        self.assertTrue(lead.verified)
        self.assertEqual(lead.verification_status, "verified")
        listing = self.client.get(reverse("opportunity_list"))
        self.assertContains(listing, "New Lead Scholarship")
        chat = self.client.post(reverse("chat"),
                                {"question": "scholarships in Italy"})
        self.assertContains(chat, "New Lead Scholarship")

    def test_blog_lead_cannot_be_verified_and_https_required(self):
        self.client.post(reverse("verification_queue"), self._lead_data(
            title="Blog Lead", official_link="https://facebook.com/somepost",
            source_type="social"))
        lead = Opportunity.objects.get(title="Blog Lead")
        self.client.post(reverse("verification_queue"), {"verify_id": lead.pk})
        lead.refresh_from_db()
        self.assertFalse(lead.verified)  # lead only, not official
        response = self.client.post(reverse("verification_queue"), self._lead_data(
            title="Http Lead", official_link="http://example.edu/x"))
        self.assertContains(response, "must start with https")
        self.assertFalse(Opportunity.objects.filter(title="Http Lead").exists())

    def test_duplicate_warning_then_confirm(self):
        response = self.client.post(reverse("verification_queue"), self._lead_data(
            title="AI Scholarship Test Copy",
            official_link="https://example.edu/scholarship"))
        self.assertContains(response, "Possible duplicate")
        self.assertFalse(Opportunity.objects.filter(
            title="AI Scholarship Test Copy").exists())
        self.client.post(reverse("verification_queue"), self._lead_data(
            title="AI Scholarship Test Copy",
            official_link="https://example.edu/scholarship",
            confirm_duplicate="yes"))
        self.assertTrue(Opportunity.objects.filter(
            title="AI Scholarship Test Copy").exists())

    def test_rejected_stays_hidden(self):
        self.client.post(reverse("verification_queue"), self._lead_data())
        lead = Opportunity.objects.get(title="New Lead Scholarship")
        self.client.post(reverse("verification_queue"), {"reject_id": lead.pk})
        lead.refresh_from_db()
        self.assertEqual(lead.verification_status, "rejected")
        # (The flash message mentions the title; the card must not appear.)
        self.assertNotContains(self.client.get(reverse("opportunity_list")),
                               ">New Lead Scholarship</a>")

    # ---- Smarter chat (English answers, Roman Urdu understood) ----
    def test_new_chat_intents(self):
        cases = [
            ("best matches for me", "Best matches for your profile"),
            ("mere liye best kya hai?", "Best matches for your profile"),
            ("aaj kya naya hai?", "verified opportunities"),
            ("how many scholarships are there?", "open verified scholarships"),
            ("kitni scholarships hain?", "open verified scholarships"),
            ("scholarships in Germany", "AI Scholarship Test"),
            ("scholarships in Canada", "None found in the verified database"),
            ("deadlines this month", "Deadlines this month"),
            ("fully funded vs partially funded difference",
             "Fully funded vs partially funded"),
            ("apply kaise karoon?", "Generate Application Pack"),
            ("how do I apply?", "final Submit yourself"),
        ]
        for question, expected in cases:
            with self.subTest(question=question):
                response = self.client.post(reverse("chat"),
                                            {"question": question})
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, expected)

    def test_chat_answers_are_english_only(self):
        from .services import answer_question
        for question in ("mere liye best", "aaj kya naya hai",
                         "kitni scholarships hain", "apply kaise karoon",
                         "koi ajeeb sawal"):
            answer = answer_question(question, user=self.user)
            for roman in ("aap ", "mein ", "karein", "jawab", "lazmi",
                          "ijazat", "maazrat"):
                self.assertNotIn(roman, answer.lower(),
                                 f"{question!r} answer contains {roman!r}")

    def test_send_button_visible_with_label(self):
        response = self.client.get(reverse("chat"))
        self.assertContains(response, 'id="send-btn"')
        self.assertContains(response, "<span>Send</span>")

    # ---- Calendar + profile completeness ----
    def test_calendar_groups_by_month_and_filters(self):
        response = self.client.get(reverse("deadline_calendar"))
        self.assertContains(response, "AI Scholarship Test")
        month_label = self.opp.deadline.strftime("%B %Y")
        self.assertContains(response, month_label)
        self.assertContains(response, "No deadline stated")
        filtered = self.client.get(reverse("deadline_calendar"),
                                   {"kind": "job"})
        self.assertNotContains(filtered, "AI Scholarship Test")

    def test_profile_completeness_meter_on_dashboard(self):
        profile = Profile.objects.get(user=self.user)
        percent, missing = profile.completeness()
        self.assertIn("CGPA", missing)  # not set in setUp
        self.assertLess(percent, 100)
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "Profile completeness")
        self.assertContains(response, "CGPA")
        profile.cgpa = "3.50"
        profile.save()
        percent, missing = profile.completeness()
        self.assertEqual(percent, 100)
        self.assertEqual(missing, [])

    # ---- Ollama hook ----
    @override_settings(OLLAMA_URL="", OLLAMA_MODEL="")
    def test_ollama_absent_falls_back_silently(self):
        from .ollama import maybe_rephrase
        self.assertEqual(maybe_rephrase("q", "Grounded answer https://x.edu"),
                         "Grounded answer https://x.edu")

    @override_settings(OLLAMA_URL="http://127.0.0.1:11434",
                       OLLAMA_MODEL="qwen2.5-coder:3b")
    def test_ollama_unreachable_falls_back(self):
        from .ollama import maybe_rephrase
        with patch("core.ollama.urllib.request.urlopen",
                   side_effect=OSError("connection refused")):
            self.assertEqual(maybe_rephrase("q", "Original answer"),
                             "Original answer")

    @override_settings(OLLAMA_URL="http://127.0.0.1:11434",
                       OLLAMA_MODEL="qwen2.5-coder:3b")
    def test_ollama_rephrase_keeps_links_or_is_rejected(self):
        from .ollama import maybe_rephrase
        grounded = "Apply here: https://example.edu/scholarship"
        good = MagicMock()
        good.read.return_value = json.dumps(
            {"response": "Please apply here: https://example.edu/scholarship"}
        ).encode()
        good.__enter__ = MagicMock(return_value=good)
        good.__exit__ = MagicMock(return_value=False)
        with patch("core.ollama.urllib.request.urlopen", return_value=good):
            self.assertIn("Please apply here",
                          maybe_rephrase("q", grounded))
        bad = MagicMock()
        bad.read.return_value = json.dumps(
            {"response": "Apply somewhere nice!"}).encode()
        bad.__enter__ = MagicMock(return_value=bad)
        bad.__exit__ = MagicMock(return_value=False)
        with patch("core.ollama.urllib.request.urlopen", return_value=bad):
            # Link dropped by the model -> keep the grounded answer.
            self.assertEqual(maybe_rephrase("q", grounded), grounded)


class Phase22CallTests(TestCase):
    """Phase 2.2: Voice Call screen + AJAX chat endpoint."""

    def setUp(self):
        self.user = User.objects.create_user("student", password="StrongPass123")
        Profile.objects.create(user=self.user, skills="Python, Django", interests="AI")
        Opportunity.objects.create(
            kind="scholarship", title="AI Scholarship Test", organisation="Test University",
            country="Europe", deadline=timezone.localdate() + datetime.timedelta(days=5),
            funding_type="fully", eligibility="Python students",
            official_link="https://example.edu/scholarship", verified=True)
        Opportunity.objects.create(
            kind="job", title="Python Developer Test", organisation="Test Co",
            country="Pakistan (Lahore)", deadline=None, funding_type="paid",
            eligibility="Python Django", official_link="https://example.pk/job",
            verified=True)
        self.client.login(username="student", password="StrongPass123")

    def test_call_page_and_buttons_present(self):
        response = self.client.get(reverse("voice_call"))
        self.assertEqual(response.status_code, 200)
        for marker in ("Start Call", "End Call", "call-status", "call-transcript",
                       "mute-btn", "SpeechRecognition", "speechSynthesis",
                       "Listening", "Speaking", "Thinking", "ur-PK", "en-US",
                       "Call Assistant"):
            self.assertContains(response, marker)
        # Prominent Call Assistant button on dashboard, chat and topbar/sidebar.
        for url_name in ("dashboard", "chat"):
            page = self.client.get(reverse(url_name))
            self.assertContains(page, "Call Assistant")
            self.assertContains(page, reverse("voice_call"))

    def test_chat_api_json_answers_english_with_links(self):
        response = self.client.post(
            reverse("chat_api"),
            data=json.dumps({"question": "jobs in Pakistan"}),
            content_type="application/json")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("Python Developer Test", data["answer"])
        self.assertIn("https://example.pk/job", data["answer"])
        # Roman Urdu question understood, answer still English.
        response = self.client.post(
            reverse("chat_api"),
            data=json.dumps({"question": "mere liye best kya hai?"}),
            content_type="application/json")
        answer = response.json()["answer"]
        self.assertTrue(answer.strip())
        self.assertNotIn("aap ke liye", answer.lower())
        # Form-encoded fallback also works (typed question during call).
        response = self.client.post(reverse("chat_api"),
                                    {"question": "nearest deadlines"})
        self.assertIn("AI Scholarship Test", response.json()["answer"])
        # Empty question still gets a helpful answer, never silence.
        response = self.client.post(
            reverse("chat_api"), data=json.dumps({"question": ""}),
            content_type="application/json")
        self.assertTrue(response.json()["answer"].strip())

    def test_chat_api_requires_login_and_post(self):
        self.client.logout()
        self.assertEqual(self.client.post(
            reverse("chat_api"), data="{}", content_type="application/json"
        ).status_code, 302)
        self.client.login(username="student", password="StrongPass123")
        self.assertEqual(self.client.get(reverse("chat_api")).status_code, 405)


@override_settings(TELEGRAM_BOT_TOKEN="test-token-123", TELEGRAM_CHAT_ID="12345")
class Phase22MobileNotificationTests(TestCase):
    """Phase 2.2: Mobile Notifications page buttons (mocked Telegram)."""

    def setUp(self):
        self.user = User.objects.create_user("student", password="StrongPass123")
        Profile.objects.create(user=self.user)
        Opportunity.objects.create(
            kind="scholarship", title="AI Scholarship Test", organisation="Test University",
            country="Europe", deadline=timezone.localdate() + datetime.timedelta(days=5),
            funding_type="fully", eligibility="Python students",
            official_link="https://example.edu/scholarship", verified=True)
        self.client.login(username="student", password="StrongPass123")

    def test_page_shows_connected_status_without_token(self):
        response = self.client.get(reverse("mobile_notifications"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Connected")
        self.assertContains(response, "Send test notification")
        self.assertContains(response, "Send pending notifications now")
        self.assertContains(response, "BotFather")
        self.assertNotContains(response, "test-token-123")

    def test_send_test_button(self):
        with patch("core.telegram.urlrequest.urlopen",
                   return_value=_fake_telegram_response()) as mock_open:
            response = self.client.post(reverse("mobile_notifications"),
                                        {"action": "test"}, follow=True)
            self.assertEqual(mock_open.call_count, 1)
            self.assertContains(response, "Test message sent")

    def test_send_pending_button_marks_sent(self):
        with patch("core.telegram.urlrequest.urlopen",
                   return_value=_fake_telegram_response()):
            response = self.client.post(reverse("mobile_notifications"),
                                        {"action": "send_pending"}, follow=True)
            self.assertContains(response, "Sent")
            self.assertGreater(Notification.objects.filter(
                user=self.user, telegram_sent_at__isnull=False).count(), 0)


@override_settings(TELEGRAM_BOT_TOKEN="", TELEGRAM_CHAT_ID="")
class Phase22MobileNotConfiguredTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("student", password="StrongPass123")
        Profile.objects.create(user=self.user)
        self.client.login(username="student", password="StrongPass123")

    def test_page_explains_setup_and_buttons_do_not_crash(self):
        response = self.client.get(reverse("mobile_notifications"))
        self.assertContains(response, "Not set up yet")
        self.assertContains(response, "setx TELEGRAM_BOT_TOKEN")
        for action in ("test", "send_pending"):
            with self.subTest(action=action):
                response = self.client.post(
                    reverse("mobile_notifications"), {"action": action},
                    follow=True)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "not set up yet")


import os as _os
import tempfile as _tempfile
import zipfile as _zipfile
from django.conf import settings as _settings


@override_settings(MEDIA_ROOT=_tempfile.mkdtemp())
class FinalVersionTests(TestCase):
    """FINAL: document slots, Prepare & Submit, consent, duplicate guard,
    RUN.bat, and a smoke audit of every page."""

    def setUp(self):
        self.user = User.objects.create_user("finalstudent", password="x")
        Profile.objects.create(user=self.user, full_name="Test Student",
                               cgpa="3.50", skills="Python, Django", interests="AI")
        self.client.force_login(self.user)
        self.opp = Opportunity.objects.create(
            kind="scholarship", title="Final Scholarship", organisation="Final University",
            country="Europe", deadline=timezone.localdate() + datetime.timedelta(days=60),
            funding_type="fully", eligibility="Python students from Pakistan",
            official_link="https://example.edu/final", verified=True,
            source="Official page", last_verified=timezone.localdate())

    def _upload(self, doc_type, name="doc.pdf", content=b"%PDF-fake"):
        return self.client.post(reverse("documents"), {
            "name": name, "doc_type": doc_type, "sensitivity": "normal",
            "file": SimpleUploadedFile(name, content, content_type="application/pdf"),
            "consent_rule": "Ask me first."})

    def test_document_slots_show_missing_and_uploaded(self):
        response = self.client.get(reverse("documents"))
        for label in ["CV / Resume", "Transcript", "CNIC", "Passport",
                      "IELTS / English Test", "Recommendation Letter", "Missing"]:
            self.assertContains(response, label)
        self._upload("cv", "my-cv.pdf")
        response = self.client.get(reverse("documents"))
        self.assertContains(response, "Uploaded")
        self.assertContains(response, "Document completeness: 12%")

    def test_upload_replaces_slot_and_validates_type_and_size(self):
        self._upload("cv", "cv1.pdf")
        self._upload("cv", "cv2.pdf")
        self.assertEqual(DocumentVault.objects.filter(user=self.user, doc_type="cv").count(), 1)
        bad = self.client.post(reverse("documents"), {
            "name": "evil", "doc_type": "cv", "sensitivity": "normal",
            "file": SimpleUploadedFile("evil.exe", b"x"), "consent_rule": ""})
        self.assertContains(bad, "Only PDF, JPG, PNG, DOC or DOCX")
        big = self.client.post(reverse("documents"), {
            "name": "big", "doc_type": "cv", "sensitivity": "normal",
            "file": SimpleUploadedFile("big.pdf", b"x" * (10 * 1024 * 1024 + 1)),
            "consent_rule": ""})
        self.assertContains(big, "larger than 10 MB")

    def test_document_view_download_delete_and_ownership(self):
        self._upload("cnic", "cnic.pdf")
        doc = DocumentVault.objects.get(user=self.user, doc_type="cnic")
        self.assertEqual(doc.sensitivity, "restricted")
        self.assertEqual(self.client.get(reverse("document_view", args=[doc.pk])).status_code, 200)
        dl = self.client.get(reverse("document_download", args=[doc.pk]))
        self.assertIn("attachment", dl["Content-Disposition"])
        other = User.objects.create_user("other", password="x")
        self.client.force_login(other)
        self.assertEqual(self.client.get(reverse("document_view", args=[doc.pk])).status_code, 404)
        self.client.force_login(self.user)
        self.client.post(reverse("document_delete", args=[doc.pk]))
        self.assertFalse(DocumentVault.objects.filter(pk=doc.pk).exists())

    def test_submit_blocked_when_required_documents_missing(self):
        response = self.client.post(reverse("apply_flow", args=[self.opp.pk]),
                                    {"cover_letter": "Dear committee..."})
        self.assertContains(response, "upload the required document")
        self.assertFalse(ApplicationTracker.objects.filter(
            user=self.user, submitted_at__isnull=False).exists())

    def test_submit_requires_consent_for_restricted_document(self):
        self._upload("cv", "cv.pdf"); self._upload("transcript", "tr.pdf")
        self._upload("cnic", "cnic.pdf")
        cnic = DocumentVault.objects.get(user=self.user, doc_type="cnic")
        response = self.client.post(reverse("apply_flow", args=[self.opp.pk]), {
            "cover_letter": "Dear committee, I apply...",
            "include_document": [str(cnic.pk)]})
        self.assertContains(response, "tick the consent box")
        self.assertFalse(ApplicationTracker.objects.filter(
            user=self.user, submitted_at__isnull=False).exists())

    def test_submit_end_to_end_with_consent_and_duplicate_guard(self):
        self._upload("cv", "cv.pdf"); self._upload("transcript", "tr.pdf")
        self._upload("cnic", "cnic.pdf")
        docs = list(DocumentVault.objects.filter(user=self.user))
        response = self.client.post(reverse("apply_flow", args=[self.opp.pk]), {
            "cover_letter": "Dear committee, I apply with Python and Django...",
            "include_document": [str(d.pk) for d in docs],
            "restricted_consent": "yes"})
        app = ApplicationTracker.objects.get(user=self.user, opportunity=self.opp)
        self.assertRedirects(response, reverse("apply_success", args=[app.pk]))
        self.assertEqual(app.status, "submitted_by_user")
        self.assertIsNotNone(app.submitted_at)
        self.assertIsNotNone(app.restricted_consent_at)
        success = self.client.get(reverse("apply_success", args=[app.pk]))
        self.assertContains(success, "Application submitted successfully")
        self.assertContains(success, "Complete final submission on official website")
        z = self.client.get(reverse("submission_zip", args=[app.pk]))
        names = _zipfile.ZipFile(io.BytesIO(z.content)).namelist()
        self.assertIn("application-pack.txt", names)
        self.assertIn("cover-letter.txt", names)
        self.assertTrue(any(n.endswith("cnic.pdf") for n in names))
        again = self.client.post(reverse("apply_flow", args=[self.opp.pk]),
                                 {"cover_letter": "again"})
        self.assertRedirects(again, reverse("apply_success", args=[app.pk]))
        self.assertEqual(ApplicationTracker.objects.filter(
            user=self.user, opportunity=self.opp).count(), 1)

    def test_submit_without_restricted_needs_no_consent(self):
        self._upload("cv", "cv.pdf"); self._upload("transcript", "tr.pdf")
        cv = DocumentVault.objects.get(user=self.user, doc_type="cv")
        response = self.client.post(reverse("apply_flow", args=[self.opp.pk]), {
            "cover_letter": "Dear committee...", "include_document": [str(cv.pk)]})
        app = ApplicationTracker.objects.get(user=self.user, opportunity=self.opp)
        self.assertRedirects(response, reverse("apply_success", args=[app.pk]))
        self.assertIsNone(app.restricted_consent_at)

    def test_run_bat_and_start_here_exist(self):
        bat = _os.path.join(_settings.BASE_DIR, "RUN.bat")
        self.assertTrue(_os.path.exists(bat))
        text = open(bat, encoding="utf-8", errors="ignore").read()
        for needle in ["venv", "pip install -r requirements.txt", "migrate",
                       "seed_opportunities", "127.0.0.1:8000", "runserver"]:
            self.assertIn(needle, text)
        self.assertTrue(_os.path.exists(
            _os.path.join(_settings.BASE_DIR, "START_HERE.txt")))

    def test_every_page_loads(self):
        self._upload("cv", "cv.pdf"); self._upload("transcript", "tr.pdf")
        self.client.post(reverse("apply_flow", args=[self.opp.pk]),
                         {"cover_letter": "Dear committee..."})
        app = ApplicationTracker.objects.get(user=self.user, opportunity=self.opp)
        pack = app.packs.first()
        urls = [reverse("dashboard"), reverse("profile_edit"),
                reverse("opportunity_list"), reverse("opportunity_detail", args=[self.opp.pk]),
                reverse("apply_flow", args=[self.opp.pk]),
                reverse("apply_success", args=[app.pk]),
                reverse("applications"), reverse("notifications"),
                reverse("documents"), reverse("chat"), reverse("voice_call"),
                reverse("mobile_notifications"), reverse("deadline_calendar"),
                reverse("verification_queue"), reverse("pack_detail", args=[pack.pk])]
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        detail = self.client.get(reverse("opportunity_detail", args=[self.opp.pk]))
        self.assertContains(detail, "Prepare &amp; Submit")


class CompleteEditionTests(TestCase):
    """COMPLETE EDITION v1.1: warm non-blue theme, separate
    Scholarships/Internships/Jobs sections, sound+voice notification
    polling, unmissable Call Assistant, version badge."""

    def setUp(self):
        self.user = User.objects.create_user("complete", password="test-pass-123")
        Profile.objects.create(user=self.user, full_name="Test Student",
                               cgpa="3.50", skills="Python, Django", interests="AI")
        self.client.force_login(self.user)
        future = timezone.localdate() + datetime.timedelta(days=60)
        self.sch = Opportunity.objects.create(
            kind="scholarship", title="Complete Scholarship", organisation="Uni A",
            country="Europe", deadline=future, funding_type="fully",
            eligibility="Python students", official_link="https://example.edu/sch",
            verified=True, verification_status="verified",
            source="Official page", last_verified=timezone.localdate())
        self.intern = Opportunity.objects.create(
            kind="internship", title="Complete Internship", organisation="Org B",
            country="Remote", deadline=future, funding_type="paid",
            eligibility="Django students", official_link="https://example.org/int",
            verified=True, verification_status="verified",
            source="Official page", last_verified=timezone.localdate())
        self.job = Opportunity.objects.create(
            kind="job", title="Complete Job", organisation="Company C",
            country="Pakistan", deadline=future, funding_type="paid",
            eligibility="Python developer", official_link="https://example.com/job",
            verified=True, verification_status="verified",
            source="Employer page", last_verified=timezone.localdate())

    def test_separate_sections_only_show_their_kind(self):
        r = self.client.get(reverse("scholarships"))
        self.assertContains(r, "Complete Scholarship")
        self.assertNotContains(r, "Complete Internship")
        self.assertNotContains(r, "Complete Job")
        self.assertContains(r, "https://example.edu/sch")
        r = self.client.get(reverse("internships"))
        self.assertContains(r, "Complete Internship")
        self.assertNotContains(r, "Complete Scholarship")
        r = self.client.get(reverse("jobs"))
        self.assertContains(r, "Complete Job")
        self.assertNotContains(r, "Complete Scholarship")
        r = self.client.get(reverse("opportunity_list"))
        for title in ("Complete Scholarship", "Complete Internship", "Complete Job"):
            self.assertContains(r, title)

    def test_menu_sections_counts_and_version_badge(self):
        r = self.client.get(reverse("dashboard"))
        for label in ("Scholarships", "Internships", "Jobs",
                      "All Opportunities", "Complete Edition v1.2"):
            self.assertContains(r, label)
        self.assertContains(r, reverse("scholarships"))
        self.assertContains(r, reverse("jobs"))

    def test_call_button_everywhere_and_floating(self):
        for name in ("dashboard", "scholarships", "jobs", "chat",
                     "documents", "notifications"):
            r = self.client.get(reverse(name))
            self.assertContains(r, "floating-call", msg_prefix=name)
            self.assertContains(r, "Call Assistant", msg_prefix=name)
            self.assertContains(r, reverse("voice_call"), msg_prefix=name)

    def test_sound_voice_toggles_and_polling_markup(self):
        r = self.client.get(reverse("dashboard"))
        for marker in ('id="sound-toggle"', 'id="voice-toggle"',
                       "oaChime", "oaSpeak", "setInterval(poll, 30000)",
                       reverse("notifications_api")):
            self.assertContains(r, marker)
        r = self.client.get(reverse("notifications"))
        self.assertContains(r, 'id="test-sound-btn"')
        self.assertContains(r, "Test sound")

    def test_notifications_api_returns_new_alerts(self):
        r = self.client.get(reverse("notifications_api"))
        data = r.json()
        titles = [n["title"] for n in data["notifications"]]
        self.assertTrue(any("New Scholarship: Complete Scholarship" in t for t in titles))
        self.assertTrue(any("New Job: Complete Job" in t for t in titles))
        kinds = {n["kind"] for n in data["notifications"]}
        self.assertEqual(kinds, {"scholarship", "internship", "job"})
        first = data["notifications"][0]
        self.assertIn("/opportunities/", first["url"])
        self.assertTrue(first["official_link"].startswith("https://"))
        # since=latest -> nothing new (no repeat chime)
        r2 = self.client.get(reverse("notifications_api"),
                             {"since": data["latest_id"]})
        self.assertEqual(r2.json()["notifications"], [])
        self.assertGreaterEqual(data["unread_count"], 3)

    def test_verifying_opportunity_notifies_all_users(self):
        other = User.objects.create_user("other2", password="test-pass-123")
        Profile.objects.create(user=other)
        lead = Opportunity.objects.create(
            kind="scholarship", title="Brand New Scholarship",
            organisation="Uni D", country="Germany",
            deadline=timezone.localdate() + datetime.timedelta(days=90),
            funding_type="fully", eligibility="Students",
            official_link="https://example.edu/new", verified=False,
            verification_status="pending", submitted_by=self.user)
        self.assertFalse(Notification.objects.filter(
            opportunity=lead).exists())
        self.client.post(reverse("verification_queue"),
                         {"verify_id": lead.pk, "notes": "checked"})
        lead.refresh_from_db()
        self.assertTrue(lead.verified)
        for u in (self.user, other):
            self.assertTrue(Notification.objects.filter(
                user=u, opportunity=lead,
                title__startswith="New Scholarship").exists())
        # and it now appears in the Scholarships section only
        self.assertContains(self.client.get(reverse("scholarships")),
                            "Brand New Scholarship")
        self.assertNotContains(self.client.get(reverse("jobs")),
                               "Brand New Scholarship")

    def test_login_page_version_badge_and_warm_theme(self):
        self.client.logout()
        r = self.client.get(reverse("login"))
        self.assertContains(r, "Complete Edition v1.2")
        from django.contrib.staticfiles import finders
        css_path = finders.find("core/style.css")
        with open(css_path) as fh:
            css = fh.read()
        self.assertNotIn("#2563eb", css)   # old dominant blue gone
        self.assertNotIn("#1d4ed8", css)
        self.assertIn("#fdf6ec", css)      # cream background
        self.assertIn("#059669", css)      # emerald primary
        self.assertIn(".floating-call", css)


class CallListeningFixTests(TestCase):
    """v1.1: Call Assistant must listen, not echo its own prompts."""

    def setUp(self):
        self.user = User.objects.create_user("caller", password="pass12345")
        Profile.objects.create(user=self.user, skills="Python, Django")
        future = timezone.localdate() + datetime.timedelta(days=20)
        Opportunity.objects.create(
            kind="scholarship", title="Voice Scholarship", organisation="Uni V",
            country="Germany", deadline=future, funding_type="fully",
            eligibility="Students", official_link="https://example.edu/voice",
            verified=True)
        Opportunity.objects.create(
            kind="job", title="Voice Job", organisation="Co V",
            country="Pakistan (Lahore)", deadline=None, funding_type="paid",
            eligibility="Python", official_link="https://example.pk/voice",
            verified=True)
        self.client.force_login(self.user)

    def test_call_page_echo_guards_present(self):
        r = self.client.get(reverse("voice_call"))
        for marker in (
            "pause-before-speak", "stopRecognition();                 // pause-before-speak",
            "RESUME_DELAY_MS = 600", "isEchoOfAssistant", "ECHO_WINDOW_MS",
            "isNoise", "confidence < 0.45",
            "Sorry, I did not hear that clearly. Please say it again.",
            'id="you-said"', "You said:", 'id="ptt-btn"', "Tap to speak",
            "window.oaInCall = true",
            'value="ur-PK" selected', "oa-call-lang-v2",
            "Hello, I am listening. Please ask your question.",
        ):
            self.assertContains(r, marker)
        # Old long spoken greeting with examples must be gone.
        self.assertNotContains(r, "Please tell me your problem, for example")
        # Notification voice is silenced during a call.
        self.assertContains(r, "if (window.oaInCall) return;")

    def test_spoken_answer_is_short(self):
        from .services import spoken_answer
        long_answer = ("Fully funded scholarships (verified, deadline open):\n"
                       "- Voice Scholarship | Uni V | Germany | Fully funded | "
                       "deadline: 2027-01-01 | https://example.edu/voice\n"
                       "- Other | Uni W | Italy | Fully funded | "
                       "deadline: 2027-02-01 | https://example.edu/other\n"
                       "Always open the official link and confirm.")
        spoken = spoken_answer(long_answer)
        self.assertIn("I found 2", spoken)
        self.assertIn("Voice Scholarship", spoken)
        self.assertNotIn("http", spoken)
        self.assertLess(len(spoken), 320)

    def test_chat_api_returns_spoken_field(self):
        r = self.client.post(reverse("chat_api"),
                             data=json.dumps({"question": "scholarships"}),
                             content_type="application/json")
        data = r.json()
        self.assertIn("Voice Scholarship", data["answer"])
        self.assertIn("spoken", data)
        self.assertNotIn("http", data["spoken"])

    def test_roman_urdu_spoken_intents(self):
        cases = [
            ("scholarship ke liye apply kaise karoon?", "How to apply"),
            ("mujhe Pakistan mein naukri chahiye", "Jobs in Pakistan"),
            ("fully funded scholarship batao", "Fully funded scholarships"),
            ("sab se qareeb deadline konsi hai?", "Nearest deadlines"),
            ("documents kya kya chahiye?", "Documents you should prepare"),
            ("notification kaise aayega?", "Notifications work like this"),
            ("internship batao", "Internships"),
            ("اسکالرشپ بتاؤ", "Scholarships"),
            ("نوکری چاہیے", "Jobs"),
        ]
        for question, expected in cases:
            r = self.client.post(reverse("chat_api"),
                                 data=json.dumps({"question": question}),
                                 content_type="application/json")
            self.assertIn(expected, r.json()["answer"], question)

    def test_answer_strictly_to_the_point(self):
        r = self.client.post(reverse("chat_api"),
                             data=json.dumps(
                                 {"question": "fully funded scholarship kahan hai"}),
                             content_type="application/json")
        data = r.json()
        self.assertIn("Voice Scholarship", data["answer"])
        self.assertIn("Germany", data["answer"])
        self.assertIn("https://example.edu/voice", data["answer"])
        self.assertNotIn("Voice Job", data["answer"])
        self.assertNotIn("You can also ask", data["answer"])
        self.assertNotIn("Always open the official link", data["answer"])
        self.assertLessEqual(data["spoken"].count("."), 3)
        self.assertIn("Germany", data["spoken"])

    def test_unknown_question_short_clarification(self):
        r = self.client.post(reverse("chat_api"),
                             data=json.dumps({"question": "blorp zanzibar quux"}),
                             content_type="application/json")
        answer = r.json()["answer"]
        self.assertIn("did not understand", answer)
        self.assertLess(len(answer), 220)   # no long canned prompt list


class VisualBeautyV12Tests(TestCase):
    """v1.2: illustrated login, dashboard charts/rings/timeline,
    match rings + flags on cards, waveform, badge v1.2."""

    def setUp(self):
        self.user = User.objects.create_user("beauty", password="pass12345")
        Profile.objects.create(user=self.user, full_name="Beauty Student",
                               cgpa="3.50", skills="Python, Django", interests="AI")
        self.client.force_login(self.user)
        future = timezone.localdate() + datetime.timedelta(days=45)
        Opportunity.objects.create(
            kind="scholarship", title="Beauty Scholarship", organisation="Uni B",
            country="Germany", deadline=future, funding_type="fully",
            eligibility="Python students", official_link="https://example.edu/beauty",
            verified=True, verification_status="verified",
            source="Official page", last_verified=timezone.localdate())

    def test_login_illustrated_and_badge(self):
        self.client.logout()
        r = self.client.get(reverse("login"))
        for marker in ("auth-scene", "float-shape", "Complete Edition v1.2"):
            self.assertContains(r, marker)

    def test_dashboard_charts_rings_timeline(self):
        r = self.client.get(reverse("dashboard"))
        for marker in ("hero-art", "donut-wrap", "charts-card", "ring-wrap",
                       "timeline", "match-ring", "flag-chip",
                       "Complete Edition v1.2"):
            self.assertContains(r, marker)

    def test_cards_match_ring_flag_kind_accent(self):
        r = self.client.get(reverse("scholarships"))
        for marker in ("kind-scholarship", "match-ring", "flag-chip",
                       "stroke-dashoffset"):
            self.assertContains(r, marker)

    def test_chat_and_call_waveform(self):
        self.assertContains(self.client.get(reverse("chat")), 'class="wave"')
        self.assertContains(self.client.get(reverse("voice_call")), "call-wave")

    def test_flag_and_ring_filters(self):
        from core.templatetags.oa_extras import flag, ring_offset
        self.assertEqual(flag("Pakistan (Lahore)"), "\U0001F1F5\U0001F1F0")
        self.assertEqual(flag("Atlantis"), "\U0001F310")
        self.assertEqual(ring_offset(100), 0)
        self.assertEqual(ring_offset(0), 163.4)
