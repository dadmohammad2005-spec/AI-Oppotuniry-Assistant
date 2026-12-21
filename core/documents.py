"""Document slots: one clear place for every document type.

The vault page shows a slot for each type (uploaded / missing), the
dashboard shows completeness %, and the Prepare & Submit flow checks
the required slots for the opportunity kind before allowing Submit.
"""
from .models import DocumentVault

# (doc_type, label, short help)
SLOTS = [
    ("cv", "CV / Resume", "Updated PDF with your Python / Django projects."),
    ("transcript", "Transcript", "Latest semester transcript (attested copy if possible)."),
    ("degree", "Degree", "Degree or provisional certificate, if completed."),
    ("cnic", "CNIC", "RESTRICTED - never auto-uploaded, permission asked every time."),
    ("passport", "Passport", "RESTRICTED - never auto-uploaded, permission asked every time."),
    ("photo", "Photo", "Passport-size photo, white background."),
    ("ielts", "IELTS / English Test", "IELTS, TOEFL or Duolingo result, if you have one."),
    ("recommendation", "Recommendation Letter", "From a teacher who knows your work."),
    ("other", "Other", "Certificates, bonafide letter, anything else useful."),
]

# Documents that must be in the vault before Submit is allowed.
REQUIRED_BY_KIND = {
    "job": ["cv"],
    "internship": ["cv", "transcript"],
    "scholarship": ["cv", "transcript"],
}
# Recommended (shown, but do not block Submit).
RECOMMENDED_BY_KIND = {
    "job": ["degree", "cnic"],
    "internship": ["photo", "passport", "recommendation"],
    "scholarship": ["degree", "passport", "cnic", "photo", "ielts", "recommendation"],
}
LABELS = {key: label for key, label, _ in SLOTS}


def latest_by_type(user):
    """{doc_type: newest DocumentVault} for this user."""
    result = {}
    for doc in DocumentVault.objects.filter(user=user).order_by("-uploaded_at", "-id"):
        result.setdefault(doc.doc_type, doc)
    return result


def slot_rows(user):
    have = latest_by_type(user)
    return [{"key": key, "label": label, "help": help_text,
             "doc": have.get(key),
             "restricted": key in DocumentVault.RESTRICTED_TYPES}
            for key, label, help_text in SLOTS]


def completeness(user):
    """(percent, uploaded_count, total_slots, [missing labels]).

    'Other' is optional, so completeness is measured over the 8 named
    slots - a student is not punished for having no 'other' file.
    """
    have = latest_by_type(user)
    named = [key for key, _, _ in SLOTS if key != "other"]
    done = [key for key in named if key in have]
    missing = [LABELS[key] for key in named if key not in have]
    percent = round(100 * len(done) / len(named)) if named else 100
    return percent, len(done), len(named), missing
