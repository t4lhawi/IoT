<<<<<<< HEAD
import csv
import logging
from datetime import date
from django.conf import settings
from django.core.paginator import Paginator
from django.http import FileResponse, Http404, HttpResponse
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import AlerteHistorique, SensorReading
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .telegram import (
    TelegramConfigurationError,
    TelegramDeliveryError,
    send_telegram_alert,
)

logger = logging.getLogger(__name__)


def _deliver_telegram_alert(alert):
    try:
        send_telegram_alert(alert)
        return {"status": "sent"}
    except TelegramConfigurationError:
        logger.error("Telegram alert not sent: bot token or chat ID is not configured.")
        return {
            "status": "not_configured",
            "detail": "Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID on the server.",
        }
    except TelegramDeliveryError as error:
        detail = str(error) or "Telegram API request failed."
        logger.error("Telegram alert delivery failed: %s", detail)
        return {
            "status": "failed",
            "detail": detail,
        }


@csrf_exempt
def api_alerts(request):
    if request.method == "POST":
        try:
            body = json.loads(request.body)
            if not isinstance(body, dict):
                return JsonResponse({"status": "error", "detail": "JSON object attendu."}, status=400)
            alerte = AlerteHistorique.objects.create(
                numero_alerte=int(body.get("numero_alerte", 1)),
                operateur=body.get("operateur", "Opérateur 1"),
                temperature=float(body.get("temperature", 0)),
                humidity=float(body.get("humidity", 0)),
                message=body.get("message", "Dépassement de seuil"),
            )
        except (json.JSONDecodeError, TypeError, ValueError) as error:
            return JsonResponse({"status": "error", "detail": str(error)}, status=400)

        telegram_status = _deliver_telegram_alert(alerte)

        return JsonResponse(
            {"status": "ok", "id": alerte.id, "telegram": telegram_status},
            status=201,
        )

    # Méthode GET : renvoie les 20 dernières alertes pour l'interface web
    alertes = AlerteHistorique.objects.order_by("-date_heure")[:20]
    data = [
        {
            "numero_alerte": a.numero_alerte,
            "operateur": a.operateur,
            "temperature": a.temperature,
            "humidity": a.humidity,
            "message": a.message,
            "date_heure": a.date_heure.strftime("%d/%m/%Y %H:%M:%S"),
        }
        for a in alertes
    ]
    return JsonResponse({"alertes": data})


def _format_dt(dt, fmt):
    if timezone.is_aware(dt):
        dt = timezone.localtime(dt)
    return dt.strftime(fmt)


@api_view(['POST'])
def receive_data(request):
    temp = request.data.get('temperature')
    hum = request.data.get('humidity')
    if temp is None or hum is None:
        return Response({"error": "Données invalides"}, status=400)
    try:
        temperature = float(temp)
        humidity = float(hum)
    except (TypeError, ValueError):
        return Response({"error": "Données invalides"}, status=400)

    previous = SensorReading.objects.order_by("-timestamp").first()
    reading = SensorReading.objects.create(
        temperature=temperature,
        humidity=humidity,
    )
    is_high = temperature > 8 or humidity > 85
    was_high = previous is not None and (
        previous.temperature > 8 or previous.humidity > 85
    )
    response_data = {"status": "success"}

    if is_high and not was_high:
        last_number = (
            AlerteHistorique.objects.order_by("-numero_alerte")
            .values_list("numero_alerte", flat=True)
            .first()
            or 0
        )
        numero_alerte = last_number + 1
        if numero_alerte < 5:
            operateur = "Opérateur 1"
        elif numero_alerte < 10:
            operateur = "Opérateur 2"
        else:
            operateur = "Opérateur 3"

        reasons = []
        if temperature > 8:
            reasons.append("Température élevée (> 8 °C)")
        if humidity > 85:
            reasons.append("Humidité élevée (> 85 %)")
        alerte = AlerteHistorique.objects.create(
            numero_alerte=numero_alerte,
            operateur=operateur,
            temperature=reading.temperature,
            humidity=reading.humidity,
            message=" et ".join(reasons),
        )
        response_data["alert"] = {
            "id": alerte.id,
            "telegram": _deliver_telegram_alert(alerte),
        }

    return Response(response_data, status=201)


