#include <Arduino.h>
#include <ArduinoJson.h>
#include <DHT.h>
#include <HTTPClient.h>
#include <PubSubClient.h>
#include <WiFi.h>
#include <esp_camera.h>
#include <esp_task_wdt.h>
#include <stdlib.h>
#include <time.h>

#ifdef PLANTAI_USB_BENCH
#include "secrets.example.h"
#else
#include "secrets.h"
#endif


// identité et protocole
constexpr char DEVICE_ID[] = "plantai-esp32-01";
constexpr char SCHEMA_VERSION[] = "1.0";
constexpr char ENVIRONMENT_TOPIC[] = "plantai/telemetry/environment";
constexpr char SUBSTRATE_TOPIC[] = "plantai/telemetry/substrate";
constexpr char STATUS_TOPIC[] = "plantai/device/status";
constexpr char IRRIGATION_COMMAND_TOPIC[] = "plantai/action/irrigation/set";
constexpr char LIGHT_COMMAND_TOPIC[] = "plantai/action/light/set";
constexpr char ACTION_RESULT_TOPIC[] = "plantai/action/result";

// pinout GOOUUU ESP32-S3-CAM N16R8
constexpr int CAMERA_PWDN_PIN = -1;
constexpr int CAMERA_RESET_PIN = -1;
constexpr int CAMERA_XCLK_PIN = 15;
constexpr int CAMERA_SIOD_PIN = 4;
constexpr int CAMERA_SIOC_PIN = 5;
constexpr int CAMERA_Y9_PIN = 16;
constexpr int CAMERA_Y8_PIN = 17;
constexpr int CAMERA_Y7_PIN = 18;
constexpr int CAMERA_Y6_PIN = 12;
constexpr int CAMERA_Y5_PIN = 10;
constexpr int CAMERA_Y4_PIN = 8;
constexpr int CAMERA_Y3_PIN = 9;
constexpr int CAMERA_Y2_PIN = 11;
constexpr int CAMERA_VSYNC_PIN = 6;
constexpr int CAMERA_HREF_PIN = 7;
constexpr int CAMERA_PCLK_PIN = 13;
constexpr int RESERVOIR_ADC_PIN = 2;
constexpr int SHARED_ADC_PIN = 1;
constexpr int SOIL_POWER_PIN = 41;
constexpr int KY018_POWER_PIN = 42;
constexpr int DHT_PIN = 14;
constexpr int PUMP_PIN = 21;
constexpr int LIGHT_PIN = 47;
constexpr int LIGHT_PWM_CHANNEL = 7;

// acquisition analogique interne
constexpr int ANALOG_RESOLUTION_BITS = 12;
constexpr int ANALOG_SAMPLE_COUNT = 8;
constexpr unsigned long ANALOG_SETTLE_MS = 5;

// limites M0 locales au firmware
constexpr unsigned long MIN_PUMP_DURATION_MS = 100;
constexpr unsigned long MAX_PUMP_DURATION_MS = 3000;
#ifdef PLANTAI_M0_VERIFY
constexpr unsigned long TELEMETRY_INTERVAL_MS = 5000;
constexpr unsigned long IMAGE_INTERVAL_MS = 30000;
#else
constexpr unsigned long TELEMETRY_INTERVAL_MS = 60000;
constexpr unsigned long IMAGE_INTERVAL_MS = 24UL * 60UL * 60UL * 1000UL;
#endif
constexpr unsigned long STATUS_INTERVAL_MS = 10000;
constexpr unsigned long MQTT_RECONNECT_INTERVAL_MS = 5000;
constexpr unsigned long LIGHT_COMMAND_LEASE_MS = 5UL * 60UL * 1000UL;
constexpr int WATCHDOG_TIMEOUT_S = 30;

WiFiClient wifiClient;
PubSubClient mqttClient(wifiClient);
DHT dht(DHT_PIN, DHT11);

bool cameraReady = false;
bool sensorsReady = false;
bool pumpEnabled = false;
int lightIntensityPct = 0;
String pumpActionId;
unsigned long pumpStartedAt = 0;
unsigned long pumpStopAt = 0;
unsigned long lastLightCommandAt = 0;
unsigned long lastTelemetryAt = 0;
unsigned long lastStatusAt = 0;
unsigned long lastImageAttemptAt = 0;
unsigned long lastMqttAttemptAt = 0;


