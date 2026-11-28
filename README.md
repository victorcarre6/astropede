# Astropède

Culture autonome et traçable d’*Arabidopsis thaliana*, développée sur **Helios**. Le [cadrage courant](lab/docs/PROJECT.md), la [roadmap en quatre phases](lab/docs/ROADMAP.md) et le [runbook](lab/docs/RUNBOOK.md) pilotent le projet.

## État au 28:11 (2026)

Le premier firmware de banc USB est flashé et vérifié sur carte seule : **23 trames valides**, caméra/JPEG, PSRAM disponible et lectures GPIO LOW, sans réseau ni commande d’actionnement. L’installation locale est autonome ; **17 tests et les trois builds passent**. La phase 1 reste ouverte pour les mesures électriques et la confirmation physique. Voir le [point de reprise](lab/docs/QUICK_CATCH.md) et la [procédure USB](backend/esp/README.md#premier-diagnostic-sur-usb).

Historique du 23:11 : le socle M0 de la pré-version `tempo/` a été récupéré : FastAPI, ingestion MQTT, SQLite, stockage JPEG, firmware Arduino/PlatformIO, simulateur et vérificateur. **17 tests passent** sur le code récupéré avec Python 3.14.7 et **les deux profils firmware compilent**, avec configuration réseau d’exemple. La phase 1 reste ouverte : aucune preuve physique n’a été produite pendant cette récupération.

La configuration héritée utilise **une GOOUUU ESP32-S3-CAM N16R8** pour caméra, capteurs et pompe, avec éclairage piloté différé. L’inventaire, le câblage et les tensions restent à confirmer sur le matériel présent. Voir [HARDWARE](lab/docs/HARDWARE.md), [SCHEME](lab/docs/SCHEME.md), [ARCHITECTURE](lab/docs/ARCHITECTURE.md) et le [bilan de récupération](lab/docs/RECUPERATION.md).

## Vérification logicielle

```bash
make install
make test
```

L’environnement livré dans la pré-version permet aussi une vérification immédiate, sans le copier :

```bash
make test PYTHON=tempo/.venv/bin/python
```

Les variables de [.env.example](.env.example) sont lues depuis l’environnement du processus ; le fichier `.env` n’est pas chargé automatiquement.

## Simulation sans carte

Utiliser un broker isolé de toute carte réelle : le simulateur et le vérificateur partagent les topics et l’identifiant par défaut du firmware.

```bash
make broker-up
# dans des terminaux distincts
make api
make simulator
make verify-sim
```

Le vérificateur écrit `data/reports/m0-simulated_protocol-*.json`. La simulation de bout en bout doit être relancée ici ; la pré-version la déclarait réussie, mais aucun rapport source n’a été retrouvé. Le broker et l’API M0 sont sans authentification et réservés au réseau local de confiance.

## Reprise matérielle

Suivre le [runbook](lab/docs/RUNBOOK.md). **Avant tout essai actif de pompe, corriger et tester les opérations bloquantes du firmware** : un upload JPEG peut retarder l’arrêt d’une impulsion. Les autres limites et actions restantes sont consignées dans [RECUPERATION](lab/docs/RECUPERATION.md) et les [actions agent](lab/docs/AGENT-TODO.md).

Les secrets réseau ne sont pas récupérés. Après identification de la carte, créer localement `backend/esp/firmware/include/secrets.h` à partir de `secrets.example.h`. Les commandes de flash et d’actionnement restent des outils opérateur ; le Safety Guard de culture n’est pas encore implémenté.

La pré-version `tempo/` reste disponible comme source. Les anciens cadrages sont conservés dans [lab/docs/legacy/](lab/docs/legacy/). Ils ne remplacent pas la roadmap actuelle.