@api_view(["GET"])
def api_readings(request):
    readings = SensorReading.objects.order_by("-timestamp")

    start = request.query_params.get("start")
    end = request.query_params.get("end")
    try:
        if start:
            readings = readings.filter(timestamp__date__gte=date.fromisoformat(start))
        if end:
            readings = readings.filter(timestamp__date__lte=date.fromisoformat(end))
    except ValueError:
        return Response({"error": "Les dates doivent être au format AAAA-MM-JJ."}, status=400)

    try:
        page_size = int(request.query_params.get("page_size", 50))
        if not 1 <= page_size <= 100:
            raise ValueError
    except ValueError:
        return Response({"error": "page_size doit être compris entre 1 et 100."}, status=400)

    paginator = Paginator(readings, page_size)
    page_obj = paginator.get_page(request.query_params.get("page", 1))
    return Response({
        "readings": [
            {
                "temperature": reading.temperature,
                "humidity": reading.humidity,
                "timestamp": timezone.localtime(reading.timestamp).isoformat(),
            }
            for reading in page_obj
        ],
        "count": paginator.count,
        "page": page_obj.number,
        "num_pages": paginator.num_pages,
        "has_previous": page_obj.has_previous(),
        "has_next": page_obj.has_next(),
    })


def frontend_app(request):
    index_path = settings.BASE_DIR / "frontend" / "dist" / "index.html"
    if not index_path.is_file():
        raise Http404("React build missing; run npm --prefix frontend run build.")
    return FileResponse(index_path.open("rb"), content_type="text/html")


dashboard = frontend_app
history = frontend_app


def export_csv(request):
    readings = SensorReading.objects.order_by('-timestamp')

    date_start = request.GET.get('start', '')
    date_end = request.GET.get('end', '')
    if date_start:
        readings = readings.filter(timestamp__date__gte=date_start)
    if date_end:
        readings = readings.filter(timestamp__date__lte=date_end)

    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = 'attachment; filename="historique_dht11.csv"'

    writer = csv.writer(response, delimiter=';')
    writer.writerow(['Date', 'Heure', 'Temperature (°C)', 'Humidite (%)'])

    for r in readings:
        writer.writerow([
            _format_dt(r.timestamp, "%Y-%m-%d"),
            _format_dt(r.timestamp, "%H:%M:%S"),
            r.temperature,
            r.humidity,
        ])

=======
import csv
import logging
from datetime import date
from django.conf import settings
from django.core.paginator import Paginator
from django.http import FileResponse, Http404, HttpResponse
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import AlerteHistorique, SensorReading
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .telegram import (
    TelegramConfigurationError,
    TelegramDeliveryError,
    send_telegram_alert,
)

logger = logging.getLogger(__name__)


def _deliver_telegram_alert(alert):
    try:
        send_telegram_alert(alert)
        return {"status": "sent"}
    except TelegramConfigurationError:
        logger.error("Telegram alert not sent: bot token or chat ID is not configured.")
        return {
            "status": "not_configured",
            "detail": "Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID on the server.",
        }
    except TelegramDeliveryError as error:
        detail = str(error) or "Telegram API request failed."
        logger.error("Telegram alert delivery failed: %s", detail)
        return {
            "status": "failed",
            "detail": detail,
        }


@csrf_exempt
def api_alerts(request):
    if request.method == "POST":
        try:
            body = json.loads(request.body)
            if not isinstance(body, dict):
                return JsonResponse({"status": "error", "detail": "JSON object attendu."}, status=400)
            alerte = AlerteHistorique.objects.create(
                numero_alerte=int(body.get("numero_alerte", 1)),
                operateur=body.get("operateur", "Opérateur 1"),
                temperature=float(body.get("temperature", 0)),
                humidity=float(body.get("humidity", 0)),
                message=body.get("message", "Dépassement de seuil"),
            )
        except (json.JSONDecodeError, TypeError, ValueError) as error:
            return JsonResponse({"status": "error", "detail": str(error)}, status=400)

        telegram_status = _deliver_telegram_alert(alerte)

        return JsonResponse(
            {"status": "ok", "id": alerte.id, "telegram": telegram_status},
            status=201,
        )

    # Méthode GET : renvoie les 20 dernières alertes pour l'interface web
    alertes = AlerteHistorique.objects.order_by("-date_heure")[:20]
    data = [
        {
            "numero_alerte": a.numero_alerte,
            "operateur": a.operateur,
            "temperature": a.temperature,
            "humidity": a.humidity,
            "message": a.message,
            "date_heure": a.date_heure.strftime("%d/%m/%Y %H:%M:%S"),
        }
        for a in alertes
    ]
    return JsonResponse({"alertes": data})