void publishStatus();
void publishActionResult(
    const String &actionId,
    const char *actionType,
    const char *status,
    JsonObjectConst requested,
    const String &message,
    long actualDurationMs = -1
);


void setLightIntensity(int intensityPct) {
    // applique une intensité PWM bornée

    int boundedIntensity = constrain(intensityPct, 0, 100);
    int duty = map(boundedIntensity, 0, 100, 0, 255);
    ledcWrite(LIGHT_PWM_CHANNEL, duty);
    lightIntensityPct = boundedIntensity;
}


void setSafeOutputs() {
    // force les deux actionneurs dans leur état sûr électrique

    digitalWrite(PUMP_PIN, LOW);
    pumpEnabled = false;
    setLightIntensity(0);
}


bool timestampReady() {
    // vérifie que NTP a produit une heure crédible

    time_t now;
    time(&now);

    return now > 1700000000;
}


String timestampNow() {
    // formate l'heure UTC selon le protocole

    time_t now;
    time(&now);
    struct tm utcTime;
    gmtime_r(&now, &utcTime);
    char buffer[25];
    strftime(buffer, sizeof(buffer), "%Y-%m-%dT%H:%M:%SZ", &utcTime);

    return String(buffer);
}


bool parseUtcTimestamp(const char *value, time_t &result) {
    // accepte un timestamp UTC avec secondes fractionnaires optionnelles

    if (value == nullptr) {
        return false;
    }

    struct tm parsed = {};
    char *end = strptime(value, "%Y-%m-%dT%H:%M:%S", &parsed);
    if (end == nullptr) {
        return false;
    }
    while (*end != '\0' && *end != 'Z' && *end != '+' && *end != '-') {
        end++;
    }
    if (*end != 'Z') {
        return false;
    }

    result = mktime(&parsed);

    return result > 0;
}


bool publishJson(const char *topic, JsonDocument &document) {
    // sérialise et publie un message JSON compact

    String payload;
    serializeJson(document, payload);

    return mqttClient.publish(topic, payload.c_str(), false);
}


void addDeviceEnvelope(JsonDocument &document) {
    // ajoute les champs communs émis par l'ESP32

    document["schema_version"] = SCHEMA_VERSION;
    document["device_id"] = DEVICE_ID;
    document["timestamp"] = timestampNow();
}


void publishActionResult(
    const String &actionId,
    const char *actionType,
    const char *status,
    JsonObjectConst requested,
    const String &message,
    long actualDurationMs
) {
    // publie l'acquittement d'une commande

    if (!mqttClient.connected() || !timestampReady()) {
        return;
    }

    JsonDocument document;
    addDeviceEnvelope(document);
    document["action_id"] = actionId;
    document["action_type"] = actionType;
    document["status"] = status;
    if (actualDurationMs >= 0) {
        document["actual_duration_ms"] = actualDurationMs;
    } else {
        document["actual_duration_ms"] = nullptr;
    }
    document["requested"].set(requested);
    document["message"] = message;
    publishJson(ACTION_RESULT_TOPIC, document);

    // diagnostic série
    String logContent = "action ";
    logContent += actionId;
    logContent += ": ";
    logContent += status;
    Serial.println(logContent);
}


bool commandEnvelopeIsValid(JsonDocument &document, String &reason) {
    // valide la cible, la version et l'expiration d'une commande

    const char *schemaVersion = document["schema_version"];
    const char *deviceId = document["device_id"];
    const char *actionId = document["action_id"];
    const char *issued = document["timestamp"];
    const char *expiry = document["expires_at"];
    if (schemaVersion == nullptr || strcmp(schemaVersion, SCHEMA_VERSION) != 0) {
        reason = "unsupported schema version";

        return false;
    }
    if (deviceId == nullptr || strcmp(deviceId, DEVICE_ID) != 0) {
        reason = "wrong device";

        return false;
    }
    if (actionId == nullptr || strlen(actionId) == 0) {
        reason = "missing action_id";

        return false;
    }

    time_t issuedAt;
    time_t expiresAt;
    time_t now;
    time(&now);
    bool issuedIsValid = parseUtcTimestamp(issued, issuedAt);
    bool expiryIsValid = parseUtcTimestamp(expiry, expiresAt);
    if (!timestampReady() || !issuedIsValid || !expiryIsValid) {
        reason = "invalid time state";

        return false;
    }
    if (expiresAt <= issuedAt) {
        reason = "invalid command time window";

        return false;
    }
    if (expiresAt <= now) {
        reason = "expired command";

        return false;
    }

    return true;
}


