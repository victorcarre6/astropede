# PlantAI — ESP32 et transport MQTT

Cette fiche décrit l'implémentation M0 située dans `backend/esp/` : firmware de la GOOUUU ESP32-S3-CAM N16R8, ingestion MQTT côté backend et outils utilisés pour prouver les contrats. Le choix électrique reste canonique dans [`lab/docs/HARDWARE.md`](../../lab/docs/HARDWARE.md), le montage pas à pas dans [`lab/docs/SCHEME.md`](../../lab/docs/SCHEME.md) et le gate courant dans [`lab/docs/ROADMAP.md`](../../lab/docs/ROADMAP.md).

> Source : pré-version du **05:09**, récupérée le **23:11 (2026)**. Les jalons M0–M8 cités ici renvoient à [legacy/MVP](../../lab/docs/legacy/MVP.md), pas aux quatre phases actuelles.

> **État au 28:11 :** installation autonome, 17 tests et trois profils compilés. Premier flash du profil USB de banc vérifié : 23 trames valides, caméra/JPEG, PSRAM disponible et lectures GPIO LOW. Aucun actionneur connecté ; qualité visuelle et tensions réelles non qualifiées. Les preuves et limites sont dans [ELN](../../lab/docs/ELN.md).

> **Avant tout essai actif de pompe :** corriger et tester les opérations bloquantes. Le POST JPEG synchrone peut retarder l’arrêt de la pompe piloté par `loop()`. Les bornes annoncées ci-dessous sont des paramètres logiciels, pas une preuve temporelle sur banc.

---

## Vue d'ensemble

```text
capteurs ─┐
caméra ───┼─> firmware ESP32 ── MQTT télémétrie/statut/résultat ─┐
pompe/LED <── firmware ESP32 <── MQTT commandes ─────────────────┤
          │                                                      ▼
          └──────── JPEG brut HTTP ─────────────────> FastAPI + SQLite
                                                                + filesystem
```

| Élément | Rôle |
|---|---|
| `firmware/platformio.ini` | cible N16R8, dépendances et profils de build |
| `firmware/include/secrets.h` | configuration réseau locale non versionnée |
| `firmware/src/main.cpp` | acquisition, image, transport, actionnement et sécurités locales |
| `mqtt/client.py` | validation et ingestion des messages ESP32 dans le backend |
| `backend/models/messages.py` | contrats Pydantic partagés par le backend, le simulateur et le vérificateur |
| `scripts/simulate_esp32.py` | double logiciel compatible avec les contrats M0 |
| `scripts/verify_m0.py` | vérification protocolaire et hardware avec rapport JSON |

Le firmware ne contient aucune logique IA, calibration scientifique ou décision agronomique. En M0, `scripts/verify_m0.py` publie directement les commandes de commissionnement uniquement avec `--allow-actuation`. Ce chemin n'appartient pas au futur runtime autonome : à partir de M4, une commande applicative devra passer par le service d'action et le Safety Guard déterministe.

---

## Cible matérielle et pinout

Le build cible **un seul GOOUUU ESP32-S3-CAM N16R8**, configuré comme `esp32-s3-devkitc-1` avec Flash 16 MB et PSRAM OPI 8 MB.

| Fonction | Broche / bus |
|---|---|
| caméra OV2640 | `GPIO4–13`, `GPIO15–18` selon `CAMERA_MODEL_ESP32S3_EYE` |
| niveau du réservoir | `GPIO2`, ADC1_CH1 dédié |
| humidité du substrat | `GPIO1`, ADC1_CH0 partagé |
| KY-018 | `GPIO1`, ADC1_CH0 partagé |
| alimentation commutée substrat / KY-018 | `GPIO41` / `GPIO42` |
| DHT11 | `GPIO14` |
| gate pompe | `GPIO21` |
| gate lumière / PWM | `GPIO47`, canal LEDC 7 |

La carte SD reste désactivée. La pompe et la lumière doivent être raccordées par leurs étages MOSFET et pull-down respectifs ; aucun actionneur n'est alimenté directement par un GPIO.

