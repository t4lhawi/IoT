import csv
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import SensorReading
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import AlerteHistorique

@csrf_exempt
def api_alerts(request):
    if request.method == "POST":
        try:
            body = json.loads(request.body.decode("utf-8"))
            alerte = AlerteHistorique.objects.create(
                numero_alerte=int(body.get("numero_alerte", 1)),
                operateur=body.get("operateur", "Opérateur 1"),
                temperature=float(body.get("temperature", 0)),
                humidity=float(body.get("humidity", 0)),
                message=body.get("message", "Dépassement de seuil"),
            )
            return JsonResponse({"status": "ok", "id": alerte.id}, status=201)
        except Exception as e:
            return JsonResponse({"status": "error", "detail": str(e)}, status=400)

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
    if temp is not None and hum is not None:
        SensorReading.objects.create(temperature=temp, humidity=hum)
        return Response({"status": "success"}, status=201)
    return Response({"error": "Données invalides"}, status=400)


def dashboard(request):
    latest = SensorReading.objects.order_by('-timestamp').first()

    # 20 dernières mesures dans l'ordre chronologique pour les 2 graphes
    recent = list(SensorReading.objects.order_by('-timestamp')[:20])
    recent.reverse()

    labels = [_format_dt(r.timestamp, "%d/%m %H:%M:%S") for r in recent]
    temperatures = [r.temperature for r in recent]
    humidities = [r.humidity for r in recent]

    return render(request, 'sensor_data/dashboard.html', {
        'latest': latest,
        'labels': labels,
        'temperatures': temperatures,
        'humidities': humidities,
    })


def history(request):
    readings = SensorReading.objects.order_by('-timestamp')

    date_start = request.GET.get('start', '')
    date_end = request.GET.get('end', '')
    if date_start:
        readings = readings.filter(timestamp__date__gte=date_start)
    if date_end:
        readings = readings.filter(timestamp__date__lte=date_end)

    paginator = Paginator(readings, 50)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'sensor_data/history.html', {
        'page_obj': page_obj,
        'date_start': date_start,
        'date_end': date_end,
    })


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

    return response