void handleIrrigationCommand(JsonDocument &document) {
    // démarre une impulsion de pompe bornée et non bloquante

    const char *actionIdValue = document["action_id"] | "unknown";
    String actionId(actionIdValue);
    JsonObjectConst requested = document.as<JsonObjectConst>();
    String reason;
    if (!commandEnvelopeIsValid(document, reason)) {
        if (reason != "wrong device") {
            setSafeOutputs();
            publishActionResult(
                actionId,
                "irrigation",
                "rejected",
                requested,
                reason
            );
        }

        return;
    }

    unsigned long durationMs = document["duration_ms"] | 0;
    bool durationIsSafe = durationMs >= MIN_PUMP_DURATION_MS;
    durationIsSafe = durationIsSafe && durationMs <= MAX_PUMP_DURATION_MS;
    if (!durationIsSafe || pumpEnabled) {
        reason = pumpEnabled ? "pump already active" : "unsafe duration_ms";
        setSafeOutputs();
        publishActionResult(
            actionId,
            "irrigation",
            "rejected",
            requested,
            reason
        );

        return;
    }

    // impulsion bornée, arrêtée dans loop
    pumpActionId = actionId;
    pumpStartedAt = millis();
    pumpStopAt = pumpStartedAt + durationMs;
    pumpEnabled = true;
    digitalWrite(PUMP_PIN, HIGH);
    publishStatus();
}


void handleLightingCommand(JsonDocument &document) {
    // applique une commande lumineuse avec bail fini

    const char *actionIdValue = document["action_id"] | "unknown";
    String actionId(actionIdValue);
    JsonObjectConst requested = document.as<JsonObjectConst>();
    String reason;
    if (!commandEnvelopeIsValid(document, reason)) {
        if (reason != "wrong device") {
            setSafeOutputs();
            publishActionResult(
                actionId,
                "lighting",
                "rejected",
                requested,
                reason
            );
        }

        return;
    }

    bool enabled = document["enabled"] | false;
    int intensityPct = document["intensity_pct"] | -1;
    bool intensityIsSafe = intensityPct >= 0 && intensityPct <= 100;
    bool disabledIsConsistent = enabled || intensityPct == 0;
    if (!intensityIsSafe || !disabledIsConsistent) {
        setSafeOutputs();
        publishActionResult(
            actionId,
            "lighting",
            "rejected",
            requested,
            "invalid light command"
        );

        return;
    }

    setLightIntensity(intensityPct);
    lastLightCommandAt = millis();
    publishStatus();
    publishActionResult(
        actionId,
        "lighting",
        "executed",
        requested,
        "light output updated"
    );
}


void mqttMessageReceived(char *topic, byte *payload, unsigned int length) {
    // parse et distribue une commande reçue

    JsonDocument document;
    DeserializationError error = deserializeJson(document, payload, length);
    if (error) {
        setSafeOutputs();
        publishStatus();

        return;
    }

    if (strcmp(topic, IRRIGATION_COMMAND_TOPIC) == 0) {
        handleIrrigationCommand(document);
    } else if (strcmp(topic, LIGHT_COMMAND_TOPIC) == 0) {
        handleLightingCommand(document);
    }
}


void connectWifi() {
    // démarre le Wi-Fi avec une attente initiale bornée

    WiFi.mode(WIFI_STA);
    WiFi.setHostname(DEVICE_ID);
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

    unsigned long deadline = millis() + 20000;
    while (WiFi.status() != WL_CONNECTED && (long)(millis() - deadline) < 0) {
        delay(250);
        esp_task_wdt_reset();
    }
}


void connectMqtt() {
    // tente une connexion au broker et restaure les abonnements

    if (WiFi.status() != WL_CONNECTED || mqttClient.connected()) {
        return;
    }

    lastMqttAttemptAt = millis();
    if (!mqttClient.connect(DEVICE_ID)) {
        String logContent = "MQTT connection failed, state=";
        logContent += mqttClient.state();
        Serial.println(logContent);

        return;
    }

    mqttClient.subscribe(IRRIGATION_COMMAND_TOPIC, 1);
    mqttClient.subscribe(LIGHT_COMMAND_TOPIC, 1);
    publishStatus();
    Serial.println("MQTT connected");
}


