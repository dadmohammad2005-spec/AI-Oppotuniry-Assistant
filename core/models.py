"""Database models for AI Opportunity Assistant.

Design idea for viva: an Opportunity is only trusted when `verified` is
True and it has an official link. Documents have sensitivity levels, and
CNIC/passport are always "restricted" (never auto-uploaded). An
application can only become "submitted_by_user" through an explicit
user action in the view layer.
"""
from django.conf import settings
from django.db import models
from django.utils import timezone


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=120, blank=True)
    degree = models.CharField(max_length=120, default="BS Software Engineering")
    semester = models.PositiveSmallIntegerField(default=6)
    cgpa = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True)
    skills = models.CharField(max_length=300, default="Python, Django, Web Development",
                              help_text="Comma separated, e.g. Python, Django, SQL")
    country = models.CharField(max_length=80, default="Pakistan")
    interests = models.CharField(max_length=300, blank=True,
                                 help_text="Comma separated, e.g. AI, Data Engineering, Web")

    def skill_list(self):
        return [s.strip().lower() for s in self.skills.split(",") if s.strip()]

    def interest_list(self):
        return [s.strip().lower() for s in self.interests.split(",") if s.strip()]

    def completeness(self):
        """Return (percent, [missing field labels]) for dashboard prompts.

        Better profile = better match scores, so the dashboard shows a
        meter and tells the user exactly which fields to fill next.
        """
        checks = [
            ("Full name", bool(self.full_name.strip())),
            ("Degree", bool(self.degree.strip())),
            ("Semester", bool(self.semester)),
            ("CGPA", self.cgpa is not None),
            ("Skills", bool(self.skills.strip())),
            ("Country", bool(self.country.strip())),
            ("Interests", bool(self.interests.strip())),
        ]
        missing = [label for label, filled in checks if not filled]
        percent = round(100 * (len(checks) - len(missing)) / len(checks))
        return percent, missing

    def __str__(self):
        return f"Profile of {self.user.username}"


class Opportunity(models.Model):
    class Kind(models.TextChoices):
        SCHOLARSHIP = "scholarship", "Scholarship"
        INTERNSHIP = "internship", "Internship"
        JOB = "job", "Job"

    class Verification(models.TextChoices):
        PENDING = "pending", "Pending verification"
        VERIFIED = "verified", "Verified"
        REJECTED = "rejected", "Rejected"

    class SourceType(models.TextChoices):
        OFFICIAL = "official", "Official programme page"
        UNIVERSITY = "university", "University page"
        GOVERNMENT = "government", "Government page"
        EMPLOYER = "employer", "Employer page"
        BLOG = "blog", "Blog / article (lead only)"
        SOCIAL = "social", "Social media (lead only)"
        OTHER = "other", "Other"

    class Funding(models.TextChoices):
        FULLY = "fully", "Fully funded"
        PARTIALLY = "partially", "Partially funded"
        PAID = "paid", "Paid"
        UNPAID = "unpaid", "Unpaid"

    kind = models.CharField(max_length=20, choices=Kind.choices)
    title = models.CharField(max_length=250)
    organisation = models.CharField(max_length=200)
    country = models.CharField(max_length=120)
    deadline = models.DateField(null=True, blank=True, help_text="Leave empty if not stated")
    funding_type = models.CharField(max_length=20, choices=Funding.choices)
    funding_detail = models.TextField(blank=True)
    eligibility = models.TextField(blank=True)
    official_link = models.URLField(max_length=500)
    verified = models.BooleanField(default=False, help_text="True only after checking the official page")
    # Phase 2 verification queue: a lead starts as "pending" and only
    # becomes visible in the main list/chat/notifications after a human
    # checks the official page and marks it "verified". `verified` (bool)
    # is kept in sync in save() so all Phase 1 code keeps working.
    verification_status = models.CharField(
        max_length=20, choices=Verification.choices, default=Verification.PENDING)
    source = models.CharField(max_length=200, blank=True, help_text="Where this was found/verified")
    source_type = models.CharField(max_length=20, choices=SourceType.choices,
                                   default=SourceType.OFFICIAL)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="submitted_opportunities")
    verification_notes = models.TextField(blank=True)
    last_verified = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        # Keep the old boolean and the new status in sync, whichever
        # one the caller set (seed command sets verified=True, the
        # verification queue sets verification_status).
        if self.verification_status == self.Verification.VERIFIED:
            self.verified = True
        elif self.verification_status == self.Verification.REJECTED:
            self.verified = False
        elif self.verified and self._state.adding:
            self.verification_status = self.Verification.VERIFIED
        else:
            self.verified = False
        super().save(*args, **kwargs)

    class Meta:
        ordering = ["deadline", "title"]
        unique_together = ["title", "official_link"]

    @property
    def days_left(self):
        if not self.deadline:
            return None
        return (self.deadline - timezone.localdate()).days

    def __str__(self):
        return self.title


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    opportunity = models.ForeignKey(Opportunity, on_delete=models.CASCADE, related_name="notifications")
    title = models.CharField(max_length=250)
    message = models.TextField()
    # dedupe_key stops the same alert being created again and again,
    # e.g. "opp-5-deadline-7" fires only once for that user.
    dedupe_key = models.CharField(max_length=120)
    is_read = models.BooleanField(default=False)
    # Set when this alert has been sent to the user's mobile via Telegram,
    # so `send_notifications` never sends the same alert twice.
    telegram_sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ["user", "dedupe_key"]

    def __str__(self):
        return self.title