---

## Configuration PlatformIO

Trois environnements utilisent le même code source :

| Profil | Télémétrie | Statut | JPEG | Usage |
|---|---:|---:|---:|---|
| `esp32-s3-cam` | 60 s | 10 s | 24 h | fonctionnement normal |
| `esp32-s3-cam-verify` | 5 s | 10 s | 30 s | vérification M0 et endurance |
| `esp32-s3-cam-usb-bench` | série USB seulement | 1 s | capture locale, sans upload | premier diagnostic, aucun réseau ni commande d’actionnement |

### Premier diagnostic sur USB

Le profil `esp32-s3-cam-usb-bench` réutilise l’initialisation de la caméra et des
sorties. Il ne démarre ni Wi-Fi ni MQTT et ne reçoit aucune commande. Il compile
avec l’exemple public, sans exiger ni lire `secrets.h`. La console utilise l’USB
CDC natif ; garder la carte seule sur USB, actionneurs déconnectés.

```bash
make install
make test
make firmware-build-usb-bench
```

Une ligne JSON par seconde rapporte le profil, l’uptime, la raison du reset, les
tailles Flash/PSRAM, l’initialisation caméra, la taille d’un JPEG avec marqueurs
valides et la lecture LOW des broches pompe/lumière. Les capteurs externes ne sont
pas qualifiés par ce profil. Les lectures GPIO ne remplacent pas une mesure
électrique et un JPEG encadré par ses marqueurs ne prouve pas la qualité de l’image.

Avant un flash, préserver le firmware présent, identifier la cible et réénumérer
son port. Au besoin, maintenir BOOT, appuyer puis relâcher RESET et relâcher BOOT.
Le port peut changer après cette manipulation. Depuis la racine :

```bash
# remplacer le port par celui de la cible effectivement identifiée
PLATFORMIO_CORE_DIR="$PWD/.platformio" .venv/bin/platformio run \
  --project-dir backend/esp/firmware -e esp32-s3-cam-usb-bench \
  --target upload --upload-port /dev/cu.usbmodem11401
```

Après ce premier flash, le reset automatique a laissé la carte en mode
`DOWNLOAD(USB/UART0)`. Un appui sur **RESET seul**, sans BOOT, a lancé le firmware.
La console peut se déconnecter pendant cette réénumération : la rouvrir ensuite.
Le 28:11, 23 trames sur 22 s passent le contrôle conservé dans
`data/reports/usb-bench-20261128-check.py`, avec le rapport JSON adjacent.

```bash
# écoute seule ; remplacer le port après réénumération
PLATFORMIO_CORE_DIR="$PWD/.platformio" .venv/bin/platformio device monitor \
  --project-dir backend/esp/firmware -e esp32-s3-cam-usb-bench \
  --port /dev/cu.usbmodem11401 --baud 115200 --dtr 0 --rts 0
```

L’utilisation de ce profil ne corrige pas le risque temporel du firmware réseau
et n’autorise aucun essai actif de pompe.

### Profils réseau

Le profil de vérification ajoute uniquement `PLANTAI_M0_VERIFY`. Les autres constantes de sécurité restent identiques :

| Paramètre | Valeur |
|---|---:|
| impulsion pompe minimale | 100 ms |
| impulsion pompe maximale | 3 000 ms |
| reconnexion MQTT | 5 s |
| bail maximal d'une lumière active | 5 min |
| watchdog de tâche | 30 s |
| buffer MQTT | 1 024 octets |

Dépendances embarquées : ArduinoJson 7, PubSubClient 2.8 et Adafruit DHT. L'acquisition analogique utilise l'ADC interne, sans bibliothèque tierce. La plateforme Espressif32 est figée en `6.12.0` pour conserver un build reproductible.

### Secrets locaux

`firmware/include/secrets.h` définit :

