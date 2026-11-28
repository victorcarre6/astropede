---
type: composant
title: Socle M0 récupéré de PlantAI
description: Code récupéré de PlantAI, interfaces disponibles et limites des validations logicielles et matérielles.
tags: [esp32, firmware, mqtt, fastapi, recuperation, validation]
sources:
  - id: provenance
    resource: lab/docs/RECUPERATION.md
  - id: preuves
    resource: lab/docs/ELN.md
  - id: api
    resource: backend/api/app.py
  - id: firmware
    resource: backend/esp/firmware/src/main.cpp
  - id: verifier
    resource: scripts/verify_m0.py
  - id: simulation
    resource: scripts/simulate_esp32.py
generated:
  by: codex
  at: 2026-11-28T14:14:18+01:00
status: draft
---

# Périmètre

Le socle repris de `tempo/` comprend FastAPI, ingestion MQTT validée par Pydantic, SQLite, JPEG sur disque, firmware Arduino/PlatformIO, simulateur et vérificateur opérateur. La cible héritée est une GOOUUU ESP32-S3-CAM N16R8 unique ; le montage initial diffère la lampe. La calibration, le Safety Guard de culture, la vision, le RAG et l’agent ne sont pas implémentés.[^provenance]

Les quatre phases actives du projet prévalent sur les anciennes roadmaps. La fiche racine décrit une architecture initiale différente (MicroPython, deux cartes) ; la pré-version fournit le code Arduino à reprendre, sous réserve de confirmer la carte physique.[^provenance]

# Interfaces disponibles

L’API expose `/api/v1/health`, `/telemetry/latest`, `/images`, `/images/latest` et `/actions/{action_id}`. L’ingestion MQTT reçoit environnement, substrat, statut et résultat d’action. Les commandes de commissionnement restent dans le vérificateur opérateur, derrière `--allow-actuation`.[^api][^verifier]

Les lanceurs utilisent `python -m scripts.simulate_esp32` et `python -m scripts.verify_m0` pour charger les packages actifs. L’installation propre vérifiée le 28 novembre permet `make test` avec `.venv/bin/python` ; `make test PYTHON=tempo/.venv/bin/python` reste la commande historique de récupération. Aucun environnement ni secret source n’est nécessaire à copier.[^provenance][^preuves]

# Preuves et limites

- Les 17 tests passent avant et après récupération, sous Python 3.14.7. Ils couvrent les contrats, l’API, l’ingestion et des critères de rapport ; ils ne qualifient pas le câblage ou les délais embarqués.[^preuves]
- Les profils normal et vérification compilent avec les dépendances récupérées et les placeholders réseau. Aucun flash n’a été exécuté. Le support Python 3.9 déclaré reste non exécuté.[^preuves]
- La pré-version annonce un scénario simulé réussi, mais aucun rapport n’est disponible dans la copie. Le scénario n’a pas été rejoué pendant la récupération : l’accès Docker était refusé.[^preuves]
- La pompe est arrêtée depuis `loop()`. Le POST JPEG synchrone peut bloquer cette boucle et prolonger l’impulsion ; traiter les opérations bloquantes avant un essai actif.[^firmware]
- `sensors_ready` atteste l’initialisation ADC, pas la présence d’un capteur. Les tensions, les réponses indépendantes des capteurs multiplexés et les sorties sûres nécessitent une preuve physique.[^firmware][^provenance]
- Le simulateur partage les contrats de messages mais ne reproduit pas le bail lumineux ni l’ordonnancement du firmware. Le vérificateur n’exige l’absence de reset que pour l’endurance complète ; un rapport partiel n’est pas une qualification générale.[^simulation][^verifier]

# Identification USB et mémoire sur Helios

Le diagnostic du 28 novembre 2026, carte seule sur USB confirmée par l’humain, identifie via esptool 4.9.0 **ESP32-S3 QFN56 révision 0.2**, Flash **16 Mo** et PSRAM intégrée **8 Mo** annoncée dans les caractéristiques du chip. C’est cohérent avec la configuration mémoire N16R8 héritée, sans identifier la marque/révision de la carte ni tester les mémoires.[^preuves]

L’interface initiale `Espressif Device` (`303a:4001`) est reconnue, mais l’essai automatique `flash_id` échoue en synchronisation. Après **BOOT maintenu, RESET appuyé puis relâché, BOOT relâché**, l’interface devient `USB JTAG/serial debug unit` (`303a:1001`) et la commande réussit avec `--before no_reset --no-stub`. Le port passe de `/dev/cu.usbmodem1234561` à `/dev/cu.usbmodem11401` : réénumérer les ports avant chaque accès ; le nom du périphérique n’est pas une identité stable. L’ouverture série a nécessité un accès autorisé hors du bac à sable.[^preuves]

