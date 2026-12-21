"""Send unsent notifications to the user's mobile via Telegram.

Run manually:      python manage.py send_notifications
Schedule daily with Windows Task Scheduler (see README). Honest limit:
this only sends while the laptop is on and the command runs. True 24/7
sending needs the app hosted online (a later phase).
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from core.services import generate_notifications
from core.telegram import (SETUP_HELP, TelegramNotConfigured, is_configured,
                           send_pending_notifications)


class Command(BaseCommand):
    help = "Send new-opportunity and deadline notifications to Telegram (mobile)."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=50,
                            help="Maximum messages to send in one run (default 50).")

    def handle(self, *args, **options):
        if not is_configured():
            self.stdout.write(self.style.WARNING(SETUP_HELP))
            return
        # Refresh alerts for every user first (deduped inside the service).
        for user in get_user_model().objects.all():
            generate_notifications(user)
        try:
            result = send_pending_notifications(limit=options["limit"])
        except TelegramNotConfigured as exc:
            self.stdout.write(self.style.WARNING(str(exc)))
            return
        if result["pending"] == 0:
            self.stdout.write("No new notifications to send. Everything has already been sent.")
            return
        self.stdout.write(self.style.SUCCESS(
            f"Sent {result['sent']} notification(s) to your mobile via Telegram"
            + (f", {result['failed']} failed (will retry next run)."
               if result["failed"] else ".")))
