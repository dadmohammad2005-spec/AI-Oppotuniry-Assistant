"""Phase 2 verification-queue helpers.

Safety idea for viva: a lead found on a blog or social media is NOT an
opportunity yet. It stays "pending verification" and invisible in the
main list, chat and notifications until a human opens the OFFICIAL
page (university / government / programme / employer), confirms the
deadline, funding and eligibility, and marks it verified.

This module only does simple, explainable checks:
- the link must be https;
- known blog/social domains are flagged "lead only, not official";
- duplicates are detected by official link and title similarity.
"""
import difflib
import re
from urllib.parse import urlparse

from .models import Opportunity

# Domains that can be a useful lead but are never the official source.
LEAD_ONLY_DOMAINS = (
    "facebook.com", "instagram.com", "twitter.com", "x.com", "tiktok.com",
    "youtube.com", "youtu.be", "linkedin.com", "medium.com",
    "blogspot.com", "wordpress.com", "substack.com", "reddit.com",
    "t.me", "telegram.org", "whatsapp.com", "wa.me", "pinterest.com",
)


def classify_link(url):
    """Return dict: domain, is_https, lead_only, message."""
    parsed = urlparse((url or "").strip())
    domain = (parsed.netloc or "").lower()
    if domain.startswith("www."):
        domain = domain[4:]
    is_https = parsed.scheme == "https"
    lead_only = any(domain == d or domain.endswith("." + d)
                    for d in LEAD_ONLY_DOMAINS)
    if not is_https:
        message = "The link is not https - an official https link is required."
    elif lead_only:
        message = (f"{domain} is a blog/social site - this is only a lead, not an official "
                   "source. Add the official university/government/employer "
                   "page link; only then can it be verified.")
    else:
        message = f"{domain} - looks official, but still open the page and check it yourself."
    return {"domain": domain, "is_https": is_https,
            "lead_only": lead_only, "message": message}


def _normalise_link(url):
    return (url or "").strip().lower().rstrip("/")


def _normalise_title(title):
    return re.sub(r"[^a-z0-9 ]", " ", (title or "").lower()).split()


def find_duplicates(title, official_link, exclude_pk=None):
    """Return [(opportunity, reason)] for likely duplicates.

    Same official link = almost certainly the same opportunity.
    Very similar title = probably the same opportunity with a
    slightly different link/name. The user sees a warning and must
    explicitly confirm before a similar one is saved anyway.
    """
    duplicates = []
    link = _normalise_link(official_link)
    title_words = set(_normalise_title(title))
    qs = Opportunity.objects.all()
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    for opp in qs:
        if link and _normalise_link(opp.official_link) == link:
            duplicates.append((opp, "same official link"))
            continue
        ratio = difflib.SequenceMatcher(
            None, (title or "").lower(), opp.title.lower()).ratio()
        other_words = set(_normalise_title(opp.title))
        overlap = (len(title_words & other_words) / len(title_words | other_words)
                   if title_words and other_words else 0)
        if ratio >= 0.82 or overlap >= 0.75:
            duplicates.append((opp, f"very similar title ({int(max(ratio, overlap) * 100)}%)"))
    return duplicates
