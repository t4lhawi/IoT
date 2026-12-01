import json
from urllib.error import URLError
from urllib.request import Request, urlopen

from django.conf import settings


class TelegramConfigurationError(Exception):
    pass


class TelegramDeliveryError(Exception):
    pass


def send_telegram_alert(alert):
    token = settings.TELEGRAM_BOT_TOKEN
    chat_id = settings.TELEGRAM_CHAT_ID
    if not token or not chat_id:
        raise TelegramConfigurationError

    text = (
        f"🚨 Alerte IoT #{alert.numero_alerte}\n"
        f"Opérateur : {alert.operateur}\n"
        f"Température : {alert.temperature} °C\n"
        f"Humidité : {alert.humidity} %\n"
        f"Motif : {alert.message}"
    )
    request = Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=json.dumps({"chat_id": chat_id, "text": text}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=10) as response:
            result = json.loads(response.read().decode("utf-8"))
    except (URLError, TimeoutError, ValueError):
        raise TelegramDeliveryError from None

    if not isinstance(result, dict) or result.get("ok") is not True:
        raise TelegramDeliveryError
