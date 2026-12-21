"""Send a message to the user's mobile through a free Telegram bot.

Uses only the Python standard library (urllib), so requirements.txt stays
Django-only. The bot token and chat id come from environment variables set
on the user's own laptop; they are never stored in the database or code.
"""
import json
from urllib import error as urlerror
from urllib import parse as urlparse
from urllib import request as urlrequest

from django.conf import settings


class TelegramNotConfigured(Exception):
    """Raised when TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID are not set."""


class TelegramError(Exception):
    """Raised when Telegram rejects or cannot receive the message."""


SETUP_HELP = """Telegram is not set up yet. Free setup (5 minutes, one time):
1. On your mobile, open Telegram and search for @BotFather.
2. Send /newbot, give your bot a name and a username ending in "bot".
3. BotFather gives you a token. Keep it secret - do NOT paste it in any chat.
4. Open your new bot in Telegram and press Start (send it any message).
5. Get your chat id: message @userinfobot, it replies with your id.
Then on your laptop (PowerShell, inside the project folder) run:
  $env:TELEGRAM_BOT_TOKEN="your-token-here"
  $env:TELEGRAM_CHAT_ID="your-chat-id-here"
  python manage.py test_telegram
For permanent variables (so Task Scheduler also sees them) use setx instead
of $env:, then close and reopen the terminal:
  setx TELEGRAM_BOT_TOKEN "your-token-here"
  setx TELEGRAM_CHAT_ID "your-chat-id-here"""


def is_configured():
    return bool(getattr(settings, "TELEGRAM_BOT_TOKEN", "")
                and getattr(settings, "TELEGRAM_CHAT_ID", ""))


def send_telegram_message(text):
    """Send one message. Returns True, or raises TelegramNotConfigured /
    TelegramError with a human-readable reason."""
    if not is_configured():
        raise TelegramNotConfigured(SETUP_HELP)
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    data = urlparse.urlencode({
        "chat_id": settings.TELEGRAM_CHAT_ID,
        "text": text[:4000],  # Telegram limit is 4096 characters
        "disable_web_page_preview": "true",
    }).encode()
    req = urlrequest.Request(url, data=data, method="POST")
    try:
        with urlrequest.urlopen(req, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8", "replace"))
    except urlerror.URLError as exc:
        raise TelegramError(f"Network error while contacting Telegram: {exc}") from exc
    except (ValueError, UnicodeDecodeError) as exc:
        raise TelegramError("Telegram sent an unreadable reply.") from exc
    if not payload.get("ok"):
        raise TelegramError(
            f"Telegram refused the message: {payload.get('description', 'unknown error')}. "
            "Check the token, the chat id, and that you pressed Start in your bot.")
    return True


def send_pending_notifications(user=None, limit=50):
    """Send unsent notifications to Telegram and mark them sent.

    Used by both the `send_notifications` management command (all users,
    for Task Scheduler) and the "Send pending notifications now" button in
    the app (only the logged-in user). Returns a dict:
    {"sent": n, "failed": n, "pending": n}. Raises TelegramNotConfigured
    when the env vars are missing.
    """
    from django.utils import timezone

    from .models import Notification
    from .services import generate_notifications

    if not is_configured():
        raise TelegramNotConfigured(SETUP_HELP)
    if user is not None:
        generate_notifications(user)

    pending_qs = Notification.objects.filter(telegram_sent_at__isnull=True)
    if user is not None:
        pending_qs = pending_qs.filter(user=user)
    pending = list(pending_qs.select_related("opportunity")
                   .order_by("created_at")[:limit])

    sent = failed = 0
    for note in pending:
        text = f"AI Opportunity Assistant\n\n{note.title}\n{note.message}"
        try:
            send_telegram_message(text)
        except TelegramError:
            failed += 1
            continue
        note.telegram_sent_at = timezone.now()
        note.save(update_fields=["telegram_sent_at"])
        sent += 1
    return {"sent": sent, "failed": failed, "pending": len(pending)}