```cpp
constexpr char WIFI_SSID[] = "...";
constexpr char WIFI_PASSWORD[] = "...";
constexpr char MQTT_HOST[] = "192.168.x.x";
constexpr unsigned int MQTT_PORT = 1883;
constexpr char API_BASE_URL[] = "http://192.168.x.x:8000";
```

Le fichier est exclu de Git. `MQTT_HOST` et `API_BASE_URL` doivent désigner l'adresse LAN du Mac mini ; `127.0.0.1` désignerait l'ESP32 lui-même et ne fonctionnerait pas.

---

## Séquence de boot

Le firmware initialise les composants dans cet ordre :

1. configure `GPIO21` et `GPIO47` comme sorties et les force immédiatement à `LOW` ;
2. démarre le port série à 115 200 bauds ;
3. initialise et arme le watchdog de 30 s ;
4. configure l'ADC interne en 12 bits, atténuation 11 dB, et laisse `GPIO41`/`GPIO42` en `INPUT` ;
5. démarre le DHT11 ;
6. initialise la caméra en JPEG VGA, XCLK 20 MHz, qualité 12 ;
7. attache le PWM lumière et réapplique l'état sûr ;
8. tente la connexion Wi-Fi pendant au plus 20 s ;
9. configure l'horloge UTC par NTP avec `pool.ntp.org` et `time.nist.gov` ;
10. configure MQTT, s'abonne aux commandes et entre dans la boucle principale.

Avec la PSRAM détectée, la caméra utilise deux framebuffers en PSRAM et conserve le frame le plus récent. Sans PSRAM, elle retombe sur un framebuffer en RAM interne ; le résumé série signale néanmoins `PSRAM=failed`, ce qui doit faire échouer la mise en service de cette N16R8.

Le firmware ne publie aucune télémétrie, aucun statut et aucun résultat tant que l'heure système n'est pas crédible. Le seuil actuel correspond à un epoch supérieur à `1 700 000 000`.

### Boucle principale

Chaque itération :

1. nourrit le watchdog ;
2. traite le trafic MQTT ;
3. termine une éventuelle impulsion pompe arrivée à échéance ;
4. applique l'état sûr si Wi-Fi/MQTT est perdu ou si le bail lumière expire ;
5. tente les reconnexions sans boucle MQTT bloquante ;
6. publie télémétrie, statut et JPEG lorsque leur cadence est échue ;
7. attend 10 ms.

La pompe n'utilise pas `delay(duration_ms)` : l'arrêt est piloté par `millis()` dans la boucle. MQTT et le watchdog continuent donc à être servis pendant l'impulsion.

---

## Acquisition et qualité des données

### Capteurs

- le DHT11 fournit `temperature_c` et `humidity_pct` ; une lecture `NaN` devient `null` ;
- l'ADC interne fournit trois valeurs brutes sur `0–4095`, moyennées sur 8 conversions ;
- le réservoir est lu directement sur `GPIO2` ; le substrat et le KY-018 sont lus successivement sur `GPIO1` ;
- aucune conversion humidité du sol, niveau d'eau, lux ou PPFD n'est faite en M0.

### Multiplexage du nœud partagé

Le substrat et le KY-018 partagent `GPIO1`. `readGatedSensor()` alimente un seul des deux à la fois : la broche de gating passe en `OUTPUT HIGH`, le firmware attend 5 ms, moyenne 8 conversions, puis remet la broche en `INPUT`. Les deux broches sont en `INPUT` au repos, ce qui garantit qu'aucune des deux sources n'est active pendant la mesure de l'autre.

