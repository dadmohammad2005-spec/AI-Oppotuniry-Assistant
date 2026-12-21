"""Send one test message to check the Telegram bot setup."""
from django.core.management.base import BaseCommand

from core.telegram import TelegramError, TelegramNotConfigured, send_telegram_message


class Command(BaseCommand):
    help = "Send a test message to your mobile via your Telegram bot."

    def handle(self, *args, **options):
        try:
            send_telegram_message(
                "Hello! This is a test message from your AI Opportunity Assistant. "
                "Scholarship, internship and job notifications will now "
                "arrive directly on your mobile phone.")
        except TelegramNotConfigured as exc:
            self.stdout.write(self.style.WARNING(str(exc)))
            return
        except TelegramError as exc:
            self.stdout.write(self.style.ERROR(f"Test failed: {exc}"))
            return
        self.stdout.write(self.style.SUCCESS(
            "Test message sent. Please check Telegram on your mobile phone."))
