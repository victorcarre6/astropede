# PlantAI — Hardware

Inventaire et câblage de **la première culture autonome** d'*Arabidopsis thaliana* sur substrat. Les contrats fonctionnels restent dans [[PROJECT]] ; cette fiche est la source de vérité pour le choix de carte, la BOM électrique et l'intégration physique. La netlist et l'ordre de branchement exécutables sont dans [SCHEME.md](SCHEME.md).

> Source : pré-version PlantAI du **05:09**, récupérée le **23:11 (2026)**. Inventaire, caractéristiques et câblage hérités, à confirmer sur le matériel présent ; aucun nouvel achat ni montage n’est validé par cette reprise.

> [!tldr] Configuration retenue
> Utiliser **un seul GOOUUU ESP32-S3-CAM N16R8** pour la caméra, les capteurs, la pompe et, plus tard, l'éclairage. Commencer **sans source lumineuse pilotée** ; ajouter ensuite une source horticole basse tension. Cette allocation laisse l'autre ESP32-S3-CAM et l'ESP32-S3-N16R8 au second projet.

---

## Inventaire disponible

| Qté | Élément | État / usage retenu |
|---:|---|---|
| 1 | Mac mini + réseau local + Ollama | **Disponible** — backend, stockage, MQTT et IA locale |
| 1 | ESP32-S3-N16R8 | **Réservé à l'autre projet** |
| 2 | GOOUUU ESP32-S3-CAM N16R8 | **1 utilisé ici**, 1 réservé à l'autre projet |
| 1 | « Color Nano V4.0 » | **À identifier** — le produit du lien est un Arduino Nano/ATmega328P, pas un ESP32 |
| 1 | DHT11 / KY-015 | **Prototype seulement** — température et humidité de l'air |
| 1 | module résistif d'humidité du sol | **Prototype seulement** — sortie analogique `AO` |
| 1 | capteur résistif de niveau d'eau à trois broches | **Prototype seulement** — détection analogique du réservoir |
| 1 | KY-018 à photorésistance | **Test jour/nuit seulement** — pas une mesure de lumière horticole |
| 1 lot | pompes RUNCCI-YUN R270 + tube PVC | **Prototype** — pompes immergées 3–5 V, pas péristaltiques |
| plusieurs | résistances, petits modules et accessoires | À inventorier avant achat des composants génériques |

### Identification restante