Trois limites en découlent, détaillées dans [`SCHEME.md`](../../lab/docs/SCHEME.md#acquisition-analogique-sans-ads1115) :

- résolution 12 bits et bruit supérieurs à ceux d'un ADS1115 ;
- pleine échelle réelle d'environ 3,1 V : une sortie proche du rail sature avant `4095` ;
- le capteur inactif charge le nœud partagé par la branche basse de son diviseur. Cette charge est fixe, donc absorbée par la calibration M1, mais les valeurs brutes ne correspondent pas à un diviseur théorique.

La calibration `raw → grandeur physique` appartient à M1. La conversion `volume_ml → duration_ms` appartient également au backend M1 ; le firmware ne reçoit qu'une durée déjà bornée.

### Enveloppe commune

Tous les messages produits par l'ESP32 portent :

```json
{
  "schema_version": "1.0",
  "device_id": "plantai-esp32-01",
  "timestamp": "2026-09-03T10:00:00Z"
}
```

### Environnement

Topic : `plantai/telemetry/environment`

```json
{
  "schema_version": "1.0",
  "device_id": "plantai-esp32-01",
  "timestamp": "2026-09-03T10:00:00Z",
  "temperature_c": 22.4,
  "humidity_pct": 61.2,
  "light_raw": 1775,
  "quality": "ok"
}
```

`quality` vaut `ok` si le DHT11 répond et si l'ADC est configuré, sinon `degraded`. Les valeurs indisponibles sont publiées à `null`.

### Substrat et réservoir

Topic : `plantai/telemetry/substrate`

```json
{
  "schema_version": "1.0",
  "device_id": "plantai-esp32-01",
  "timestamp": "2026-09-03T10:00:00Z",
  "substrate_moisture_raw": 2150,
  "reservoir_level_raw": 2650,
  "quality": "ok"
}
```

Si l'ADC n'est pas configuré, les deux valeurs deviennent `null` et `quality` vaut `invalid`.

> [!warning] Portée réduite de `sensors_ready`
> L'ADS1115 acquittait ou non son adresse I²C, ce qui prouvait sa présence physique. L'ADC interne renvoie toujours une conversion, y compris sur une entrée flottante. `sensors_ready` atteste désormais **uniquement** que l'ADC est configuré, jamais qu'un capteur est raccordé. Un capteur débranché produit une valeur plausible : seule la vérification de l'étape 4 de [`SCHEME.md`](../../lab/docs/SCHEME.md) le détecte.

### Statut

Topic : `plantai/device/status`

```json
{
  "schema_version": "1.0",
  "device_id": "plantai-esp32-01",
  "timestamp": "2026-09-03T10:00:00Z",
  "uptime_s": 120,
  "wifi_rssi_dbm": -48,
  "mqtt_connected": true,
  "camera_ready": true,
  "sensors_ready": true,
  "watchdog_enabled": true,
  "reset_reason_code": 1,
  "pump_enabled": false,
  "light_intensity_pct": 0
}
```

`reset_reason_code` est la valeur d'`esp_reset_reason()` pour le boot courant. Le vérificateur détecte un reset pendant une campagne en recherchant une régression de `uptime_s`.

---

## Capture et upload JPEG

Le firmware capture directement un framebuffer JPEG et envoie son contenu brut :

```http
POST /api/v1/images HTTP/1.1
Content-Type: image/jpeg
X-Device-ID: plantai-esp32-01
X-Timestamp: 2026-09-03T10:00:00Z
X-Schema-Version: 1.0

<octets JPEG>
```

Le backend :

- limite le body à 8 MiB par défaut ;
- exige `image/jpeg` et les marqueurs JPEG `FFD8 … FFD9` ;
- valide l'identifiant et l'horodatage ;
- écrit d'abord un fichier `.part`, puis effectue un renommage atomique ;
- indexe le chemin et les métadonnées dans SQLite ;
- retourne HTTP `201` lorsque l'image est durablement stockée.

Le firmware journalise le code HTTP sous la forme `JPEG upload HTTP 201`. Un code négatif indique généralement un défaut réseau ; `404` indique une URL incorrecte et `422` un contrat invalide.

---

## Commandes MQTT

Le firmware écoute deux topics. Les commandes sont JSON, non retenues, ciblées par `device_id` et limitées dans le temps.

### Enveloppe requise

| Champ | Règle |
|---|---|
| `schema_version` | exactement `1.0` |
| `device_id` | exactement `plantai-esp32-01` pour ce firmware |
| `timestamp` | UTC ISO-8601 avec suffixe `Z` |
| `expires_at` | UTC ISO-8601, strictement postérieur à `timestamp` et au temps courant |
| `action_id` | chaîne non vide utilisée pour corréler le résultat |

Les secondes fractionnaires sont acceptées. Les offsets autres que `Z` sont refusés côté firmware afin de garder le parseur embarqué simple.

### Irrigation

Topic : `plantai/action/irrigation/set`

```json
{
  "schema_version": "1.0",
  "device_id": "plantai-esp32-01",
  "timestamp": "2026-09-03T10:00:00Z",
  "expires_at": "2026-09-03T10:00:20Z",
  "action_id": "pump-001",
  "duration_ms": 500
}
```

Le firmware accepte uniquement `100 ≤ duration_ms ≤ 3000` et une seule impulsion à la fois. Après validation :

1. il mémorise `action_id`, l'instant de départ et l'instant d'arrêt ;
2. il passe `GPIO21` à `HIGH` ;
3. il publie immédiatement un statut avec `pump_enabled: true` ;
4. la boucle principale repasse `GPIO21` à `LOW` à l'échéance ;
5. il publie le nouveau statut puis la durée réellement observée.

### Lumière

Topic : `plantai/action/light/set`

```json
{
  "schema_version": "1.0",
  "device_id": "plantai-esp32-01",
  "timestamp": "2026-09-03T10:00:00Z",
  "expires_at": "2026-09-03T10:00:20Z",
  "action_id": "light-001",
  "enabled": true,
  "intensity_pct": 20
}
```

`intensity_pct` doit appartenir à `[0, 100]`. `enabled: false` exige une intensité nulle. La valeur est convertie linéairement vers un duty cycle 8 bits sur `GPIO47`. Toute intensité non nulle expire localement après cinq minutes sans nouvelle commande valide.

### Résultat d'action

Topic : `plantai/action/result`

```json
{
  "schema_version": "1.0",
  "device_id": "plantai-esp32-01",
  "timestamp": "2026-09-03T10:00:00Z",
  "action_id": "pump-001",
  "action_type": "irrigation",
  "status": "executed",
  "actual_duration_ms": 501,
  "requested": {
    "schema_version": "1.0",
    "device_id": "plantai-esp32-01",
    "timestamp": "2026-09-03T10:00:00Z",
    "expires_at": "2026-09-03T10:00:20Z",
    "action_id": "pump-001",
    "duration_ms": 500
  },
  "message": "pump pulse completed"
}
```

`status` vaut `executed` ou `rejected`. Pour la lumière, `actual_duration_ms` vaut `null`. Dans le firmware, `requested` recopie la commande reçue afin de relier intention, exécution et résultat ; le simulateur conserve seulement les paramètres propres à l'action. Les deux formes respectent le contrat M0, où `requested` est un objet JSON libre.

> Un résultat `executed` prouve que le firmware a piloté sa sortie et publié un accusé. Il ne prouve ni un débit d'eau, ni une intensité lumineuse physique : ces deux effets doivent être observés et calibrés séparément.

---

## État sûr et refus

| Situation | Réponse locale |
|---|---|
| boot ou reset | `GPIO21` et `GPIO47` forcés à `LOW` avant toute opération bloquante |
| watchdog | reset de la carte ; les pull-down externes maintiennent les MOSFET à OFF pendant le redémarrage |
| Wi-Fi ou MQTT perdu | pompe et lumière immédiatement forcées à OFF |
| lumière sans nouvelle commande valide | OFF au bout de 5 min maximum |
| JSON illisible | toutes les sorties forcées à OFF |
| commande adressée à la carte mais invalide ou expirée | sorties OFF et résultat `rejected` si `action_id` est récupérable |
| commande destinée à un autre `device_id` | ignorée sans modifier les sorties locales |
| seconde commande pompe pendant une impulsion | pompe forcée à OFF et nouvelle commande rejetée |
| durée pompe hors limites | sorties OFF et commande rejetée |

La sécurité logicielle complète la sécurité électrique ; elle ne remplace pas les résistances gate-source, la diode de roue libre, le fusible ni l'interlock de niveau décrits dans la documentation hardware.

Si FastAPI tombe mais que MQTT reste connecté, une impulsion pompe se termine à son échéance et une lumière active expire au terme de son bail. Si le broker tombe, les deux sorties sont coupées immédiatement.

---

## Bridge MQTT du backend

`mqtt/client.py` utilise Paho MQTT avec `CallbackAPIVersion.VERSION2`.

Au démarrage du lifespan FastAPI :

1. SQLite est initialisé ;
2. le client lance une connexion MQTT asynchrone ;
3. après connexion, il s'abonne aux quatre topics ESP32 avec QoS demandé 1 ;
4. chaque payload traverse son modèle Pydantic strict ;
5. le service de télémétrie normalise et persiste le message ;
6. un payload invalide est refusé et enregistré dans `events`.

| Topic ingéré | Modèle | Destination |
|---|---|---|
| `plantai/telemetry/environment` | `EnvironmentTelemetry` | trois lignes `sensor_readings` |
| `plantai/telemetry/substrate` | `SubstrateTelemetry` | deux lignes `sensor_readings` |
| `plantai/device/status` | `DeviceStatus` | `device_statuses` |
| `plantai/action/result` | `ActionResult` | `action_results` |

Les modèles interdisent les champs inconnus, imposent les timestamps timezone-aware et bornent notamment température, humidité, ADC (`0–4095`), RSSI, durée pompe et intensité lumineuse. Les valeurs atmosphériques physiques sont stockées comme valeurs calibrées ; les trois capteurs analogiques M0 restent en valeurs brutes.

PubSubClient publie les messages ESP32 en QoS 0. Les commandes envoyées par le vérificateur utilisent QoS 1 et ne sont jamais retained. Le broker M0 autorise les connexions anonymes uniquement sur le réseau local de confiance.

Le bridge utilise les variables du backend suivantes :

| Variable | Défaut | Rôle |
|---|---|---|
| `PLANTAI_MQTT_HOST` | `127.0.0.1` | adresse du broker vue depuis FastAPI |
| `PLANTAI_MQTT_PORT` | `1883` | port MQTT |
| `PLANTAI_MQTT_CLIENT_ID` | `plantai-backend` | identité Paho |
| `PLANTAI_MQTT_ENABLED` | `true` | désactivation explicite pour les tests API isolés |

L'état de la connexion remonte dans `GET /api/v1/health`. Les données ingérées sont consultables avec `GET /api/v1/telemetry/latest`, les résultats avec `GET /api/v1/actions/{action_id}` et les métadonnées d'image avec `GET /api/v1/images/latest`.

---

## Simulation et vérification

### Simulateur

`scripts/simulate_esp32.py` utilise les mêmes modèles et topics que le matériel. Il :

- publie des valeurs plausibles marquées `quality: ok` ;
- publie un statut avec caméra, capteurs et watchdog actifs ;
- envoie un JPEG blanc valide de 1×1 pixel par HTTP ;
- valide et exécute les commandes pompe/lumière ;
- publie les résultats d'action ;
- remet ses sorties simulées à OFF à l'arrêt ou sur commande invalide.

### Vérificateur

`scripts/verify_m0.py` vérifie :

- santé FastAPI/SQLite et connexion MQTT ;
- réception de télémétries complètes, plausibles et `quality: ok` ;
- statut caméra, ADC, watchdog et MQTT sain ;
- présence d'un JPEG récent pour le bon device ;
- observation initiale des deux sorties à OFF ;
- accusés pompe et lumière lorsque l'actionnement est autorisé ;
- absence de régression d'uptime ;
- pour le gate hardware final : 20 impulsions acquittées, 20 JPEG distincts, une heure suffisamment couverte par les statuts et confirmations physiques explicites.

Chaque run écrit `data/reports/m0-<niveau>-<timestamp>.json`. Quatre niveaux séparent clairement la portée des preuves :

| Niveau | Ce qu'un succès signifie |
|---|---|
| `simulated_protocol` | les contrats et le flux logiciel complet fonctionnent |
| `hardware_read_only` | la carte réelle publie télémétries, statut et JPEG, avec les sorties observées OFF ; aucune commande n'est envoyée |
| `hardware_smoke` | la carte réelle acquitte une impulsion pompe et le cycle logique lumière ON/OFF ; l'observation physique reste à confirmer par l'opérateur |
| `hardware_protocol` | les contrats proviennent de la carte réelle et tous les gates hardware demandés sont satisfaits |

`hardware_read_only` refuse `--allow-actuation`. Le mode `hardware_protocol` reste en échec sans les confirmations `--confirm-safe-boot`, `--confirm-pump-flow` et `--confirm-light-output`. Ces options sont des attestations opérateur ; le script ne mesure pas lui-même le débit, la tension ou la lumière.

---

## Commandes opérationnelles

Depuis la racine du dépôt :

```bash
# installation et vérifications sans carte
make install
make test
make firmware-build

# broker et backend, dans deux terminaux
make broker-up
make api

# carte réelle
make firmware-ports
make firmware-upload-verify
make firmware-monitor
```

Simulation, dans un troisième puis un quatrième terminal :

```bash
make simulator
make verify-sim
```

Le runbook recommandé prépare les services, exécute le bon niveau de vérification et conserve le rapport :

```bash
lab/scripts/mount_check.sh --mode read-only
```

Impulsion unique, uniquement après contrôle électrique et préparation hydraulique :

```bash
lab/scripts/mount_check.sh --mode smoke --without-light
```

Gate final :

```bash
lab/scripts/mount_check.sh --mode endurance \
  --confirm-safe-boot \
  --confirm-pump-flow \
  --confirm-light-output
```

Le test final suppose une boucle hydraulique capable d'absorber les 20 impulsions et une source lumineuse raccordée. Sans lumière, rester sur `smoke --without-light` : le résultat est explicitement partiel et M0 reste ouvert.

Arrêt du broker :

```bash
make broker-stop
```

---

## Diagnostic série

Le boot nominal affiche :

```text
Wi-Fi connected: 192.168.x.x
MQTT connected
boot: camera=ok, ADC=ok, PSRAM=ok, reset_reason=1
JPEG upload HTTP 201
```

| Message | Vérification |
|---|---|
| `Wi-Fi initial connection failed` | SSID, mot de passe, réseau 2,4 GHz et portée |
| `MQTT connection failed, state=...` | IP du Mac mini, port 1883, broker et firewall local |
| `camera=failed` | nappe, sens du connecteur, alimentation et pinout |
| valeurs analogiques figées ou identiques | `VCC` du substrat/KY-018 câblé sur `3V3` au lieu de `GPIO41`/`GPIO42` |
| `PSRAM=failed` | profil N16R8, configuration `qio_opi` et carte réellement utilisée |
| `JPEG upload HTTP` différent de `201` | URL API, accessibilité du port 8000 et headers |

Après correction, redémarrer la carte et conserver le rapport JSON ainsi que le log série de la campagne d'endurance.

---

## Limites M0

- les capteurs résistifs, le DHT11 et le KY-018 sont des composants de prototype ;
- les mesures ADC ne sont pas calibrées ;
- `duration_ms` n'est pas encore converti en volume d'eau ;
- le JPEG n'est pas encore analysé par le pipeline de vision ;
- MQTT n'utilise ni authentification ni TLS ;
- l'identifiant `plantai-esp32-01` est compilé dans le firmware ;
- aucune mise à jour OTA n'est fournie ;
- l'accusé GPIO ne remplace jamais une observation physique ;
- M0 ne peut pas être fermé sans source lumineuse réelle.

Ces limites sont acceptées pour le commissionnement M0. Leur résolution appartient aux jalons M1 à M5 définis dans la roadmap.