Le diagnostic n’écrit ni n’efface la Flash, ne charge aucun stub et demande un reset en sortie. Il ne qualifie pas le firmware installé, son démarrage, la caméra, les capteurs ou les sorties sûres. La phase 1 reste ouverte.[^preuves]

# Profil de banc USB sans réseau

Le profil `esp32-s3-cam-usb-bench` réutilise l’initialisation caméra et sorties de `main.cpp`, mais quitte `setup()` avant le réseau et réserve `loop()` au diagnostic USB CDC. Il compile avec l’exemple public sans configuration réseau locale. Les handlers de commande ne sont pas liés dans l’ELF du profil de banc contrôlé le 28 novembre 2026.[^firmware][^preuves]

`make firmware-build-usb-bench` produit ce profil. Une ligne JSON par seconde rapporte uptime/reset, tailles Flash/PSRAM, caméra, taille d’un JPEG avec marqueurs SOI/EOI et lectures LOW des broches pompe/lumière. Ce contrôle ne calibre pas les capteurs, ne valide pas la qualité visuelle du JPEG et ne remplace pas une mesure électrique des sorties. Le firmware réseau reste soumis à son correctif temporel avant actionnement.[^firmware]

L’installation propre du 28 novembre 2026 crée `.venv` et `.platformio` dans le dossier actif ; les 17 tests passent sous Python 3.14.7, indépendamment des environnements de `tempo/`. Les trois profils compilent avec les dépendances déclarées. Le support Python 3.9 reste non testé.[^preuves]

# Premier flash du banc USB vérifié

Le 28 novembre 2026, le firmware précédent est sauvegardé intégralement (16 Mo, copie locale privée), puis le profil USB est flashé sur la cible identifiée avec vérification des hashes de chaque bloc. Le reset automatique laisse d’abord la carte en `DOWNLOAD(USB/UART0)` : aucune trame n’est reçue. **RESET seul**, sans BOOT, lance ensuite le firmware ; la console se déconnecte à la réénumération et doit être rouverte.[^preuves]

Le contrôle de la console passe sur **23 trames et 22 s** : Flash 16 777 216 octets, PSRAM gérée 8 386 199 octets, caméra prête, JPEG de 7 262 à 10 189 octets, broches pompe/lumière lues LOW et uptime strictement croissant. Le binaire est identifié par son SHA256 et le rapport conserve les trames et les assertions. La procédure est dans `backend/esp/README.md`.[^preuves]

Ces observations confirment l’exécution du firmware de banc et des captures avec marqueurs JPEG valides. Elles ne qualifient pas la qualité visuelle, les capteurs, les tensions physiques des sorties ou l’ensemble de la RAM. La restauration de la sauvegarde n’a pas été testée. Garder la phase 1 ouverte jusqu’aux observations physiques et à la répétition du chemin de reprise.[^preuves]

# Reprise recommandée

Confirmer physiquement la carte et les modules, mesurer les sorties au boot/reset et répéter la procédure USB, actionneurs déconnectés. Le premier flash et la télémétrie série du profil de banc sont vérifiés. Corriger et tester l’arrêt temporel du firmware réseau avant un essai actif. Rejouer la simulation avec un broker isolé des cartes réelles : les topics et identifiants par défaut sont partagés.[^provenance][^firmware][^simulation]

# Voir aussi

[Synthèse personnelle sur le NAS](/Volumes/nas/wiki_master/personnel/projets/astropede/socle-m0.md) : interfaces, portée des preuves et reprise sur Helios. Ce lien externe au bundle local pointe vers le wiki master.

[^provenance]: Bilan de récupération et arbitrages datés du 23:11 (2026).
[^preuves]: Entrées « Récupération de la pré-version PlantAI » du 23 novembre, « Première détection série USB » et « Installation autonome et premier flash du banc USB » du 28 novembre 2026 dans le cahier de laboratoire.
[^api]: Routes et lifespan de `create_app()`.
[^firmware]: `uploadImage()`, `stopCompletedPumpPulse()`, `setup()` et `loop()`.
[^verifier]: `verify()`, `_build_report()` et options de commissionnement.
[^simulation]: Exécution des commandes et gestion des sorties du simulateur.