La [référence fournie](https://draeger-it.blog/color-nano-v4-0-im-test-guenstiger-arduino-nano-mit-usb-c/) décrit un **ATmega328P avec convertisseur USB-série CH340**, sans Wi-Fi. Vérifier la sérigraphie du composant réellement possédé : s'il s'agit bien de cette carte, l'inventaire contient **trois ESP32 et un Arduino Nano**, pas quatre ESP32. Elle n'est pas retenue pour PlantAI.

---

## Contrôleur

### Carte retenue : GOOUUU ESP32-S3-CAM

Une seule carte suffit si la carte SD reste inutilisée :

- le module **N16R8** apporte la Flash et la PSRAM nécessaires à la caméra ;
- la caméra occupe `GPIO4–13` et `GPIO15–18` ;
- `GPIO1`, `GPIO2`, `GPIO14`, `GPIO21`, `GPIO41`, `GPIO42` et `GPIO47` suffisent en lisant les capteurs analogiques sur l'ADC interne ;
- la seconde caméra n'apporte aucune information utile à la V1, puisque la caméra racines est hors périmètre ;
- la panne de cette carte arrête tout le dispositif, ce qui est acceptable en V1 si les sorties retombent matériellement à **OFF**.

Le firmware utilise **Arduino-ESP32 via PlatformIO** avec le driver `esp32-camera`. Les profils réseau sont `esp32-s3-cam` aux cadences normales et `esp32-s3-cam-verify` avec télémétrie toutes les 5 s et JPEG toutes les 30 s. Le profil `esp32-s3-cam-usb-bench`, ajouté le 28:11, fournit le diagnostic série sur carte seule sans réseau ni commande d’actionnement ; voir la [procédure USB](../../backend/esp/README.md#premier-diagnostic-sur-usb). Les trois profils compilent. Un second ESP32 ne sera ajouté que si les tests caméra + pompe démontrent une instabilité mémoire, temporelle ou électrique. Les contrats firmware sont définis dans [[ARCHITECTURE]].

### GPIO retenus

| Fonction | Broche | Mode | Note |
|---|---:|---|---|
| niveau du réservoir | `GPIO2` | entrée ADC1_CH1 | entrée dédiée ; alimenté en 3,3 V permanent |
| sol + KY-018 | `GPIO1` | entrée ADC1_CH0 | nœud partagé, multiplexé par power-gating |
| alimentation commutée du module sol | `GPIO41` | sortie digitale | `HIGH` = capteur actif, `INPUT` = déconnecté |
| alimentation commutée du KY-018 | `GPIO42` | sortie digitale | idem ; un seul des deux actif à la fois |
| DHT11 actuel | `GPIO14` | entrée/sortie digitale | suivre les labels `S`, `+`, `-` du module |
| commande pompe | `GPIO21` | sortie digitale | gate MOSFET, **jamais la pompe directement** |
| commande lumière future | `GPIO47` | sortie/PWM | gate d'un second MOSFET ou entrée `DIM` documentée |

Le bus I²C futur (SHT40, VEML7700, SCD4x) récupérera `GPIO41`/`GPIO42` : ces capteurs remplacent le KY-018 et le DHT11, ce qui ramène le nombre d'entrées analogiques à deux et supprime le besoin de multiplexage. Le détail du compromis est dans [`SCHEME.md`](SCHEME.md#acquisition-analogique-sans-ads1115).

Broches volontairement laissées libres :

- `GPIO4–13`, `GPIO15–18` : caméra OV2640 ;
- `GPIO35–37` : Flash/PSRAM octale ;
- `GPIO38–40` : carte SD, même si elle est désactivée en V1 ;
- `GPIO0`, `GPIO3`, `GPIO45`, `GPIO46` : strapping/boot ;
- `GPIO19`, `GPIO20` : USB ; `GPIO43`, `GPIO44` : UART/USB-série.

Le [pinout documenté du GOOUUU ESP32-S3-CAM](https://github.com/profharris/GOOUUU_ESP32-S3-CAM) confirme les broches caméra et SD. `GPIO1` et `GPIO2` sont les **seules** entrées ADC1 restantes une fois la caméra câblée ; ADC2 (`GPIO11–20`) est inutilisable car partagé avec le Wi-Fi. Le troisième capteur analogique est obtenu en multiplexant `GPIO1` par power-gating, sans composant supplémentaire.

---

## BOM

### À ajouter maintenant — prototype sans lumière pilotée

| Qté | Élément | Exigence / exemple | Priorité |
|---:|---|---|---|
| 1 | module MOSFET ou MOSFET N discret | **logic-level garanti à 2,5–3,3 V**, courant ≥1 A ; `AO3400A` convient | indispensable, **non possédé** |
| 1 | alimentation régulée 5 V | ≥1 A dédiée à la pompe ; ne pas tirer la pompe depuis le GPIO ou le rail 3,3 V | indispensable, **non possédé** |
| 1 | fusible réarmable ou fusible DC + porte-fusible | 0,5–1 A sur le départ pompe | indispensable, **non possédé** |
| 1 | diode de roue libre | `1N4007` possédée ; Schottky `1N5819` préférable si la pompe passe en PWM | disponible |
| 1 | résistance gate série | 100–220 Ω | disponible |
| 1 | résistance gate pull-down | 10 kΩ entre gate et GND, pompe OFF au boot | disponible |
| 3 + 1 | condensateurs électrolytiques + 1 céramique | 3 × 100 µF en parallèle + 100 nF sur le 5 V, près de la pompe | disponible |
| 1 | flotteur de niveau **NF/NC** | interlock matériel : circuit ouvert lorsque le niveau devient trop bas | recommandé |
| 1 | bac de rétention | électronique hors du bac et plus haute que le réservoir | indispensable |
| 1 lot | borniers/connecteurs détrompés | aucune Dupont volante dans la zone humide | indispensable |
| 1 | balance à résolution 0,1 g | calibration gravimétrique de la pompe | indispensable |

La pompe possédée est une **pompe immergée brushless 3–5 V** annoncée autour de 100–200 mA et 100 L/h. Son débit réel à travers le tube et à la hauteur de montage doit être mesuré. Elle peut valider la boucle, mais une **pompe péristaltique 5–12 V** reste l'amélioration recommandée si la répétabilité en petits volumes ou l'anti-siphonnage sont insuffisants.

### À remplacer avant une culture autonome

| Élément actuel | Limite | Remplacement recommandé |
|---|---|---|
| sonde de sol résistive | corrosion, électrolyse et dérive | sonde capacitive 3,3 V (`DFRobot SEN0193` ou équivalent documenté) |
| capteur de niveau à pistes nues | corrosion et seuil dépendant de l'eau | flotteur magnétique NC ; le capteur actuel peut rester comme télémétrie secondaire |
| DHT11 | résolution et stabilité faibles | breakout **SHT40/SHT41 I²C 3,3 V** |
| KY-018 | valeur brute dépendante du montage et du spectre | **VEML7700 I²C** pour les dérives relatives |

Le SEN0193 documente une alimentation 3,3–5,5 V et une sortie analogique 1,2–2,5 V. Le SHT40 apporte une mesure calibrée typique à ±1,8 %RH et ±0,2 °C. Le VEML7700 produit des lux sur 16 bits ; les lux **ne remplacent pas** une mesure PPFD.

L'ADC interne de l'ESP32-S3 convertit sur **12 bits (0–4095)**, avec une pleine échelle réelle d'environ **3,1 V** sous atténuation 11 dB : une sortie proche du rail sature avant `4095`. Aucune entrée analogique ne doit dépasser **3,3 V**. Un breakout ADS1115 reste l'amélioration naturelle si la résolution ou le bruit deviennent limitants — il libérerait aussi le nœud partagé `GPIO1`.

### À différer

- **Capteur CO₂ SCD40/SCD41** : utile scientifiquement, mais non requis pour faire fonctionner et sécuriser l'irrigation.
- **Source lumineuse pilotée** : attendre que la chaîne capteurs → MQTT → pompe soit stable et calibrée.
- **Deuxième ESP32** : uniquement après mesure d'un conflit réel entre capture caméra et contrôle.

### À ajouter lors de la phase lumière

| Qté | Élément | Critère d'achat |
|---:|---|---|
| 1 | barre/panneau horticole **24 V constant-voltage, deux fils** | dimensions adaptées au châssis ; commutation basse tension autorisée par le fabricant |
| 1 | alimentation 24 V certifiée et fermée | puissance nominale ≥125 % de la puissance LED |
| 1 | MOSFET N ou module de puissance | gate spécifiée à 3,3 V, `VDS` ≥40 V, courant admissible ≥2× le courant LED |
| 1 + 1 | résistances | 100–220 Ω en série gate ; 10 kΩ gate-source |
| 1 | fusible DC + porte-fusible | calibré après mesure du courant réel |
| 1 | VEML7700 I²C | suivi relatif de l'éclairement au couvert |
| 1 | programmateur secteur certifié | solution initiale la plus simple avant le pilotage GPIO |

---

## Schéma sans source lumineuse — montage initial

```mermaid
flowchart LR
    USB["USB-C 5 V<br/>alimentation ESP32"] --> ESP["GOOUUU ESP32-S3-CAM<br/>caméra OV2640 active"]

    ESP -- "3V3 + GND" --> WATER["Niveau d'eau résistif<br/>+ / -"]
    WATER -- "S vers GPIO2 dédié" --> ESP

    ESP -- "GPIO41 alimentation commutée" --> SOIL["Humidité sol résistive"]
    ESP -- "GPIO42 alimentation commutée" --> PHOTO["KY-018"]
    SOIL -- "AO" --> NODE["Noeud partagé GPIO1<br/>ADC1_CH0"]
    PHOTO -- "S" --> NODE
    NODE --> ESP

    ESP -- "3V3 + GND" --> DHT["DHT11 / KY-015"]
    DHT -- "DATA vers GPIO14" --> ESP

    ESP -- "GPIO21 via 100 ohms" --> GATE["Gate MOSFET N"]
    GATE --- PULLDOWN["10 kohms vers GND"]
    PSU5["Alimentation pompe<br/>5 V >= 1 A"] --> PUMP["Pompe 3-5 V"]
    PUMP --> DRAIN["Drain MOSFET"]
    DRAIN --> SOURCE["Source MOSFET"]
    SOURCE --> COMMON["GND commun"]
    PSU5 --> COMMON
    ESP --> COMMON
    DIODE["1N4007 en antiparallèle<br/>cathode côté +5 V"] --- PUMP
```

> [!important] Portée de cette variante
> Sans source horticole, ce montage valide l'électronique, la télémétrie, l'irrigation et la caméra. Il **ne valide pas un cycle de culture reproductible** tant que la lumière ambiante n'est ni caractérisée ni contrôlée ; le gate [[MVP#M0 — Communication hardware|M0]] « commande LED stable » reste ouvert.

### Câblage exact de la pompe

```text
+5 V pompe ── fusible ──┬────────────── (+) pompe
                        │                   │
                        └───|<|─────────────┘
                         1N4007          (-) pompe
                      cathode au +5 V        │
                                           DRAIN
GPIO21 ── 100 Ω ───────────── GATE       MOSFET N
                              │            SOURCE
                            10 kΩ             │
                              │               │
GND ESP32 ────────────────────┴───────────────┴── GND alimentation pompe
```

> [!danger] Avant la mise sous tension
> Mesurer au multimètre que les sorties analogiques restent entre **0 et 3,1 V**, pleine échelle réelle de l'ADC interne. Le `VCC` du module sol et du KY-018 doit être raccordé à `GPIO41`/`GPIO42`, **jamais** au rail `3V3` : sans cela les deux diviseurs restent actifs en permanence sur `GPIO1` et les deux mesures sont fausses. Ne jamais alimenter la pompe depuis l'ESP32. Toutes les alimentations basse tension commandées doivent partager la masse ; leurs positifs restent séparés.

Le flotteur NC recommandé se place entre la résistance de 100 Ω et la gate : niveau correct = contact fermé ; niveau bas = gate ouverte puis ramenée à zéro par la résistance de 10 kΩ, donc pompe OFF même si le firmware reste bloqué à `HIGH`.

---

## Schéma avec source lumineuse — extension ultérieure

Le montage précédent reste inchangé. Ajouter une **barre/panneau horticole 24 V constant-voltage à deux fils**, explicitement compatible avec une commutation côté masse. Éviter au début les COB nus, les drivers secteur ouverts et les assemblages 48 V à courant constant.

```mermaid
flowchart LR
    ESP["GOOUUU ESP32-S3-CAM"]
    ESP -- "GPIO47 / PWM via 100 ohms" --> LGATE["Gate MOSFET N lumière"]
    LGATE --- LPULL["10 kohms vers GND"]

    PSU24["Bloc certifié 24 V DC<br/>puissance adaptée"] --> FUSE["Fusible DC"]
    FUSE --> LED["Barre horticole 24 V<br/>constant-voltage"]
    LED --> LDRAIN["Drain MOSFET"]
    LDRAIN --> LSOURCE["Source MOSFET"]
    LSOURCE --> COMMON["GND commun"]
    PSU24 --> COMMON
    ESP --> COMMON

    ESP -- "3V3 / SDA GPIO41 / SCL GPIO42 / GND" --> LUX["VEML7700<br/>au niveau de la rosette"]
```

Règles d'intégration :

- commencer par **ON/OFF** ; n'activer le PWM qu'après confirmation écrite du fabricant de la barre/du driver ;
- choisir la source par sa **PPFD mesurée au niveau de la rosette**, pas par ses watts marketing ;
- viser comme point de départ expérimental **100–150 µmol·m⁻²·s⁻¹**, avec photopériode versionnée dans `experiment.yaml` ;
- utiliser le VEML7700 pour détecter une dérive ou une extinction, jamais pour convertir arbitrairement les lux en PPFD ;
- emprunter/louer un quantum PAR meter pour la carte PPFD initiale ;
- conserver le driver et le 230 V dans un bloc fermé certifié, hors zone humide.

> [!tip] Variante la plus simple
> Pour démarrer la biologie sans développer la commande lumineuse, utiliser une lampe horticole certifiée avec son alimentation et un **programmateur secteur certifié**. Elle ne sera pas pilotée par l'ESP32, mais permet de régler mécaniquement hauteur, température et photopériode avant l'intégration du second MOSFET.

---

## Placement mécanique

| Élément | Placement |
|---|---|
| caméra | fixe, vue zénithale, distance et exposition constantes |
| DHT11/SHT40 | hauteur de rosette, ventilé, hors flux direct de la pompe et du rayonnement LED |
| sonde sol | profondeur et distance à l'arrivée d'eau fixes, pistes/électronique non enterrées au-delà du repère |
| VEML7700 | plan de la rosette, horizontal, sans ombre de la caméra |
| sortie d'eau | fixée, sans contact avec la plante, aucun chemin de siphonnage |
| réservoir/pompe | dans un bac de rétention, sous l'électronique |
| ESP32/MOSFET/borniers | boîtier ventilé, protégé des gouttes et de la condensation |

---

## Calibration et validation

### Ordre de mise en service

1. **ESP32 seul** — flash, Wi-Fi et capture JPEG pendant 1 h sans reset.
2. **Capteurs seuls** — plages ADC mesurées à sec/humide et valeurs DHT11 plausibles.
3. **MOSFET sans eau** — remplacer la pompe par une charge test ou lever la pompe hors du réservoir ; vérifier OFF au boot/reset.
4. **Pompe en boucle fermée hydraulique** — mesurer courant de démarrage, débit et absence de siphonnage.
5. **Dosage** — au moins 10 activations par durée candidate ; enregistrer masse moyenne et dispersion.
6. **Perte réseau/backend** — vérifier l'arrêt matériel de la pompe.
7. **Caméra + pompe** — capturer pendant une activation et vérifier l'absence de brownout/reset.
8. **Lumière, plus tard** — température stabilisée, extinction au boot, homogénéité et PPFD mesurées.

### Gates

- aucune tension GPIO hors de `0–3,3 V` ;
- pompe et lumière OFF pendant boot, reset, watchdog et perte de commande ;
- aucun reset ESP32 sur 20 cycles pompe + capture ;
- calibration `durée → mL` répétable dans la tolérance qui sera fixée avant M1 ;
- capteurs analogiques calibrés dans **le substrat et le réservoir réels** ;
- aucune jonction électrique exposée à l'eau.

---

## Références techniques

- [GOOUUU ESP32-S3-CAM — pinout caméra, SD et PSRAM](https://github.com/profharris/GOOUUU_ESP32-S3-CAM)
- [Espressif — datasheet ESP32-S3](https://documentation.espressif.com/esp32_s3_datasheet_en.pdf)
- [Texas Instruments — ADS1115, ADC I²C quatre canaux](https://www.ti.com/product/ADS1115)
- [AZDelivery — fiche technique DHT11/KY-015](https://m.media-amazon.com/images/I/81QdmdybVVL.pdf)
- [DFRobot — SEN0193 capacitive soil moisture sensor](https://www.dfrobot.com/product-1385.html)
- [Sensirion — SHT40](https://sensirion.com/products/catalog/SHT40)
- [Adafruit — VEML7700](https://learn.adafruit.com/adafruit-veml7700/overview)
- [Purdue — synthèse de protocoles de culture d'Arabidopsis](https://ag.purdue.edu/department/hla/plant_growth_facility/purdue-methods/protocol-summary-arabidopsis.html)

---

## Résumé machine-readable

```yaml
controllers:
  main_and_vision: goouuu_esp32_s3_cam_n16r8
  count: 1
  firmware_target: arduino_esp32_platformio
  host: mac_mini
pins:
  analog_adc: esp32s3_internal_adc1
  adc_resolution_bits: 12
  adc_full_scale_v: 3.1
  soil_adc_pin: gpio1
  ky018_adc_pin: gpio1
  reservoir_adc_pin: gpio2
  soil_power_gate: gpio41
  ky018_power_gate: gpio42
  dht11: gpio14
  pump: gpio21
  light: gpio47
available_sensors: [dht11, resistive_soil, resistive_water_level, ky018]
target_sensors: [sht40, capacitive_soil, nc_float_switch, veml7700, scd4x_later]
available_actuator: runcci_yun_r270_submersible_pump_3_5v
lighting:
  initial: none
  target: 24v_constant_voltage_horticultural_bar
  target_ppfd_umol_m2_s: [100, 150]
mandatory_calibrations: [soil_moisture, pump_volume, light_ppfd, camera_scale]
safe_state: {pump: off, light: off}
```
