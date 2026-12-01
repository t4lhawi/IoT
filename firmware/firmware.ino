#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <DHT.h>

// --- 1. Paramètres Wi-Fi (2.4 GHz uniquement) ---
const char* ssid = "Test";
const char* password = "Test";

// --- 2. Adresse de l'API Django ---
const char* serverUrl = "https://mohamedtalhaouii.pythonanywhere.com/api/data/";

// --- 3. Configuration du capteur DHT11 ---
#define DHTPIN 4        // DATA du DHT11 sur GPIO4
#define DHTTYPE DHT11
DHT dht(DHTPIN, DHTTYPE);

WiFiClientSecure secureClient;

unsigned long lastSend = 0;
const unsigned long interval = 10000; // Envoi toutes les 10 secondes

void setup_wifi() {
  Serial.print("Connexion au Wi-Fi : ");
  Serial.println(ssid);

  WiFi.mode(WIFI_STA);
  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nWi-Fi connecté ! Adresse IP : ");
  Serial.println(WiFi.localIP());
}

void setup() {
  Serial.begin(115200);
  dht.begin();
  setup_wifi();

  // Ignore la vérification du certificat (simple, mais moins sécurisé)
  secureClient.setInsecure();
}

void loop() {
  // Reconnexion Wi-Fi si nécessaire
  if (WiFi.status() != WL_CONNECTED) {
    WiFi.reconnect();
    delay(1000);
    return;
  }

  unsigned long now = millis();
  if (now - lastSend >= interval) {
    lastSend = now;

    float humidity = dht.readHumidity();
    float temperature = dht.readTemperature();

    if (isnan(humidity) || isnan(temperature)) {
      Serial.println("Erreur de lecture du capteur DHT11 !");
      return;
    }

    String payload = "{\"temperature\": " + String(temperature, 1) +
                     ", \"humidity\": " + String(humidity, 1) + "}";

    HTTPClient http;
    http.setTimeout(10000);
    http.begin(secureClient, serverUrl);
    http.addHeader("Content-Type", "application/json");
    int httpCode = http.POST(payload);

    if (httpCode >= 200 && httpCode < 300) {
      Serial.println("Données envoyées à Django : " + payload);
    } else {
      Serial.print("Échec de l'envoi HTTP (code=");
      Serial.print(httpCode);
      Serial.println(")");
      if (httpCode < 0) {
        Serial.println(http.errorToString(httpCode));
      }
    }

    http.end();
  }
}