"""Template context available on every page.

The sidebar needs the unread-notification count, the pending
verification count, and the per-section counts (Scholarships /
Internships / Jobs), no matter which page the user is on.
"""
from django.utils import timezone

from .models import Notification, Opportunity


def nav_counts(request):
    if not request.user.is_authenticated:
        return {"nav_unread_count": 0, "nav_pending_count": 0,
                "nav_counts": {"scholarship": 0, "internship": 0, "job": 0, "all": 0}}
    today = timezone.localdate()
    verified = Opportunity.objects.filter(verified=True)
    return {
        "nav_unread_count": Notification.objects.filter(
            user=request.user, is_read=False).count(),
        "nav_pending_count": Opportunity.objects.filter(
            verification_status=Opportunity.Verification.PENDING).count(),
        "nav_counts": {
            "scholarship": verified.filter(kind="scholarship", deadline__gte=today).count(),
            "internship": verified.filter(kind="internship", deadline__gte=today).count(),
            "job": verified.filter(kind="job").count(),
            "all": verified.count(),
        },
    }
