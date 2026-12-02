<<<<<<< HEAD
import json
from urllib.error import HTTPError, URLError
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
    except HTTPError as error:
        try:
            error_body = json.loads(error.read().decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            error_body = {}
        description = (
            error_body.get("description")
            if isinstance(error_body, dict)
            else None
        )
        detail = description or "Telegram rejected the request."
        raise TelegramDeliveryError(
            f"Telegram API returned HTTP {error.code}: {detail}"
        ) from None
    except URLError as error:
        if isinstance(error.reason, TimeoutError):
            detail = "Telegram API request timed out."
        else:
            reason = error.reason
            if isinstance(reason, OSError):
                reason = reason.strerror or reason.__class__.__name__
            detail = f"Telegram network error: {reason}"
        raise TelegramDeliveryError(detail) from None
    except TimeoutError:
        raise TelegramDeliveryError("Telegram API request timed out.") from None
    except (UnicodeDecodeError, ValueError):
        raise TelegramDeliveryError("Telegram API returned invalid JSON.") from None

    if not isinstance(result, dict) or result.get("ok") is not True:
        description = result.get("description") if isinstance(result, dict) else None
        raise TelegramDeliveryError(
            description or "Telegram rejected the request."
        )
=======
import json
from urllib.error import HTTPError, URLError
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
    except HTTPError as error:
        try:
            error_body = json.loads(error.read().decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            error_body = {}
        description = (
            error_body.get("description")
            if isinstance(error_body, dict)
            else None
        )
        detail = description or "Telegram rejected the request."
        raise TelegramDeliveryError(
            f"Telegram API returned HTTP {error.code}: {detail}"
        ) from None
    except URLError as error:
        if isinstance(error.reason, TimeoutError):
            detail = "Telegram API request timed out."
        else:
            reason = error.reason
            if isinstance(reason, OSError):
                reason = reason.strerror or reason.__class__.__name__
            detail = f"Telegram network error: {reason}"
        raise TelegramDeliveryError(detail) from None
    except TimeoutError:
        raise TelegramDeliveryError("Telegram API request timed out.") from None
    except (UnicodeDecodeError, ValueError):
        raise TelegramDeliveryError("Telegram API returned invalid JSON.") from None

    if not isinstance(result, dict) or result.get("ok") is not True:
        description = result.get("description") if isinstance(result, dict) else None
        raise TelegramDeliveryError(
            description or "Telegram rejected the request."
        )
>>>>>>> 917e28abe75bdb3f52d0c1061637584c7a7883ff
