import os
import requests

def send_phone_notification(message):
    """
    Sends a completely free, instant push notification to your phone via Telegram.
    Runs silently without printing anything to the terminal.
    """
    TELEGRAM_CHAT_ID = "8270540416"
    BOT_TOKEN = "8930735923:AAFi8D3CRqtICvXYsRi5xxwIoMVrgwuyEZM"
    
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message
    }
    
    try:
        # Fire the network request quietly with a fallback timeout
        requests.post(url, json=payload, timeout=5)
        return True
    except Exception:
        return False