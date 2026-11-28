# PlantAI — Schéma et procédure de montage ESP32

> Source : pré-version PlantAI du **05:09**, récupérée le **23:11 (2026)**. Montage hérité non requalifié ; confirmer les références et les mesures physiques avec l’humain. Avant actionnement, traiter les limites firmware de [RECUPERATION](RECUPERATION.md).  
> Cible : **GOOUUU ESP32-S3-CAM N16R8**, carte SD inutilisée.  
> Références canoniques : [hardware](HARDWARE.md) et [firmware ESP32](../../backend/esp/README.md).

Ce document décrit le montage M0 actuellement retenu. Le montage initial fonctionne **sans source lumineuse pilotée**. L'extension lumière est présentée séparément et ne doit être réalisée qu'avec une source horticole 24 V constant-voltage explicitement compatible avec une commutation côté masse.

Les trois capteurs analogiques sont lus par l'**ADC interne de l'ESP32-S3**, sans ADS1115. Ce choix, ses limites et sa trajectoire de sortie sont détaillés en [Acquisition analogique sans ADS1115](#acquisition-analogique-sans-ads1115).

---

## Règles de sécurité

- Travailler **hors tension** pour chaque ajout ou modification de fil.
- Garder l'ESP32, le MOSFET et les raccords **au-dessus du réservoir**, dans une zone sèche.
- Alimenter l'ESP32 par USB-C et la pompe par une alimentation **5 V séparée, régulée et protégée par fusible**.
- Relier les masses `GND` de l'ESP32 et de l'alimentation pompe ; **ne pas relier leurs rails positifs**.
- Ne jamais alimenter la pompe depuis un GPIO, le `3V3` ou le `5V` de l'ESP32.
- Alimenter les capteurs analogiques en **3,3 V**. Vérifier au multimètre que leurs sorties restent dans `0–3,3 V` avant de les connecter.
- Le schéma MOSFET ci-dessous décrit un composant N-channel discret. **Vérifier le datasheet et les labels réels** : l'ordre `G/D/S` varie selon le boîtier et les modules.
- Ne mettre aucun secteur 230 V sur breadboard. La future alimentation 24 V doit être un bloc certifié et fermé.

Le firmware considère `GPIO21` et `GPIO47` **actifs à l'état HIGH**. Un module MOSFET actif à l'état LOW n'est pas compatible sans adaptation du firmware.

---

## Matériel nécessaire

### Montage initial

La colonne **Statut** reflète l'inventaire relevé le 05:09.

| Qté | Élément | Exigence | Statut |
|---:|---|---|---|
| 1 | GOOUUU ESP32-S3-CAM N16R8 + OV2640 | contrôleur unique | disponible |
| 1 | DHT11/KY-015 | module à broches repérées `S`, `+`, `-` | disponible |
| 1 | module hygrométrie résistif FC-28/YL-69 | utiliser `AO`, laisser `DO` libre | disponible |
| 1 | capteur de niveau d'eau à pistes parallèles | 3 broches, sortie analogique `S` | disponible |
| 1 | KY-018 | mesure clair/sombre sur sortie `S` | disponible |
| 1 | pompe immergée 3–5 V | alimentation séparée | disponible |
| 2 | résistances 100 Ω ou 220 Ω | série gate pompe ; la seconde sert à l'étage lumière | disponible |
| 1 | résistance 10 kΩ | pull-down gate-GND | disponible |
| 1 | condensateur 100 nF céramique | découplage haute fréquence près de la pompe | disponible |
| 3 | condensateurs 100 µF électrolytiques | **en parallèle**, remplacent le 470 µF unique | disponible |
| 1 | diode 1N4007 | roue libre, au plus près de la pompe | disponible, voir réserve ci-dessous |
| 1 | **MOSFET N logic-level** | conduction garantie avec une gate à 2,5–3,3 V, courant ≥ 1 A | **à acheter** |
| 1 | **fusible DC 0,5–1 A + porte-fusible inline** | sur le départ pompe | **à acheter** |
| 1 | **alimentation 5 V ≥ 1 A** | pompe uniquement, régulée | **à acheter** |
| 1 | flotteur NC | coupure matérielle de niveau bas | optionnel, recommandé |
| — | borniers, fils et boîtier | raccords détrompés, aucune Dupont libre près de l'eau | à compléter |

> [!warning] Réserves sur les substitutions
> **1N4007 au lieu de 1N5819** : diode de redressement standard, pas une Schottky. `Vf` plus élevée (~0,7 V contre ~0,3 V) et recouvrement plus lent. Acceptable pour une commande pompe en tout-ou-rien, telle qu'implémentée sur `GPIO21`. À remplacer par une Schottky si la pompe passe un jour en PWM.
>
> **3 × 100 µF au lieu de 470 µF** : capacité totale 300 µF, suffisante pour lisser le démarrage d'une pompe annoncée à 100–200 mA. Respecter la polarité de **chaque** condensateur.

> [!danger] Achats bloquants
> Le MOSFET, le fusible et l'alimentation 5 V dédiée sont **indispensables**. Le montage pompe ne doit pas être câblé tant que les trois ne sont pas disponibles : sans MOSFET il n'existe aucun étage de commutation, et le doc interdit d'alimenter la pompe depuis l'ESP32.
>
> Attention aux modules MOSFET « tout faits » à base d'IRF520 : la plupart ne sont **pas** logic-level et ne saturent pas à 3,3 V. Vérifier `Vgs(th)` au datasheet. `AO3400A`, `IRLZ44N` et `IRLB8721` conviennent.

### Extension lumière

| Qté | Élément | Exigence |
|---:|---|---|
| 1 | barre/panneau horticole 24 V | constant-voltage, deux fils, low-side switching autorisé |
| 1 | alimentation 24 V | bloc fermé certifié, puissance ≥ 125 % de la puissance LED |
| 1 | MOSFET N logic-level | gate 3,3 V, `VDS` ≥ 40 V, courant ≥ 2× le courant LED |
| 1 + 1 | résistances | 100–220 Ω série gate ; 10 kΩ gate-source |
| 1 | fusible DC | calibré après mesure du courant de la lampe |

---

## Acquisition analogique sans ADS1115

### Contrainte de broches

L'ESP32-S3 expose deux blocs ADC, mais un seul est utilisable ici :

- **ADC1** = `GPIO1–10`, dont `GPIO4–13` sont occupés par la caméra et `GPIO3` est une broche de strapping. Il ne reste que **`GPIO1` et `GPIO2`**.
- **ADC2** = `GPIO11–20`, partagé avec le radio Wi-Fi. Les conversions deviennent instables dès que le Wi-Fi émet, et les broches restantes sont déjà prises par la caméra et l'USB. **Inutilisable.**

Il y a donc **deux entrées analogiques pour trois capteurs**. Le troisième est obtenu par multiplexage, sans composant supplémentaire.

### Multiplexage par power-gating

Les trois capteurs sont de simples ponts diviseurs résistifs consommant quelques mA, très en deçà de ce qu'une sortie GPIO ESP32-S3 peut fournir. Leur alimentation est donc commutée directement par GPIO, ce qui évite un multiplexeur analogique externe.

| Capteur | Alimentation `VCC` | Sortie analogique |
|---|---|---|
| capteur de niveau d'eau | `3V3` permanent | `GPIO2` (ADC1_CH1), **dédié** |
| module sol FC-28 | `GPIO41`, HIGH = actif | `GPIO1` (ADC1_CH0), partagé |
| KY-018 | `GPIO42`, HIGH = actif | `GPIO1` (ADC1_CH0), partagé |

Le niveau d'eau garde une entrée dédiée : c'est la mesure de sécurité, elle doit rester lisible sans séquencement.

`GPIO41` et `GPIO42` sont libres parce qu'ils ne portent plus le bus I²C de l'ADS1115. Le firmware les laisse en `INPUT` au repos et n'en met **qu'un seul** à `OUTPUT HIGH` à la fois :

1. mettre l'autre broche de gating en `INPUT` — haute impédance, le capteur inactif n'est plus alimenté ;
2. mettre la broche du capteur voulu en `OUTPUT HIGH` ;
3. attendre le temps d'établissement (`ANALOG_SETTLE_MS`, 5 ms) ;
4. moyenner 8 conversions sur `GPIO1` ;
5. repasser la broche en `INPUT` avant de basculer sur l'autre capteur.

### Limites assumées

Trois écarts par rapport à l'ADS1115, à connaître avant d'interpréter les valeurs brutes :

- **Résolution et bruit.** L'ADC interne est en **12 bits (0–4095)** contre 16 bits pour l'ADS1115, et il est nettement plus bruité. Le firmware moyenne 8 conversions par lecture pour compenser partiellement.
- **Pleine échelle réelle.** L'atténuation 11 dB couvre environ **0–3,1 V**, pas 3,3 V. Une sortie de capteur proche du rail **sature avant `4095`**. À vérifier au multimètre dans les états extrêmes (sec/humide, sombre/éclairé) avant de conclure à une panne.
- **Charge parasite sur le nœud partagé.** Un module non alimenté ne disparaît pas électriquement : la branche basse de son diviseur reste raccordée à la masse et charge le capteur actif. Cette charge est **fixe et reproductible**, donc absorbée par la calibration `raw → grandeur physique` prévue en M1, mais les valeurs brutes ne sont pas comparables à un diviseur théorique.

Le firmware perd aussi le seul test de présence matérielle dont il disposait : l'ADS1115 répondait ou non à son adresse I²C, alors que l'ADC interne renvoie toujours une conversion. Le champ `sensors_ready` ne prouve donc plus qu'un capteur est physiquement raccordé — il atteste seulement que l'ADC est configuré.

### Sortie de secours

Le montage cible reste compatible avec la migration prévue dans [hardware](HARDWARE.md) : le SEN0193 capacitif remplace la sonde de sol, le VEML7700 I²C remplace le KY-018 et le SHT40 I²C remplace le DHT11. Il ne reste alors que **deux** capteurs analogiques — sol et niveau — qui tiennent directement sur `GPIO1` et `GPIO2` sans multiplexage. `GPIO41` et `GPIO42` sont alors libérés et redeviennent `SDA`/`SCL` pour le bus I²C. Aucun de ces achats n'est perdu.

---

## Affectation complète des connexions

Les noms de broches imprimés sur les modules font foi. Ne déduire ni leur position ni leur ordre depuis leur orientation sur les schémas.

| Depuis | Vers | Fonction |
|---|---|---|
| module sol `AO` | ESP32 `GPIO1` | humidité brute du substrat, nœud partagé |
| KY-018 `S` | ESP32 `GPIO1` | lumière ambiante brute, nœud partagé |
| capteur niveau `S` | ESP32 `GPIO2` | niveau brut du réservoir, entrée dédiée |
| module sol `VCC/+` | ESP32 `GPIO41` | alimentation commutée du capteur sol |
| KY-018 `+` | ESP32 `GPIO42` | alimentation commutée du KY-018 |
| capteur niveau `+` | ESP32 `3V3` | alimentation permanente |
| ESP32 `GND` | `GND/-` des trois modules analogiques | référence analogique |
| module sol `DO` | non connecté | sortie comparateur inutilisée |
| DHT11/KY-015 `S/DATA` | ESP32 `GPIO14` | température/humidité |
| DHT11/KY-015 `+` | ESP32 `3V3` | alimentation DHT11 |
| DHT11/KY-015 `-` | ESP32 `GND` | masse DHT11 |
| ESP32 `GPIO21` | résistance 100–220 Ω | commande pompe |
| résistance série, éventuellement via flotteur NC | gate MOSFET pompe | commande active HIGH |
| gate MOSFET pompe | résistance 10 kΩ puis `GND` | pompe OFF au boot |
| source MOSFET pompe | `GND` commun | retour de puissance |
| drain MOSFET pompe | pompe `-` | commutation côté masse |
| alimentation pompe `+5 V` via fusible | pompe `+` | puissance pompe |
| alimentation pompe `GND` | `GND` ESP32 | référence commune |
| 1N4007 cathode/bague | pompe `+` | écrêtage inductif |
| 1N4007 anode | pompe `-` / drain | écrêtage inductif |
| 3 × 100 µF et 100 nF | entre `+5 V` et `GND`, près de la pompe | filtrage ; respecter la polarité des électrolytiques |
| ESP32 `GPIO47` | non connecté actuellement | commande lumière future |

La caméra OV2640 utilise sa nappe et le connecteur de la carte. Elle occupe `GPIO4–13` et `GPIO15–18` ; **ne pas la recâbler broche par broche**.

---

## Schéma complet sans source lumineuse

```mermaid
flowchart LR
    USB["USB-C 5 V<br/>ESP32"] --> ESP["GOOUUU ESP32-S3-CAM<br/>N16R8 + OV2640"]

    ESP -- "3V3 / GND" --> WATER["Capteur niveau"]
    WATER -- "S vers GPIO2" --> ESP

    ESP -- "GPIO41 alimentation commutee" --> SOIL["Module sol resistif"]
    ESP -- "GPIO42 alimentation commutee" --> PHOTO["KY-018"]
    SOIL -- "AO" --> NODE["Noeud partage<br/>GPIO1 ADC1_CH0"]
    PHOTO -- "S" --> NODE
    NODE --> ESP

    ESP -- "3V3 / GND<br/>GPIO14 DATA" --> DHT["DHT11 / KY-015"]

    ESP -- "GPIO21" --> R1["100–220 ohms"]
    R1 --> FLOAT["Flotteur NC<br/>option recommande"]
    FLOAT --> GATE["Gate MOSFET N"]
    GATE --- R2["10 kohms vers GND"]
    MOS["MOSFET N<br/>Source vers GND"] --> GND["GND commun"]
    GATE --> MOS

    PSU5["Alimentation pompe<br/>5 V >= 1 A"] --> FUSE5["Fusible 0,5–1 A"]
    FUSE5 --> PUMP["Pompe +"]
    PUMP -- "Pompe -" --> MOS
    PSU5 -- "GND" --> GND
    ESP -- "GND" --> GND
    DIODE["1N4007<br/>K au + / A au -"] --- PUMP
    CAPS["3 x 100 uF + 100 nF<br/>sur rail 5 V"] --- PSU5

    ESP -. "GPIO47 laisse libre" .-> EMPTY["Aucune lampe"]
```

### Étage analogique détaillé

```text
3V3 ──────────────── (+) capteur niveau ── S ──────────── GPIO2  (dedie)

GPIO41 ── (+) module sol ────── AO ──┐
                                     ├────────────────── GPIO1  (partage)
GPIO42 ── (+) KY-018 ────────── S ───┘

GND ESP32 ── (-) des trois modules

Un seul de GPIO41 / GPIO42 est en OUTPUT HIGH a la fois ; l'autre reste en INPUT.
```

### Étage pompe détaillé

```text
+5 V pompe ── fusible ──┬──────────────────────── (+) pompe
                        │                              │
                        └──── cathode K ─|<|─ anode A ┘
                                      1N4007       (-) pompe
                                                       │
                                                     DRAIN
GPIO21 ── 100–220 Ω ── flotteur NC ── GATE          MOSFET N
                                          │          SOURCE
                                        10 kΩ           │
                                          │             │
GND ESP32 ────────────────────────────────┴─────────────┴── GND alim. 5 V

3 × 100 µF : (+) sur +5 V, (-) sur GND ; 100 nF en parallèle, près de la pompe.
```

Sans flotteur, relier directement la résistance série à la gate. La résistance de 10 kΩ doit rester physiquement au plus près de la gate.

---

## Schéma avec source lumineuse

Le montage précédent reste identique. Ajouter cet étage uniquement après validation de la pompe. Ce schéma est valable pour une **LED 24 V constant-voltage à deux fils** dont le fabricant autorise le low-side switching.

```mermaid
flowchart LR
    ESP["GOOUUU ESP32-S3-CAM"] -- "GPIO47 PWM" --> LR1["100–220 ohms"]
    LR1 --> LGATE["Gate MOSFET N lumière"]
    LGATE --- LR2["10 kohms vers GND"]

    PSU24["Bloc certifié 24 V DC"] --> LFUSE["Fusible DC"]
    LFUSE --> LED["LED horticole 24 V +"]
    LED -- "LED -" --> LDRAIN["Drain MOSFET"]
    LDRAIN --> LSOURCE["Source MOSFET"]
    LSOURCE --> COMMON["GND commun"]
    PSU24 -- "0 V" --> COMMON
    ESP -- "GND" --> COMMON
```

```text
+24 V ── fusible ── (+) LED horticole (-) ── DRAIN MOSFET N
                                                    SOURCE ── GND 24 V
GPIO47 ── 100–220 Ω ── GATE
                            └── 10 kΩ ── GND commun ESP32 / 24 V
```

Ne pas ajouter de diode de roue libre en parallèle d'une lampe comme pour le moteur. Si la source possède une entrée `DIM`, suivre exclusivement la documentation de son driver : ne jamais raccorder directement `GPIO47` à une entrée dont la tension admissible n'inclut pas 3,3 V.

---

## Broches réservées ou interdites

| Broches | Usage |
|---|---|
| `GPIO4–13`, `GPIO15–18` | caméra OV2640 |
| `GPIO35–37` | Flash/PSRAM octale |
| `GPIO38–40` | carte SD, réservée même si désactivée |
| `GPIO0`, `GPIO3`, `GPIO45`, `GPIO46` | strapping/boot |
| `GPIO19`, `GPIO20` | USB |
| `GPIO43`, `GPIO44` | UART/USB-série |
| `GPIO11–20` | ADC2, inutilisable car partagé avec le Wi-Fi |

Ne déplacer une connexion vers ces broches qu'après modification simultanée du firmware et nouvelle validation du boot, de la caméra et de la PSRAM.

---

## Branchement pas à pas

### 1. Préparer le montage hors tension

1. Débrancher USB-C, alimentation 5 V et éventuelle alimentation 24 V.
2. Fixer l'ESP32 et les modules sur un support sec, au-dessus du point le plus haut du réservoir.
3. Vérifier le sens de la nappe OV2640 d'après le connecteur de la carte, puis la verrouiller. Ne jamais manipuler la nappe sous tension.
4. Identifier les broches par leur **sérigraphie** et relever le pinout exact du MOSFET ou du module MOSFET.
5. Préparer un rail `GND` commun et un rail `3V3`. Garder les rails `+5 V pompe` et `+24 V lumière` physiquement séparés.

### 2. Câbler le capteur de niveau seul

Le capteur de niveau est le seul à entrée dédiée : il sert de contrôle de la chaîne ADC avant d'ajouter le multiplexage.

1. Relier `+` à `3V3` et `-` au `GND` ESP32.
2. **Sans connecter `S`**, mesurer la sortie au multimètre à sec puis sonde immergée jusqu'au repère de service.
3. Vérifier que la mesure reste entre **0 et 3,1 V** dans les deux états. Au-delà, la conversion saturera.
4. Couper l'alimentation, puis relier `S` à `GPIO2`.
5. Alimenter l'ESP32 seul. Le log série doit indiquer `ADC=ok` et la télémétrie `reservoir_level_raw` doit varier entre les deux états. Couper ensuite l'alimentation.

### 3. Ajouter les deux capteurs du nœud partagé

Pour chaque capteur : câbler son alimentation commutée, mesurer sa sortie, couper l'alimentation, puis seulement connecter sa sortie au nœud partagé.

1. **Sol** : `VCC → GPIO41`, `GND → GND`, `AO → GPIO1` ; laisser `DO` libre.
2. **KY-018** : `+ → GPIO42`, `- → GND`, `S → GPIO1`.
3. À chaque étape, vérifier que la sortie mesurée reste entre **0 et 3,1 V** dans les états sec/humide ou sombre/éclairé accessibles.
4. Ne jamais relier `VCC` de ces deux modules au rail `3V3` : leur alimentation **doit** passer par le GPIO de gating, sinon les deux diviseurs sont actifs simultanément sur `GPIO1` et les deux mesures sont fausses.
5. Ne jamais immerger la carte comparateur du capteur de sol, ses connecteurs ou l'électronique du capteur de niveau.

### 4. Vérifier le multiplexage

1. Alimenter l'ESP32 seul et observer la télémétrie.
2. Modifier **un seul** paramètre physique à la fois : masquer le KY-018 sans toucher au sol, puis humidifier la sonde sol sans toucher au KY-018.
3. `light_raw` et `substrate_moisture_raw` doivent bouger **indépendamment**. Si les deux varient ensemble, un `VCC` est câblé sur le rail `3V3` au lieu de son GPIO de gating.

### 5. Ajouter le DHT11

1. Couper l'alimentation.
2. Suivre les labels du module : `S/DATA → GPIO14`, `+ → 3V3`, `- → GND`.
3. Ne pas se fier à un ordre de broches trouvé sur une photo : les variantes KY-015 diffèrent.

### 6. Construire la commande MOSFET sans pompe

1. Relier `GPIO21` à une résistance de 100–220 Ω.
2. Relier l'autre côté de la résistance à la gate, ou au flotteur NC puis à la gate.
3. Relier une résistance de 10 kΩ entre la gate et le `GND`.
4. Relier la source du MOSFET au `GND` commun. Laisser le drain libre.
5. Hors tension, vérifier que la gate est reliée au `GND` par environ 10 kΩ et qu'aucun rail positif n'est en court-circuit avec la masse.

### 7. Ajouter l'alimentation et la pompe

1. Placer le fusible sur le fil `+5 V` de l'alimentation pompe.
2. Relier le `+` de la pompe à la sortie du fusible.
3. Relier le `-` de la pompe au drain du MOSFET.
4. Placer la 1N4007 aux bornes de la pompe : **bague/cathode côté `+`**, anode côté `-`/drain.
5. Placer les 3 × 100 µF et le 100 nF entre `+5 V` et `GND` près de la pompe ; respecter `+` et `-` de chaque électrolytique.
6. Relier le `GND` de l'alimentation 5 V au `GND` ESP32. Ne pas relier son `+5 V` à l'ESP32.
7. Fixer la pompe et le tube dans une boucle hydraulique fermée. La sortie doit revenir dans un récipient capable d'absorber toutes les impulsions du test.

### 8. Vérifier l'interlock de niveau bas

Si un flotteur NC est installé :

1. niveau suffisant → contact fermé, la gate peut recevoir la commande ;
2. niveau bas → contact ouvert, la résistance 10 kΩ impose la gate à `GND` ;
3. vérifier cette ouverture au multimètre avant d'autoriser la première impulsion.

### 9. Laisser ou ajouter la lumière

**Montage actuel sans lumière :** isoler `GPIO47` et ne rien y connecter. Le firmware peut tester logiquement la sortie, mais aucune émission lumineuse physique ne pourra être validée.

**Extension avec lumière :** reproduire l'étage MOSFET lumière du schéma, avec son propre fusible et son alimentation 24 V. Valider d'abord la lampe en ON/OFF ; n'utiliser le PWM qu'après confirmation de compatibilité par le fabricant.

### 10. Contrôle final avant alimentation

- aucune continuité directe entre `3V3` et `GND`, entre `+5 V` et `GND`, ou entre `+24 V` et `GND` ;
- continuité franche entre toutes les masses communes ;
- `VCC` du module sol et du KY-018 raccordés à `GPIO41`/`GPIO42`, **jamais** au rail `3V3` ;
- gate pompe ramenée au `GND` par 10 kΩ ;
- cathode/bague de la 1N4007 côté `+` pompe ;
- polarité de chaque 100 µF correcte ;
- pompe et réservoir sous l'électronique ;
- aucun conducteur nu ou raccord Dupont libre dans la zone humide ;
- `GPIO47` isolé si aucune lampe n'est installée.

### 11. Première mise sous tension

1. Laisser l'alimentation pompe coupée et alimenter l'ESP32 par USB-C.
2. Vérifier que la pompe reste OFF pendant le boot et un reset.
3. Contrôler le log série attendu :

```text
Wi-Fi connected: 192.168.x.x
MQTT connected
boot: camera=ok, ADC=ok, PSRAM=ok, reset_reason=...
JPEG upload HTTP 201
```

4. Couper l'ESP32, brancher l'alimentation 5 V pompe, puis réalimenter. La pompe doit encore rester OFF.
5. Exécuter d'abord le contrôle read-only, puis seulement le smoke test :

```bash
lab/scripts/mount_check.sh --mode read-only
lab/scripts/mount_check.sh --mode smoke --without-light
```

6. Une fois une source lumineuse installée et les constats physiques réalisés, exécuter le gate complet :

```bash
lab/scripts/mount_check.sh --mode endurance \
  --confirm-safe-boot \
  --confirm-pump-flow \
  --confirm-light-output
```

Le script écrit les preuves protocolaires dans `data/reports/`. Un succès `read-only` ne prouve aucun actionnement ; un succès `smoke --without-light` ne ferme pas le gate lumière ; seul le mode `endurance` avec les trois confirmations peut valider M0 en totalité.
