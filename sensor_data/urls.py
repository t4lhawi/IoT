from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('historique/', views.history, name='history'),
    path('export-csv/', views.export_csv, name='export_csv'),
    path('api/data/', views.receive_data, name='api_data'),
    path('api/readings/', views.api_readings, name='api_readings'),
    path("api/alerts/", views.api_alerts, name="api_alerts"),
]