<<<<<<< HEAD
import json
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from django.urls import reverse
from django.test import override_settings
from rest_framework.test import APITestCase
from .models import AlerteHistorique, SensorReading
from .telegram import send_telegram_alert, TelegramConfigurationError, TelegramDeliveryError


class SensorReadingApiTests(APITestCase):
    def test_dashboard_and_history_render_react_shell(self):
        for page_name in ("dashboard", "history"):
            response = self.client.get(reverse(page_name))

            self.assertEqual(response.status_code, 200)
            self.assertContains(response, '<div id="root"></div>')
            self.assertContains(response, "/static/assets/")

    def test_post_stores_sensor_reading(self):
        response = self.client.post(
            reverse("api_data"),
            {"temperature": 6.5, "humidity": 70},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(SensorReading.objects.count(), 1)

    @patch("sensor_data.views.send_telegram_alert")
    def test_sensor_data_sends_alert_once_per_high_reading_episode(self, send_alert):
        readings = [
            {"temperature": 9, "humidity": 70},
            {"temperature": 10, "humidity": 70},
            {"temperature": 7, "humidity": 70},
            {"temperature": 9, "humidity": 70},
        ]

        responses = [
            self.client.post(reverse("api_data"), reading, format="json")
            for reading in readings
        ]

        self.assertEqual([response.status_code for response in responses], [201] * 4)
        self.assertEqual(AlerteHistorique.objects.count(), 2)
        self.assertEqual(send_alert.call_count, 2)
        self.assertEqual(responses[0].data["alert"]["telegram"]["status"], "sent")
        self.assertNotIn("alert", responses[1].data)
        self.assertEqual(AlerteHistorique.objects.first().message, "Température élevée (> 8 °C)")

    def test_readings_api_paginates(self):
        SensorReading.objects.create(temperature=5.0, humidity=60)
        SensorReading.objects.create(temperature=6.0, humidity=65)

        response = self.client.get(reverse("api_readings"), {"page_size": 1})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)
        self.assertEqual(len(response.data["readings"]), 1)
        self.assertTrue(response.data["has_next"])

    def test_readings_api_rejects_invalid_page_size(self):
        response = self.client.get(reverse("api_readings"), {"page_size": 0})

        self.assertEqual(response.status_code, 400)

    @patch("sensor_data.views.send_telegram_alert")
    def test_alert_post_sends_telegram_notification(self, send_alert):
        response = self.client.post(
            reverse("api_alerts"),
            {
                "numero_alerte": 2,
                "operateur": "Opérateur 1",
                "temperature": 9,
                "humidity": 70,
                "message": "Température élevée",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["telegram"]["status"], "sent")
        send_alert.assert_called_once()

    @patch("sensor_data.views.send_telegram_alert", side_effect=TelegramConfigurationError)
    def test_alert_is_saved_when_telegram_is_not_configured(self, send_alert):
        response = self.client.post(
            reverse("api_alerts"),
            {"temperature": 9, "humidity": 70},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["telegram"]["status"], "not_configured")

    @patch("sensor_data.views.send_telegram_alert", side_effect=TelegramDeliveryError)
    def test_alert_is_saved_when_telegram_delivery_fails(self, send_alert):
        response = self.client.post(
            reverse("api_alerts"),
            {"temperature": 9, "humidity": 70},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["telegram"]["status"], "failed")


class TelegramSenderTests(APITestCase):
    @override_settings(TELEGRAM_BOT_TOKEN="test-token", TELEGRAM_CHAT_ID="test-chat")
    @patch("sensor_data.telegram.urlopen")
    def test_sender_posts_alert_to_telegram(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        response.read.return_value = b'{"ok":true}'
        alert = type("Alert", (), {
            "numero_alerte": 1,
            "operateur": "Opérateur 1",
            "temperature": 9.0,
            "humidity": 70.0,
            "message": "Température élevée",
        })()

        send_telegram_alert(alert)

        request = urlopen.call_args.args[0]
        self.assertEqual(
            request.full_url,
            "https://api.telegram.org/bottest-token/sendMessage",
        )
        self.assertEqual(json.loads(request.data)["chat_id"], "test-chat")

    @override_settings(TELEGRAM_BOT_TOKEN="test-token", TELEGRAM_CHAT_ID="test-chat")
    @patch(
        "sensor_data.telegram.urlopen",
        side_effect=HTTPError(
            "https://api.telegram.org/bottest-token/sendMessage",
            401,
            "Unauthorized",
            {},
            BytesIO(b'{"ok":false,"description":"Unauthorized"}'),
        ),
    )
    def test_sender_reports_telegram_api_error(self, urlopen):
        alert = type("Alert", (), {
            "numero_alerte": 1,
            "operateur": "Opérateur 1",
            "temperature": 9.0,
            "humidity": 70.0,
            "message": "Température élevée",
        })()

        with self.assertRaisesRegex(TelegramDeliveryError, "HTTP 401: Unauthorized"):
            send_telegram_alert(alert)

    @override_settings(TELEGRAM_BOT_TOKEN="test-token", TELEGRAM_CHAT_ID="test-chat")
    @patch("sensor_data.telegram.urlopen", side_effect=URLError("Connection refused"))
    def test_sender_reports_network_error_without_url_or_token(self, urlopen):
        alert = type("Alert", (), {
            "numero_alerte": 1,
            "operateur": "Opérateur 1",
            "temperature": 9.0,
            "humidity": 70.0,
            "message": "Température élevée",
        })()

        with self.assertRaisesRegex(TelegramDeliveryError, "Connection refused") as error:
            send_telegram_alert(alert)

        self.assertNotIn("test-token", str(error.exception))

    @override_settings(TELEGRAM_BOT_TOKEN="", TELEGRAM_CHAT_ID="")
    def test_sender_requires_token_and_chat_id(self):
        with self.assertRaises(TelegramConfigurationError):
            send_telegram_alert(object())
=======
import json
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from django.urls import reverse
from django.test import override_settings
from rest_framework.test import APITestCase
from .models import AlerteHistorique, SensorReading
from .telegram import send_telegram_alert, TelegramConfigurationError, TelegramDeliveryError


class SensorReadingApiTests(APITestCase):
    def test_dashboard_and_history_render_react_shell(self):
        for page_name in ("dashboard", "history"):
            response = self.client.get(reverse(page_name))

            self.assertEqual(response.status_code, 200)
            self.assertContains(response, '<div id="root"></div>')
            self.assertContains(response, "/static/assets/")

    def test_post_stores_sensor_reading(self):
        response = self.client.post(
            reverse("api_data"),
            {"temperature": 6.5, "humidity": 70},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(SensorReading.objects.count(), 1)

    @patch("sensor_data.views.send_telegram_alert")
    def test_sensor_data_sends_alert_once_per_high_reading_episode(self, send_alert):
        readings = [
            {"temperature": 9, "humidity": 70},
            {"temperature": 10, "humidity": 70},
            {"temperature": 7, "humidity": 70},
            {"temperature": 9, "humidity": 70},
        ]

        responses = [
            self.client.post(reverse("api_data"), reading, format="json")
            for reading in readings
        ]

        self.assertEqual([response.status_code for response in responses], [201] * 4)
        self.assertEqual(AlerteHistorique.objects.count(), 2)
        self.assertEqual(send_alert.call_count, 2)
        self.assertEqual(responses[0].data["alert"]["telegram"]["status"], "sent")
        self.assertNotIn("alert", responses[1].data)
        self.assertEqual(AlerteHistorique.objects.first().message, "Température élevée (> 8 °C)")

    def test_readings_api_paginates(self):
        SensorReading.objects.create(temperature=5.0, humidity=60)
        SensorReading.objects.create(temperature=6.0, humidity=65)

        response = self.client.get(reverse("api_readings"), {"page_size": 1})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 2)
        self.assertEqual(len(response.data["readings"]), 1)
        self.assertTrue(response.data["has_next"])

    def test_readings_api_rejects_invalid_page_size(self):
        response = self.client.get(reverse("api_readings"), {"page_size": 0})

        self.assertEqual(response.status_code, 400)

    @patch("sensor_data.views.send_telegram_alert")
    def test_alert_post_sends_telegram_notification(self, send_alert):
        response = self.client.post(
            reverse("api_alerts"),
            {
                "numero_alerte": 2,
                "operateur": "Opérateur 1",
                "temperature": 9,
                "humidity": 70,
                "message": "Température élevée",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["telegram"]["status"], "sent")
        send_alert.assert_called_once()

    @patch("sensor_data.views.send_telegram_alert", side_effect=TelegramConfigurationError)
    def test_alert_is_saved_when_telegram_is_not_configured(self, send_alert):
        response = self.client.post(
            reverse("api_alerts"),
            {"temperature": 9, "humidity": 70},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["telegram"]["status"], "not_configured")

    @patch("sensor_data.views.send_telegram_alert", side_effect=TelegramDeliveryError)
    def test_alert_is_saved_when_telegram_delivery_fails(self, send_alert):
        response = self.client.post(
            reverse("api_alerts"),
            {"temperature": 9, "humidity": 70},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["telegram"]["status"], "failed")


class TelegramSenderTests(APITestCase):
    @override_settings(TELEGRAM_BOT_TOKEN="test-token", TELEGRAM_CHAT_ID="test-chat")
    @patch("sensor_data.telegram.urlopen")
    def test_sender_posts_alert_to_telegram(self, urlopen):
        response = urlopen.return_value.__enter__.return_value
        response.read.return_value = b'{"ok":true}'
        alert = type("Alert", (), {
            "numero_alerte": 1,
            "operateur": "Opérateur 1",
            "temperature": 9.0,
            "humidity": 70.0,
            "message": "Température élevée",
        })()

        send_telegram_alert(alert)

        request = urlopen.call_args.args[0]
        self.assertEqual(
            request.full_url,
            "https://api.telegram.org/bottest-token/sendMessage",
        )
        self.assertEqual(json.loads(request.data)["chat_id"], "test-chat")

    @override_settings(TELEGRAM_BOT_TOKEN="test-token", TELEGRAM_CHAT_ID="test-chat")
    @patch(
        "sensor_data.telegram.urlopen",
        side_effect=HTTPError(
            "https://api.telegram.org/bottest-token/sendMessage",
            401,
            "Unauthorized",
            {},
            BytesIO(b'{"ok":false,"description":"Unauthorized"}'),
        ),
    )
    def test_sender_reports_telegram_api_error(self, urlopen):
        alert = type("Alert", (), {
            "numero_alerte": 1,
            "operateur": "Opérateur 1",
            "temperature": 9.0,
            "humidity": 70.0,
            "message": "Température élevée",
        })()

        with self.assertRaisesRegex(TelegramDeliveryError, "HTTP 401: Unauthorized"):
            send_telegram_alert(alert)

    @override_settings(TELEGRAM_BOT_TOKEN="test-token", TELEGRAM_CHAT_ID="test-chat")
    @patch("sensor_data.telegram.urlopen", side_effect=URLError("Connection refused"))
    def test_sender_reports_network_error_without_url_or_token(self, urlopen):
        alert = type("Alert", (), {
            "numero_alerte": 1,
            "operateur": "Opérateur 1",
            "temperature": 9.0,
            "humidity": 70.0,
            "message": "Température élevée",
        })()

        with self.assertRaisesRegex(TelegramDeliveryError, "Connection refused") as error:
            send_telegram_alert(alert)

        self.assertNotIn("test-token", str(error.exception))

    @override_settings(TELEGRAM_BOT_TOKEN="", TELEGRAM_CHAT_ID="")
    def test_sender_requires_token_and_chat_id(self):
        with self.assertRaises(TelegramConfigurationError):
            send_telegram_alert(object())
>>>>>>> 917e28abe75bdb3f52d0c1061637584c7a7883ff
