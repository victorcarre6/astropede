# PlantAI

PlantAI est un démonstrateur local de culture autonome d'*Arabidopsis thaliana*. Les quatre documents canoniques sont [PROJECT](lab/docs/PROJECT.md), [HARDWARE](lab/docs/HARDWARE.md), [ARCHITECTURE](lab/docs/ARCHITECTURE.md) et [MVP](lab/docs/MVP.md). Le montage exécutable est détaillé dans [SCHEME](docs/SCHEME.md).

L'état courant est **M0 logiciel vérifié par simulation, validation physique en attente du câblage**.

## Installation

```bash
make install
make test
make firmware-build
```

Le broker M0 accepte les connexions anonymes. Il doit rester limité au réseau local de confiance.

## Vérification sans matériel

Ouvrir trois terminaux après `make broker-up` :

```bash
# terminal 1
make api

# terminal 2
make simulator

# terminal 3
make verify-sim
```

Le dernier processus doit sortir avec le code `0`, afficher `"passed": true` et écrire un rapport `data/reports/m0-simulated_protocol-*.json`.

## Préparation de la GOOUUU ESP32-S3-CAM

1. Éditer `backend/esp/firmware/include/secrets.h` : SSID, mot de passe Wi-Fi, adresse IP du broker et URL du Mac mini.
2. Vérifier que `API_BASE_URL` utilise une IP joignable par l'ESP32, jamais `127.0.0.1`.
3. Brancher le port USB-série CH343/TTL de la carte. Si plusieurs ports série sont présents, les lister avant le flash.
4. Compiler et flasher le profil de vérification :

```bash
make firmware-ports
make firmware-upload-verify
make firmware-monitor
```

Le profil `esp32-s3-cam-verify` publie la télémétrie toutes les **5 s** et un JPEG toutes les **30 s**. Le profil normal conserve les cadences finales de **1 min** et **24 h**.

Au boot, le moniteur série doit indiquer :

```text
Wi-Fi connected: ...
MQTT connected
boot: camera=ok, ADC=ok, PSRAM=ok, reset_reason=...
JPEG upload HTTP 201
```

## Vérification physique progressive

Les étapes 1 à 3 n'envoient aucune commande physique.

1. Câbler et contrôler le montage selon [SCHEME](docs/SCHEME.md).
2. Alimenter l'ESP32 avec les actionneurs déconnectés et contrôler le boot dans `make firmware-monitor`.
3. Vérifier la télémétrie, le statut et le JPEG en lecture seule. Le script démarre localement le broker et le backend s'ils sont absents :

```bash
lab/scripts/mount_check.sh --mode read-only
```

4. Après contrôle au multimètre, tester une impulsion de **500 ms** dans une boucle hydraulique sûre :

```bash
lab/scripts/mount_check.sh --mode smoke --without-light
```

Le smoke test demande une autorisation avant l'impulsion et des confirmations après observation. Avec `--without-light`, il valide la pompe et le signal logique `GPIO47`, mais pas une émission lumineuse physique.

## Gate M0 complet

Avant le test, placer la pompe dans une boucle hydraulique fermée capable d'absorber les 20 impulsions. Observer manuellement l'état OFF au boot/reset, le débit physique et la réponse lumineuse, puis seulement déclarer ces observations dans la commande :

```bash
lab/scripts/mount_check.sh --mode endurance \
  --confirm-safe-boot \
  --confirm-pump-flow \
  --confirm-light-output
```

Le rapport ne passe que si tous les contrats sont reçus, **20 commandes pompe** sont acquittées, **20 JPEG distincts** sont observés, l'uptime ne régresse pas pendant **1 h**, et les trois constats physiques sont explicitement confirmés.

Le mode `endurance` est volontairement refusé avec `--without-light`. Sans source lumineuse, conserver les rapports `hardware_read_only` et `hardware_smoke` comme preuves partielles ; **M0 ne sera pas déclaré terminé**.

## Arrêt

```bash
make broker-stop
```
