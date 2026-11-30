import os
import json
import time
import tempfile
import requests
import paho.mqtt.client as mqtt

try:
    from gtts import gTTS
except ImportError:
    gTTS = None

# --- Configuration MQTT & PythonAnywhere ---
BROKER = "broker.hivemq.com"
PORT = 1883
TOPIC = "nouhaila7/esp8266/dht11"
API_DATA_URL = "https://nouhaila7.pythonanywhere.com/api/data/"
API_ALERTS_URL = "https://nouhaila7.pythonanywhere.com/api/alerts/"

# --- Configuration Bot Telegram & Opérateurs ---
BOT_TOKEN = "9202132655:AAExOIG8AFAwd6yIk62T08OUBWcMvyTEHVI" # dylna hada "GSEIRBot"
CHAT_ID_OP1 = "8857732366"  # Alertes 1 à 4
CHAT_ID_OP2 = "8857732366"  # Alertes 5 à 9
CHAT_ID_OP3 = "8857732366"  # 10 alertes et plus

# --- Seuils Réfrigérateur & Temporisation ---
TEMP_MAX = 8.0         # Alerte si température > 8.0 °C
HUM_MAX = 85.0         # Alerte si humidité > 85.0 %
COOLDOWN_SECONDS = 30  # Délai entre deux incréments d'alerte (30s pour tester, 60 ou 120s en service)

last_alert_time = 0
alert_count = 0


def get_operator_target(count):
    if count >= 10:
        return "Opérateur 3", CHAT_ID_OP3
    elif count >= 5:
        return "Opérateur 2", CHAT_ID_OP2
    else:
        return "Opérateur 1", CHAT_ID_OP1


def save_alert_to_django(numero, operateur, temp, hum, resume):
    payload = {
        "numero_alerte": numero,
        "operateur": operateur,
        "temperature": temp,
        "humidity": hum,
        "message": resume,
    }
    try:
        r = requests.post(API_ALERTS_URL, json=payload, timeout=10)
        print(f"Historique enregistré sur le site -> Code : {r.status_code}", flush=True)
    except Exception as e:
        print("Erreur enregistrement historique Django :", e, flush=True)


def send_escalated_alert(temp, hum):
    global last_alert_time, alert_count
    now = time.time()

    if now - last_alert_time < COOLDOWN_SECONDS:
        reste = int(COOLDOWN_SECONDS - (now - last_alert_time))
        print(f"Alerte #{alert_count} active (prochaine dans {reste}s)", flush=True)
        return

    alert_count += 1
    operateur_nom, target_chat_id = get_operator_target(alert_count)

    raisons = []
    if temp > TEMP_MAX:
        raisons.append(f"température élevée ({temp} °C)")
    if hum > HUM_MAX:
        raisons.append(f"humidité élevée ({hum} %)")
    resume_texte = " et ".join(raisons).capitalize()

    texte_vocal = (
        f"Alerte numéro {alert_count}, destinée à {operateur_nom}. "
        f"Réfrigérateur hors seuil : {resume_texte}."
    )

    texte_message = (
        f"🚨 ALERTE FRIGO #{alert_count} — {operateur_nom.upper()} 🚨\n\n"
        f"• Motif : {resume_texte}\n"
        f"• Température : {temp} °C\n"
        f"• Humidité : {hum} %\n"
        f"• Compteur d'alertes consécutives : {alert_count}"
    )

    # 1. Enregistrement dans l'historique de l'interface Django
    save_alert_to_django(alert_count, operateur_nom, temp, hum, resume_texte)

    # 2. Envoi note vocale Telegram à l'opérateur concerné
    sent = False
    if gTTS is not None:
        audio_path = os.path.join(tempfile.gettempdir(), f"alerte_frigo_{alert_count}.mp3")
        try:
            tts = gTTS(text=texte_vocal, lang="fr")
            tts.save(audio_path)

            url_voice = f"https://api.telegram.org/bot{BOT_TOKEN}/sendVoice"
            with open(audio_path, "rb") as audio_file:
                r = requests.post(
                    url_voice,
                    data={"chat_id": target_chat_id, "caption": texte_message},
                    files={"voice": audio_file},
                    timeout=20,
                )
            if r.status_code == 200:
                sent = True
                print(f"Alerte #{alert_count} (vocale) envoyée à {operateur_nom} !", flush=True)
            else:
                print(f"Erreur Telegram ({operateur_nom}) :", r.text, flush=True)
        except Exception as e:
            print("Erreur vocale :", e, flush=True)
        finally:
            if os.path.exists(audio_path):
                os.remove(audio_path)

    # 3. Secours texte si la note vocale échoue
    if not sent:
        try:
            url_msg = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
            r_msg = requests.post(
                url_msg,
                json={"chat_id": target_chat_id, "text": texte_message},
                timeout=10,
            )
            if r_msg.status_code == 200:
                sent = True
                print(f"Alerte #{alert_count} (texte) envoyée à {operateur_nom} !", flush=True)
        except Exception as e:
            print("Erreur texte Telegram :", e, flush=True)

    if sent:
        last_alert_time = now


def on_connect(client, userdata, flags, reason_code, properties):
    print("Connecté à HiveMQ ! En écoute sur :", TOPIC, flush=True)
    client.subscribe(TOPIC)


def on_message(client, userdata, msg):
    global alert_count
    try:
        data = json.loads(msg.payload.decode("utf-8"))
        print("Reçu de l'ESP8266 :", data, flush=True)

        response = requests.post(API_DATA_URL, json=data, timeout=10)
        print("Envoyé au site web -> Code :", response.status_code, flush=True)

        temp = float(data.get("temperature", 0))
        hum = float(data.get("humidity", 0))

        if temp > TEMP_MAX or hum > HUM_MAX:
            send_escalated_alert(temp, hum)
        else:
            if alert_count > 0:
                print(f"Retour à la normale : compteur d'alertes ({alert_count}) remis à 0.", flush=True)
                alert_count = 0

    except Exception as e:
        print("Erreur :", e, flush=True)


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message
client.connect(BROKER, PORT, 60)
client.loop_forever()