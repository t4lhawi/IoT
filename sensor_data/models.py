from django.db import models

# Create your models here.
class SensorReading(models.Model):
    temperature = models.FloatField()
    humidity = models.FloatField()
    timestamp = models.DateTimeField(auto_now_add=True)
class AlerteHistorique(models.Model):
    numero_alerte = models.IntegerField()
    operateur = models.CharField(max_length=50)
    temperature = models.FloatField()
    humidity = models.FloatField()
    message = models.CharField(max_length=255)
    date_heure = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Alerte #{self.numero_alerte} - {self.operateur}"