def _format_dt(dt, fmt):
    if timezone.is_aware(dt):
        dt = timezone.localtime(dt)
    return dt.strftime(fmt)


@api_view(['POST'])
def receive_data(request):
    temp = request.data.get('temperature')
    hum = request.data.get('humidity')
    if temp is None or hum is None:
        return Response({"error": "Données invalides"}, status=400)
    try:
        temperature = float(temp)
        humidity = float(hum)
    except (TypeError, ValueError):
        return Response({"error": "Données invalides"}, status=400)

    previous = SensorReading.objects.order_by("-timestamp").first()
    reading = SensorReading.objects.create(
        temperature=temperature,
        humidity=humidity,
    )
    is_high = temperature > 8 or humidity > 85
    was_high = previous is not None and (
        previous.temperature > 8 or previous.humidity > 85
    )
    response_data = {"status": "success"}

    if is_high and not was_high:
        last_number = (
            AlerteHistorique.objects.order_by("-numero_alerte")
            .values_list("numero_alerte", flat=True)
            .first()
            or 0
        )
        numero_alerte = last_number + 1
        if numero_alerte < 5:
            operateur = "Opérateur 1"
        elif numero_alerte < 10:
            operateur = "Opérateur 2"
        else:
            operateur = "Opérateur 3"

        reasons = []
        if temperature > 8:
            reasons.append("Température élevée (> 8 °C)")
        if humidity > 85:
            reasons.append("Humidité élevée (> 85 %)")
        alerte = AlerteHistorique.objects.create(
            numero_alerte=numero_alerte,
            operateur=operateur,
            temperature=reading.temperature,
            humidity=reading.humidity,
            message=" et ".join(reasons),
        )
        response_data["alert"] = {
            "id": alerte.id,
            "telegram": _deliver_telegram_alert(alerte),
        }

    return Response(response_data, status=201)


@api_view(["GET"])
def api_readings(request):
    readings = SensorReading.objects.order_by("-timestamp")

    start = request.query_params.get("start")
    end = request.query_params.get("end")
    try:
        if start:
            readings = readings.filter(timestamp__date__gte=date.fromisoformat(start))
        if end:
            readings = readings.filter(timestamp__date__lte=date.fromisoformat(end))
    except ValueError:
        return Response({"error": "Les dates doivent être au format AAAA-MM-JJ."}, status=400)

    try:
        page_size = int(request.query_params.get("page_size", 50))
        if not 1 <= page_size <= 100:
            raise ValueError
    except ValueError:
        return Response({"error": "page_size doit être compris entre 1 et 100."}, status=400)

    paginator = Paginator(readings, page_size)
    page_obj = paginator.get_page(request.query_params.get("page", 1))
    return Response({
        "readings": [
            {
                "temperature": reading.temperature,
                "humidity": reading.humidity,
                "timestamp": timezone.localtime(reading.timestamp).isoformat(),
            }
            for reading in page_obj
        ],
        "count": paginator.count,
        "page": page_obj.number,
        "num_pages": paginator.num_pages,
        "has_previous": page_obj.has_previous(),
        "has_next": page_obj.has_next(),
    })


def frontend_app(request):
    index_path = settings.BASE_DIR / "frontend" / "dist" / "index.html"
    if not index_path.is_file():
        raise Http404("React build missing; run npm --prefix frontend run build.")
    return FileResponse(index_path.open("rb"), content_type="text/html")


dashboard = frontend_app
history = frontend_app


def export_csv(request):
    readings = SensorReading.objects.order_by('-timestamp')

    date_start = request.GET.get('start', '')
    date_end = request.GET.get('end', '')
    if date_start:
        readings = readings.filter(timestamp__date__gte=date_start)
    if date_end:
        readings = readings.filter(timestamp__date__lte=date_end)

    response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
    response['Content-Disposition'] = 'attachment; filename="historique_dht11.csv"'

    writer = csv.writer(response, delimiter=';')
    writer.writerow(['Date', 'Heure', 'Temperature (°C)', 'Humidite (%)'])

    for r in readings:
        writer.writerow([
            _format_dt(r.timestamp, "%Y-%m-%d"),
            _format_dt(r.timestamp, "%H:%M:%S"),
            r.temperature,
            r.humidity,
        ])

>>>>>>> 917e28abe75bdb3f52d0c1061637584c7a7883ff
    return response