class DocumentVault(models.Model):
    class DocType(models.TextChoices):
        CV = "cv", "CV / Resume"
        TRANSCRIPT = "transcript", "Transcript"
        DEGREE = "degree", "Degree"
        CNIC = "cnic", "CNIC"
        PASSPORT = "passport", "Passport"
        PHOTO = "photo", "Photo"
        IELTS = "ielts", "IELTS / English Test"
        RECOMMENDATION = "recommendation", "Recommendation Letter"
        OTHER = "other", "Other"

    class Sensitivity(models.TextChoices):
        NORMAL = "normal", "Normal"
        SENSITIVE = "sensitive", "Sensitive"
        RESTRICTED = "restricted", "Restricted - never auto-upload"

    RESTRICTED_TYPES = {"cnic", "passport"}
    DEFAULT_CONSENT_RULE = (
        "Never auto-upload. Ask me first for every application, "
        "showing the organisation, official website and purpose."
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="documents")
    name = models.CharField(max_length=150)
    doc_type = models.CharField(max_length=20, choices=DocType.choices)
    sensitivity = models.CharField(max_length=20, choices=Sensitivity.choices, default=Sensitivity.NORMAL)
    file = models.FileField(upload_to="vault/%Y/%m/")
    consent_rule = models.TextField(default=DEFAULT_CONSENT_RULE)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def save(self, *args, **kwargs):
        # Safety rule enforced in the model, not only in the form:
        # CNIC and passport are always restricted, whatever was selected.
        if self.doc_type in self.RESTRICTED_TYPES:
            self.sensitivity = self.Sensitivity.RESTRICTED
            if not self.consent_rule:
                self.consent_rule = self.DEFAULT_CONSENT_RULE
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.get_doc_type_display()})"


class ApplicationTracker(models.Model):
    class Status(models.TextChoices):
        INTERESTED = "interested", "Interested"
        PREPARING = "preparing", "Preparing"
        READY = "ready_for_approval", "Ready for my approval"
        SUBMITTED = "submitted_by_user", "Submitted by me"
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Rejected"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="applications")
    opportunity = models.ForeignKey(Opportunity, on_delete=models.CASCADE, related_name="applications")
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.INTERESTED)
    notes = models.TextField(blank=True)
    # Final version: recorded when the user presses Submit in the
    # Prepare & Submit flow. restricted_consent_at is set only when the
    # user ticks the CNIC/passport consent box for THIS opportunity.
    submitted_at = models.DateTimeField(null=True, blank=True)
    restricted_consent_at = models.DateTimeField(null=True, blank=True)
    included_documents = models.TextField(blank=True,
        help_text="Names/types of vault documents included in the submission pack")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        unique_together = ["user", "opportunity"]

    def __str__(self):
        return f"{self.opportunity.title} - {self.get_status_display()}"


class ChatMessage(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="chat_messages")
    question = models.TextField()
    answer = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class ApplicationPack(models.Model):
    """Phase 2: a prepared application pack for one tracked application.

    The pack is preparation only - checklist, documents, steps and a
    cover-letter DRAFT the user must review/edit. It never uploads
    CNIC/passport and never submits; consent text is stored in the pack
    so the rule travels with the downloaded file too.
    """
    application = models.ForeignKey(
        ApplicationTracker, on_delete=models.CASCADE, related_name="packs")
    cover_letter = models.TextField(blank=True)
    pack_text = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Application pack: {self.application.opportunity.title}"