bool initializeCamera() {
    // initialise la caméra avec le pinout officiel ESP32-S3-EYE

    camera_config_t config = {};
    config.ledc_channel = LEDC_CHANNEL_0;
    config.ledc_timer = LEDC_TIMER_0;
    config.pin_d0 = CAMERA_Y2_PIN;
    config.pin_d1 = CAMERA_Y3_PIN;
    config.pin_d2 = CAMERA_Y4_PIN;
    config.pin_d3 = CAMERA_Y5_PIN;
    config.pin_d4 = CAMERA_Y6_PIN;
    config.pin_d5 = CAMERA_Y7_PIN;
    config.pin_d6 = CAMERA_Y8_PIN;
    config.pin_d7 = CAMERA_Y9_PIN;
    config.pin_xclk = CAMERA_XCLK_PIN;
    config.pin_pclk = CAMERA_PCLK_PIN;
    config.pin_vsync = CAMERA_VSYNC_PIN;
    config.pin_href = CAMERA_HREF_PIN;
    config.pin_sccb_sda = CAMERA_SIOD_PIN;
    config.pin_sccb_scl = CAMERA_SIOC_PIN;
    config.pin_pwdn = CAMERA_PWDN_PIN;
    config.pin_reset = CAMERA_RESET_PIN;
    config.xclk_freq_hz = 20000000;
    config.pixel_format = PIXFORMAT_JPEG;
    config.frame_size = FRAMESIZE_VGA;
    config.jpeg_quality = 12;
    config.fb_count = psramFound() ? 2 : 1;
    config.grab_mode = psramFound() ? CAMERA_GRAB_LATEST : CAMERA_GRAB_WHEN_EMPTY;
    config.fb_location = psramFound() ? CAMERA_FB_IN_PSRAM : CAMERA_FB_IN_DRAM;

    esp_err_t result = esp_camera_init(&config);

    return result == ESP_OK;
}


int readAnalogAveraged(int pin) {
    // moyenne plusieurs conversions pour lisser le bruit de l'ADC interne

    long total = 0;
    for (int sample = 0; sample < ANALOG_SAMPLE_COUNT; sample++) {
        total += analogRead(pin);
    }

    return (int)(total / ANALOG_SAMPLE_COUNT);
}


int readGatedSensor(int powerPin) {
    // alimente un seul capteur du noeud partagé, mesure, puis le déconnecte

    pinMode(powerPin, OUTPUT);
    digitalWrite(powerPin, HIGH);
    delay(ANALOG_SETTLE_MS);
    int value = readAnalogAveraged(SHARED_ADC_PIN);

    // haute impédance: l'autre capteur du noeud peut être mesuré sans interférence
    pinMode(powerPin, INPUT);

    return value;
}


void publishTelemetry() {
    // lit les capteurs M0 et publie deux messages normalisés

    if (!mqttClient.connected() || !timestampReady()) {
        return;
    }

    // acquisition brute
    float temperatureC = dht.readTemperature();
    float humidityPct = dht.readHumidity();
    int soilRaw = 0;
    int reservoirRaw = 0;
    int lightRaw = 0;
    if (sensorsReady) {
        reservoirRaw = readAnalogAveraged(RESERVOIR_ADC_PIN);
        soilRaw = readGatedSensor(SOIL_POWER_PIN);
        lightRaw = readGatedSensor(KY018_POWER_PIN);
    }
    bool dhtIsValid = !isnan(temperatureC) && !isnan(humidityPct);

    // atmosphère et lumière
    JsonDocument environment;
    addDeviceEnvelope(environment);
    if (dhtIsValid) {
        environment["temperature_c"] = temperatureC;
        environment["humidity_pct"] = humidityPct;
    } else {
        environment["temperature_c"] = nullptr;
        environment["humidity_pct"] = nullptr;
    }
    if (sensorsReady) {
        environment["light_raw"] = lightRaw;
    } else {
        environment["light_raw"] = nullptr;
    }
    environment["quality"] = dhtIsValid && sensorsReady ? "ok" : "degraded";
    publishJson(ENVIRONMENT_TOPIC, environment);

    // substrat et réservoir
    JsonDocument substrate;
    addDeviceEnvelope(substrate);
    if (sensorsReady) {
        substrate["substrate_moisture_raw"] = soilRaw;
        substrate["reservoir_level_raw"] = reservoirRaw;
    } else {
        substrate["substrate_moisture_raw"] = nullptr;
        substrate["reservoir_level_raw"] = nullptr;
    }
    substrate["quality"] = sensorsReady ? "ok" : "invalid";
    publishJson(SUBSTRATE_TOPIC, substrate);
}


