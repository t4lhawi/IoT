#include <ESP8266WiFi.h>
#include <PubSubClient.h>
#include <DHT.h>

// --- 1. Paramètres Wi-Fi ---
const char* ssid = "Test";
const char* password = "Test";

// --- 2. Paramètres Mosquitto (MQTT) ---
const char* mqtt_server = "broker.hivemq.com";
const int mqtt_port = 1883;
const char* mqtt_topic = "nouhaila7/esp8266/dht11";

// --- 3. Configuration du capteur DHT11 ---
#define DHTPIN D4      // Broche DATA du DHT11 branchée sur D4 (GPIO2)
#define DHTTYPE DHT11
DHT dht(DHTPIN, DHTTYPE);

WiFiClient espClient;
PubSubClient client(espClient);

unsigned long lastSend = 0;
const unsigned long interval = 10000; // Envoi toutes les 10 secondes

void setup_wifi() {
  delay(10);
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

void reconnect_mqtt() {
  while (!client.connected()) {
    Serial.print("Connexion à Mosquitto...");
    String clientId = "ESP8266-Nouhaila-" + String(random(0xffff), HEX);

    if (client.connect(clientId.c_str())) {
      Serial.println(" connecté !");
    } else {
      Serial.print(" échec (code=");
      Serial.print(client.state());
      Serial.println("). Nouvel essai dans 5 secondes...");
      delay(5000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  dht.begin();
  setup_wifi();
  client.setServer(mqtt_server, mqtt_port);
}

void loop() {
  if (!client.connected()) {
    reconnect_mqtt();
  }
  client.loop();

  unsigned long now = millis();
  if (now - lastSend >= interval) {
    lastSend = now;

    float humidity = dht.readHumidity();
    float temperature = dht.readTemperature();

    if (isnan(humidity) || isnan(temperature)) {
      Serial.println("Erreur de lecture du capteur DHT11 !");
      return;
    }

    // Format JSON attendu par l'API Django (/api/data/)
    String payload = "{\"temperature\": " + String(temperature, 1) +
                     ", \"humidity\": " + String(humidity, 1) + "}";

    if (client.publish(mqtt_topic, payload.c_str())) {
      Serial.println("Publié sur Mosquitto : " + payload);
    } else {
      Serial.println("Échec de la publication MQTT.");
    }
  }
}
