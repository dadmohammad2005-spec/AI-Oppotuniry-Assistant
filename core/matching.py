"""Simple, explainable match score.

Phase 1 uses clear rules (easy to explain in viva). Phase 2 can replace
or extend this with an LLM, but the reasons list should stay so the user
always knows *why* an opportunity was recommended.
"""
from django.utils import timezone


def match_score(profile, opportunity):
    """Return (score 0-100, [reasons])."""
    score = 0
    reasons = []
    text = " ".join([
        opportunity.title, opportunity.organisation,
        opportunity.eligibility, opportunity.funding_detail,
    ]).lower()

    # Skills found in the opportunity text
    matched = [s for s in profile.skill_list() if s and s in text]
    if matched:
        points = min(30, 10 * len(matched))
        score += points
        reasons.append(f"Your skills match: {', '.join(matched)} (+{points})")

    # Interests / degree keywords
    interests = [i for i in profile.interest_list() if i and i in text]
    if interests:
        points = min(20, 10 * len(interests))
        score += points
        reasons.append(f"Matches your interests: {', '.join(interests)} (+{points})")

    # Funding quality
    if opportunity.funding_type == "fully":
        score += 25
        reasons.append("Fully funded (+25)")
    elif opportunity.funding_type == "paid":
        score += 20
        reasons.append("Paid opportunity (+20)")
    elif opportunity.funding_type == "partially":
        score += 10
        reasons.append("Partially funded - check what you must pay yourself (+10)")

    # Location fit: jobs in the user's country, study/internship abroad
    if opportunity.kind == "job" and profile.country.lower() in opportunity.country.lower():
        score += 15
        reasons.append(f"Job in your country ({opportunity.country}) (+15)")
    elif opportunity.kind in ("scholarship", "internship"):
        score += 10
        reasons.append(f"International {opportunity.kind} in {opportunity.country} (+10)")

    # Deadline still open?
    if opportunity.deadline:
        days = (opportunity.deadline - timezone.localdate()).days
        if days >= 0:
            score += 10
            reasons.append(f"Deadline is open, {days} days left (+10)")
        else:
            reasons.append("Deadline has passed - treat as a future cycle")
            score = min(score, 20)
    else:
        score += 5
        reasons.append("Deadline not stated on official page - apply soon (+5)")

    if opportunity.verified:
        reasons.append("Verified on the official page")
    else:
        reasons.append("NOT verified yet - check the official link before trusting it")

    return min(score, 100), reasons