void publishStatus() {
    // publie la connectivité, les périphériques et les actionneurs

    if (!mqttClient.connected() || !timestampReady()) {
        return;
    }

    JsonDocument document;
    addDeviceEnvelope(document);
    document["uptime_s"] = millis() / 1000;
    document["wifi_rssi_dbm"] = WiFi.status() == WL_CONNECTED ? WiFi.RSSI() : 0;
    document["mqtt_connected"] = mqttClient.connected();
    document["camera_ready"] = cameraReady;
    document["sensors_ready"] = sensorsReady;
    document["watchdog_enabled"] = true;
    document["reset_reason_code"] = esp_reset_reason();
    document["pump_enabled"] = pumpEnabled;
    document["light_intensity_pct"] = lightIntensityPct;
    publishJson(STATUS_TOPIC, document);
}


void uploadImage() {
    // capture et envoie un JPEG brut au backend

    if (!cameraReady || WiFi.status() != WL_CONNECTED || !timestampReady()) {
        return;
    }

    camera_fb_t *frame = esp_camera_fb_get();
    if (frame == nullptr || frame->format != PIXFORMAT_JPEG) {
        if (frame != nullptr) {
            esp_camera_fb_return(frame);
        }

        return;
    }

    String capturedAt = timestampNow();
    String imageUrl = String(API_BASE_URL) + "/api/v1/images";
    HTTPClient http;
    http.begin(imageUrl);
    http.addHeader("Content-Type", "image/jpeg");
    http.addHeader("X-Device-ID", DEVICE_ID);
    http.addHeader("X-Timestamp", capturedAt);
    http.addHeader("X-Schema-Version", SCHEMA_VERSION);
    int httpStatus = http.POST(frame->buf, frame->len);
    http.end();
    esp_camera_fb_return(frame);

    // diagnostic série
    String logContent = "JPEG upload HTTP ";
    logContent += httpStatus;
    Serial.println(logContent);
}


void stopCompletedPumpPulse() {
    // arrête une impulsion terminée et publie sa durée mesurée

    if (!pumpEnabled || (long)(millis() - pumpStopAt) < 0) {
        return;
    }

    digitalWrite(PUMP_PIN, LOW);
    pumpEnabled = false;
    long actualDurationMs = millis() - pumpStartedAt;

    JsonDocument requestedDocument;
    requestedDocument["duration_ms"] = pumpStopAt - pumpStartedAt;
    JsonObjectConst requested = requestedDocument.as<JsonObjectConst>();
    publishStatus();
    publishActionResult(
        pumpActionId,
        "irrigation",
        "executed",
        requested,
        "pump pulse completed",
        actualDurationMs
    );
    pumpActionId = "";
}


void enforceOutputLease() {
    // repasse à OFF sur perte réseau ou expiration du bail lumineux

    bool disconnected = WiFi.status() != WL_CONNECTED || !mqttClient.connected();
    bool lightLeaseExpired = lightIntensityPct > 0;
    lightLeaseExpired = lightLeaseExpired && millis() - lastLightCommandAt > LIGHT_COMMAND_LEASE_MS;
    if (!disconnected && !lightLeaseExpired) {
        return;
    }

    setSafeOutputs();
}


#ifdef PLANTAI_USB_BENCH
void publishUsbStatus() {
    // observe le banc sans réseau ni commande d'actionnement

    size_t jpegBytes = 0;
    if (cameraReady) {
        camera_fb_t *frame = esp_camera_fb_get();
        if (frame != nullptr) {
            bool isJpeg = frame->format == PIXFORMAT_JPEG && frame->len >= 4;
            isJpeg = isJpeg && frame->buf[0] == 0xff && frame->buf[1] == 0xd8;
            isJpeg = isJpeg && frame->buf[frame->len - 2] == 0xff;
            isJpeg = isJpeg && frame->buf[frame->len - 1] == 0xd9;
            if (isJpeg) {
                jpegBytes = frame->len;
            }
            esp_camera_fb_return(frame);
        }
    }

    JsonDocument document;
    document["profile"] = "esp32-s3-cam-usb-bench";
    document["uptime_ms"] = millis();
    document["reset_reason_code"] = esp_reset_reason();
    document["flash_bytes"] = ESP.getFlashChipSize();
    document["psram_bytes"] = ESP.getPsramSize();
    document["free_psram_bytes"] = ESP.getFreePsram();
    document["camera_ready"] = cameraReady;
    document["jpeg_bytes"] = jpegBytes;
    document["pump_pin_low"] = digitalRead(PUMP_PIN) == LOW;
    document["light_pin_low"] = digitalRead(LIGHT_PIN) == LOW;

    // logging
    String logContent;
    serializeJson(document, logContent);
    Serial.println(logContent);
}
#endif


