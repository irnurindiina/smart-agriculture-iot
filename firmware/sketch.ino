// Smart Agriculture node for ESP32 (Wokwi simulation).
// Reads soil moisture, temperature and humidity, runs the pump and talks MQTT.
//
// In Wokwi the potentiometer stands in for a soil-moisture sensor and the
// blue LED stands in for the water pump.

#include <ArduinoJson.h>
#include <DHTesp.h>
#include <PubSubClient.h>
#include <WiFi.h>

// Must match FARM_ID in the .env file on your computer.
const char* FARM_ID = "farm-changeme";

const char* WIFI_SSID = "Wokwi-GUEST";
const char* WIFI_PASSWORD = "";
const char* MQTT_BROKER = "broker.hivemq.com";

const int SOIL_PIN = 34;
const int DHT_PIN = 15;
const int PUMP_PIN = 26;

const float PUMP_ON_BELOW = 35;   // percent
const float PUMP_OFF_ABOVE = 45;  // percent
const unsigned long SEND_INTERVAL = 3000;  // milliseconds

WiFiClient wifi;
PubSubClient mqtt(wifi);
DHTesp dht;

String telemetryTopic;
String commandTopic;
String mode = "AUTO";
bool pumpOn = false;
unsigned long lastSend = 0;
unsigned long lastConnectTry = 0;

float readSoilMoisture() {
  // 12-bit ADC: 0 to 4095 becomes 0 to 100 percent.
  return analogRead(SOIL_PIN) * 100.0 / 4095.0;
}

void updatePump(float moisture) {
  if (mode == "ON") {
    pumpOn = true;
  } else if (mode == "OFF") {
    pumpOn = false;
  } else if (moisture < PUMP_ON_BELOW) {
    pumpOn = true;
  } else if (moisture >= PUMP_OFF_ABOVE) {
    pumpOn = false;
  }  // Between the limits: keep the current state, so the pump does not flicker.
  digitalWrite(PUMP_PIN, pumpOn ? HIGH : LOW);
}

// Runs when the dashboard sends a command such as {"mode":"ON"}.
void onCommand(char* topic, byte* payload, unsigned int length) {
  JsonDocument doc;
  if (deserializeJson(doc, payload, length)) {
    Serial.println("Ignored command: not valid JSON");
    return;
  }
  String requested = doc["mode"] | "";
  if (requested == "AUTO" || requested == "ON" || requested == "OFF") {
    mode = requested;
    lastSend = 0;  // Report the new state straight away.
    Serial.println("Pump mode: " + mode);
  }
}

void sendTelemetry(float moisture) {
  TempAndHumidity air = dht.getTempAndHumidity();
  if (dht.getStatus() != DHTesp::ERROR_NONE) {
    Serial.println("DHT22 read failed, skipping this message");
    return;
  }
  JsonDocument doc;
  doc["soil_moisture"] = round(moisture * 10) / 10.0;
  doc["temperature"] = round(air.temperature * 10) / 10.0;
  doc["humidity"] = round(air.humidity * 10) / 10.0;
  doc["pump"] = pumpOn ? "ON" : "OFF";
  doc["mode"] = mode;
  doc["source"] = "wokwi";

  char message[200];
  serializeJson(doc, message, sizeof(message));
  bool sent = mqtt.publish(telemetryTopic.c_str(), message);
  Serial.println(String(sent ? "Sent " : "NOT sent ") + message);
}

void connectMqtt() {
  // Try at most every 3 seconds, without stopping the pump control.
  if (millis() - lastConnectTry < 3000) return;
  lastConnectTry = millis();
  String clientId = String(FARM_ID) + "-" + String(random(0xffff), HEX);
  if (mqtt.connect(clientId.c_str())) {
    mqtt.subscribe(commandTopic.c_str());
    Serial.println("MQTT connected, listening on " + commandTopic);
  } else {
    Serial.println("MQTT failed, state " + String(mqtt.state()));
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PUMP_PIN, OUTPUT);
  dht.setup(DHT_PIN, DHTesp::DHT22);
  randomSeed(esp_random());

  telemetryTopic = String("smartagri/") + FARM_ID + "/telemetry";
  commandTopic = String("smartagri/") + FARM_ID + "/pump/set";

  WiFi.begin(WIFI_SSID, WIFI_PASSWORD, 6);
  Serial.print("Connecting to Wi-Fi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(250);
    Serial.print(".");
  }
  Serial.println(" connected");

  mqtt.setServer(MQTT_BROKER, 1883);
  mqtt.setCallback(onCommand);
}

void loop() {
  if (!mqtt.connected()) connectMqtt();
  mqtt.loop();

  if (lastSend == 0 || millis() - lastSend >= SEND_INTERVAL) {
    lastSend = millis();
    float moisture = readSoilMoisture();
    updatePump(moisture);
    if (mqtt.connected()) sendTelemetry(moisture);
  }
  delay(10);
}
