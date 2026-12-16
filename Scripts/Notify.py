import os
import requests

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def send_phone_notification(message):
    """
    Sends a completely free, instant push notification to your phone via Telegram.
    Runs silently without printing anything to the terminal.
    """
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not bot_token or not chat_id:
        return False

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": message,
    }

    try:
        # Fire the network request quietly with a fallback timeout
        requests.post(url, json=payload, timeout=5)
        return True
    except Exception:
        return False