void setup() {
    // initialise les sorties avant le réseau et les périphériques

    // état sûr avant toute opération bloquante
    pinMode(PUMP_PIN, OUTPUT);
    pinMode(LIGHT_PIN, OUTPUT);
    digitalWrite(PUMP_PIN, LOW);
    digitalWrite(LIGHT_PIN, LOW);
    pinMode(SOIL_POWER_PIN, INPUT);
    pinMode(KY018_POWER_PIN, INPUT);

    // diagnostic et watchdog
    Serial.begin(115200);
    esp_task_wdt_init(WATCHDOG_TIMEOUT_S, true);
    esp_task_wdt_add(nullptr);

    // capteurs, caméra et PWM
    analogReadResolution(ANALOG_RESOLUTION_BITS);
    analogSetAttenuation(ADC_11db);
    // TODO: l'ADC interne ne détecte pas un capteur absent, contrairement à l'ACK I2C de l'ADS1115
    sensorsReady = true;
    dht.begin();
    cameraReady = initializeCamera();
    ledcSetup(LIGHT_PWM_CHANNEL, 5000, 8);
    ledcAttachPin(LIGHT_PIN, LIGHT_PWM_CHANNEL);
    setSafeOutputs();

#ifdef PLANTAI_USB_BENCH
    publishUsbStatus();
    return;
#endif

    // réseau local et horloge UTC
    connectWifi();
    if (WiFi.status() == WL_CONNECTED) {
        String logContent = "Wi-Fi connected: ";
        logContent += WiFi.localIP().toString();
        Serial.println(logContent);
    } else {
        Serial.println("Wi-Fi initial connection failed");
    }
    setenv("TZ", "UTC0", 1);
    tzset();
    configTime(0, 0, "pool.ntp.org", "time.nist.gov");
    mqttClient.setServer(MQTT_HOST, MQTT_PORT);
    mqttClient.setCallback(mqttMessageReceived);
    mqttClient.setBufferSize(1024);
    connectMqtt();

    // résumé matériel
    String logContent = "boot: camera=";
    logContent += cameraReady ? "ok" : "failed";
    logContent += ", ADC=";
    logContent += sensorsReady ? "ok" : "failed";
    logContent += ", PSRAM=";
    logContent += psramFound() ? "ok" : "failed";
    logContent += ", reset_reason=";
    logContent += esp_reset_reason();
    Serial.println(logContent);
}


void loop() {
    // maintient connectivité, actions bornées et acquisition périodique

    esp_task_wdt_reset();
#ifdef PLANTAI_USB_BENCH
    if (millis() - lastStatusAt >= 1000) {
        lastStatusAt = millis();
        publishUsbStatus();
    }
    delay(10);
    return;
#endif

    mqttClient.loop();
    stopCompletedPumpPulse();
    enforceOutputLease();

    // reconnexion sans boucle bloquante
    if (WiFi.status() != WL_CONNECTED) {
        WiFi.reconnect();
    }
    bool mqttRetryDue = millis() - lastMqttAttemptAt >= MQTT_RECONNECT_INTERVAL_MS;
    if (!mqttClient.connected() && mqttRetryDue) {
        connectMqtt();
    }

    // publications immédiates au boot puis périodiques
    if (lastTelemetryAt == 0 || millis() - lastTelemetryAt >= TELEMETRY_INTERVAL_MS) {
        lastTelemetryAt = millis();
        publishTelemetry();
    }
    if (lastStatusAt == 0 || millis() - lastStatusAt >= STATUS_INTERVAL_MS) {
        lastStatusAt = millis();
        publishStatus();
    }
    if (lastImageAttemptAt == 0 || millis() - lastImageAttemptAt >= IMAGE_INTERVAL_MS) {
        lastImageAttemptAt = millis();
        uploadImage();
    }

    delay(10);
}
