# PlantAI — MVP, roadmap et reprise

Périmètre de livraison, ordre d'exécution et état courant du démonstrateur défini dans [[PROJECT]]. Les choix physiques sont dans [[HARDWARE]] et les contrats logiciels dans [[ARCHITECTURE]].

> Dernière mise à jour : **05:09**

---

## État courant

| Domaine | État final actuel |
|---|---|
| Projet | finalité, plante, trajectoire et critères de réussite définis |
| Hardware | contrôleur unique, GPIO, BOM et schémas définis ; câblage en cours côté utilisateur |
| Architecture logicielle | architecture cible définie ; socle M0 implémenté et testé |
| Infrastructure | Mac mini, réseau local et Ollama disponibles ; broker Mosquitto reproductible par Docker Compose |
| Firmware | acquisition, caméra, MQTT/HTTP, pompe, lumière, watchdog et état sûr implémentés ; deux profils PlatformIO compilés ; logique documentée dans [`backend/esp/README.md`](../../backend/esp/README.md) |
| Backend | FastAPI, validation Pydantic, ingestion MQTT, SQLite et stockage JPEG implémentés |
| Vérification | 17 tests passent ; scénario M0 simulé de bout en bout validé ; contrôleur de montage hardware prêt |
| Lumière | aucune source disponible ; intégration différée après validation de l'irrigation |
| Expérience | aucune culture démarrée |

### Configuration de reprise

- **Contrôleur** : 1× GOOUUU ESP32-S3-CAM N16R8 pour capteurs, caméra, pompe et lumière future.
- **Firmware cible** : Arduino-ESP32 via PlatformIO.
- **Montage initial** : capteurs + caméra + pompe, sans source lumineuse pilotée.
- **Entrées analogiques** : ADC interne 12 bits ; niveau sur `GPIO2` dédié ; sol et KY-018 multiplexés sur `GPIO1` par power-gating `GPIO41`/`GPIO42`.
- **Actionneurs** : pompe sur `GPIO21` via MOSFET ; lumière future sur `GPIO47` via un second étage de puissance.
- **État sûr** : pompe et lumière OFF au boot, reset, watchdog et perte de commande.

Le pinout complet et les broches interdites restent canoniques dans [[HARDWARE#GPIO retenus]].

---

## Stratégie de livraison

```text
V0.5 : hardware fiable
  M0 communication → M1 calibration → M2 données 24 h

MVP : boucle autonome rejouable
  M3 agent → M4 boucle fermée → M5 vision → M6 RAG → M7 démonstrateur Arabidopsis

Transfert :
  M8 seconde espèce avec la même architecture et le même hardware
```

Les jalons sont séquentiels. Un jalon ne démarre que lorsque la Definition of Done du précédent est satisfaite.

---

## V0.5 — prérequis hardware et données

### Finalité

Prouver que le système communique, mesure et agit de façon caractérisée, puis conserve 24 h de données fiables. Aucune brique IA n'est requise pour valider V0.5.

### Périmètre

| Jalon | Résultat attendu |
|---|---|
| M0 — Communication hardware | télémétrie reçue ; caméra, pompe et LED commandables de bout en bout |
| M1 — Calibration | lectures et commandes reliées à des grandeurs physiques mesurées |
| M2 — Pipeline de données | 24 h de télémétrie brute et calibrée persistées sans défaut invalidant |

### Definition of Done V0.5

- les capteurs publient des mesures plausibles, horodatées et identifiées ;
- la caméra produit un JPEG exploitable à la fréquence prévue ;
- les commandes pompe et lumière produisent un résultat physique vérifié ;
- aucune donnée brute non calibrée ne pilote une décision ;
- les valeurs brutes et calibrées sont toutes deux archivées ;
- la calibration `durée pompe → volume` est répétable dans la tolérance fixée en M1 ;
- 24 h de télémétrie sont persistées sans défaut invalidant ;
- une perte réseau, backend ou firmware ramène les actionneurs à OFF.

> [!warning] Gate lumière
> Le montage sans source lumineuse permet d'avancer sur la caméra, les capteurs et l'irrigation, mais **M0 reste incomplet** jusqu'à la validation de la commande lumineuse.

---

## MVP — démonstrateur *Arabidopsis*

### Fonction livrée

```text
mesurer l'humidité du substrat
→ observer sa trajectoire
→ détecter un état critique
→ récupérer le contexte scientifique
→ formuler une hypothèse
→ proposer une irrigation ou une action lumineuse
→ valider la proposition par le Safety Guard
→ exécuter l'action
→ observer la réponse
→ évaluer et enregistrer le cycle complet
```

### Definition of Done M7

- un cycle complet d'*Arabidopsis thaliana* est monitoré et contrôlé ;
- irrigation et éclairage fonctionnent dans leurs enveloppes calibrées ;
- une image quotidienne produit des métriques de rosette et de couleur ;
- le RAG fournit des passages scientifiques identifiés et conservés ;
- chaque sortie LLM est structurée et validée ;
- chaque action passe par le Safety Guard déterministe ;
- chaque décision est rejouable depuis les données persistées ;
- les observations post-action sont comparées aux effets attendus ;
- les traces agentiques sont corrélées dans LangFuse local ;
- le dashboard présente la dernière image et les principales courbes ;
- la BOM et le coût réel du démonstrateur sont documentés ;
- l'expérience fonctionne sans service cloud.

---

## Roadmap

| Jalon | Objectif | Definition of Done | Statut |
|---|---|---|---|
| Préparation | spécifications consolidées | quatre documents canoniques cohérents | **[DONE]** |
| M0 | communication hardware | logiciel et simulation terminés ; branchements et preuves physiques restant à exécuter | **[TODO]** |
| M1 | calibration | ADC → grandeurs calibrées ; durée pompe → mL ; PPFD caractérisée | **[TODO]** |
| M2 | pipeline de données | 24 h de télémétrie fiable en SQLite | **[TODO]** |
| M3 | agent LangGraph | cycle complet simulé et sérialisé sans action physique directe | **[TODO]** |
| M4 | boucle fermée | hypothèse → action gardée → observation → évaluation → mémoire | **[TODO]** |
| M5 | vision | image quotidienne → métriques et tendance de croissance | **[TODO]** |
| M6 | RAG | retrieval scientifique pertinent, filtré et traçable | **[TODO]** |
| M7 | démonstrateur *Arabidopsis* | cycle de culture complet, local, rejouable, BOM documentée | **[TODO]** |
| M8 | transfert seconde espèce | même architecture/hardware, adaptations documentées | **[TODO]** |

---

## Backlog par jalon

### M0 — Communication hardware

#### Préparation physique

- [TODO] Photographier recto/verso et confirmer la sérigraphie de chaque carte et module.
- [TODO] Confirmer que le « Color Nano V4 » possédé est bien un Arduino Nano/ATmega328P et non un ESP32.
- [TODO] Inventorier les MOSFET, diodes, résistances, alimentations, fusibles et connecteurs disponibles.
- [DONE] Statuer sur l'ADC : pas d'ADS1115 disponible, acquisition portée sur l'ADC interne de l'ESP32-S3.
- [TODO] Acheter uniquement les éléments indispensables manquants de [[HARDWARE#À ajouter maintenant — prototype sans lumière pilotée]].
- [TODO] Monter l'électronique hors zone humide avec borniers détrompés et bac de rétention.

#### Firmware et communication

- [DONE] Créer le firmware Arduino-ESP32/PlatformIO dans `backend/esp/firmware/`.
- [DONE] Configurer le pinout canonique de [[HARDWARE]].
- [DONE] Implémenter Wi-Fi, MQTT, identifiant device, horodatage et `schema_version`.
- [DONE] Publier les lectures capteurs, l'uptime, le statut watchdog et la cause du dernier reset.
- [DONE] Implémenter capture JPEG et upload HTTP.
- [DONE] Recevoir les commandes pompe/lumière expirables et publier leur résultat effectif.
- [DONE] Imposer localement l'état OFF au boot, sur commande invalide, sur perte réseau et après expiration du bail lumineux.
- [DONE] Compiler les profils normal et vérification pour la GOOUUU ESP32-S3-CAM N16R8.
- [DONE] Documenter le firmware, les contrats réseau, les sécurités et la procédure de vérification dans [`backend/esp/README.md`](../../backend/esp/README.md).
- [DONE] Implémenter FastAPI, ingestion MQTT, SQLite, stockage JPEG et endpoints M0.
- [DONE] Valider le protocole complet avec le simulateur ESP32 et un rapport JSON passant.

#### Vérification

- [DONE] Fournir un vérificateur sans actionnement et un vérificateur actif à impulsion bornée.
- [DONE] Fournir un mode d'endurance exigeant 20 impulsions, 20 JPEG et 1 h sans régression d'uptime.
- [TODO] Tester ESP32 + caméra seuls pendant 1 h sans reset.
- [TODO] Caractériser chaque capteur en 3,3 V sans actionneur connecté.
- [TODO] Vérifier les sorties analogiques au multimètre avant raccordement : `0–3,1 V`, pleine échelle réelle de l'ADC interne.
- [TODO] Vérifier que `light_raw` et `substrate_moisture_raw` varient indépendamment, preuve que le multiplexage `GPIO1` fonctionne.
- [TODO] Vérifier pompe OFF au boot, reset et watchdog.
- [TODO] Exécuter 20 cycles pompe + capture sans brownout.
- [TODO] Définir la surface et la géométrie éclairées.
- [TODO] Choisir une source horticole basse tension atteignant la PPFD cible au couvert.
- [TODO] Valider d'abord la source avec un programmateur certifié.
- [TODO] Ajouter ensuite la commande `GPIO47`/MOSFET et vérifier OFF au boot.

### M1 — Calibration

- [TODO] Remplacer la sonde de sol résistive par une sonde capacitive documentée.
- [TODO] Remplacer le capteur de niveau à pistes nues par un flotteur NC pour l'interlock.
- [TODO] Remplacer le DHT11 par un SHT40/SHT41.
- [TODO] Remplacer le KY-018 par un VEML7700.
- [TODO] Ajouter un SCD40/SCD41 pour la mesure du CO₂ requise en V1.
- [TODO] Calibrer l'humidité du substrat dans le substrat et le pot réels.
- [TODO] Mesurer au moins 10 activations par durée de pompe candidate.
- [TODO] Fixer la tolérance de dosage à partir de la dispersion mesurée.
- [TODO] Remplacer la pompe immergée par une péristaltique si cette tolérance n'est pas atteinte.
- [TODO] Mesurer l'homogénéité et la PPFD au niveau de la rosette.
- [TODO] Fixer photopériode, période sombre et intensité maximale dans la configuration.

### M2 — Pipeline de données

- [TODO] Créer les migrations SQLite et repositories définis dans [[ARCHITECTURE#Persistance]].
- [TODO] Implémenter ingestion brute, calibration et indicateurs de qualité.
- [TODO] Implémenter les métriques glissantes initiales.
- [TODO] Conserver 24 h de données sans rupture invalidante.
- [TODO] Tester reprise après redémarrage du backend, du broker et de l'ESP32.

### M3 — Agent LangGraph

- [TODO] Implémenter `PlantState` et `AgentState`.
- [TODO] Implémenter le graphe et ses nœuds avec sorties structurées.
- [TODO] Créer le serveur MCP stdio et l'outil de todo list obligatoire.
- [TODO] Conserver `{tool, args, output}` pour chaque appel.
- [TODO] Tester un cycle complet sur fixtures, sans action hardware.

### M4 — Boucle fermée

- [TODO] Implémenter le Safety Guard et ses tests de refus.
- [TODO] Connecter action approuvée → MQTT → résultat hardware.
- [TODO] Planifier et persister l'observation post-action.
- [TODO] Comparer réponse attendue et observée.
- [TODO] Rejouer un cycle intégral depuis `agent_cycles`.

### M5 — Vision

- [TODO] Fixer caméra, fond, distance, exposition et marqueur géométrique.
- [TODO] Implémenter segmentation, calibration pixels → mm et métriques définies.
- [TODO] Produire une image et des métriques par jour.
- [TODO] Vérifier la stabilité sur plusieurs jours sans déplacement mécanique.

### M6 — RAG et observabilité

- [TODO] Installer le modèle d'embeddings local `nomic-embed-text-v2-moe`.
- [TODO] Vérifier que le Python retenu autorise le chargement de `sqlite-vec`.
- [TODO] Constituer le corpus avec les métadonnées obligatoires.
- [TODO] Implémenter ingestion, retrieval guidé par `PlantState` et provenance.
- [TODO] Relier cycles et appels d'outils à l'instance LangFuse locale.
- [TODO] Tester pertinence, filtrage et traçabilité sur un jeu de questions fixé.

### M7 — Démonstrateur *Arabidopsis*

- [TODO] Geler configuration, prompts, modèles, corpus, firmware et BOM de l'expérience.
- [TODO] Exécuter un cycle complet de culture.
- [TODO] Documenter incidents, maintenances, données manquantes et interventions manuelles.
- [TODO] Produire le rapport de faisabilité et le coût réel.

### M8 — Transfert à une seconde espèce

- [TODO] Sélectionner une espèce pertinente pour les laboratoires agrochimiques et mesurable avec le dispositif.
- [TODO] Adapter configuration, seuils, corpus RAG et métriques biologiques.
- [TODO] Réutiliser le même hardware et la même architecture.
- [TODO] Exécuter et documenter l'expérience de transfert.

---

## Prochaines actions

1. **Terminer le câblage** selon [`docs/SCHEME.md`](../../docs/SCHEME.md), sans source lumineuse dans un premier temps.
2. **Renseigner les secrets locaux** dans `backend/esp/firmware/include/secrets.h`.
3. **Flasher `esp32-s3-cam-verify`** et contrôler le boot série, la PSRAM, la caméra et la ligne `ADC=ok`.
4. **Exécuter la vérification read-only**, puis une impulsion pompe de 500 ms en boucle hydraulique sûre.
5. **Exécuter l'endurance 1 h / 20 cycles** et conserver le rapport JSON.
6. **Ajouter la source lumineuse**, vérifier sa réponse physique et fermer M0.

---

## Commandes de reprise

```bash
make test
make firmware-build
make broker-up
make api
make firmware-upload-verify
make firmware-monitor

# vérification partielle, puis impulsion contrôlée sans lampe
lab/scripts/mount_check.sh --mode read-only
lab/scripts/mount_check.sh --mode smoke --without-light

# gate final après préparation hydraulique et lumineuse
lab/scripts/mount_check.sh --mode endurance \
  --confirm-safe-boot --confirm-pump-flow --confirm-light-output
```

Chaque exécution écrit `data/reports/m0-*.json`. Le rapport hardware final reste en échec si l'endurance, le constat OFF au boot/reset, le débit physique ou la lumière physique ne sont pas prouvés. Sans source lumineuse, s'arrêter au smoke test `--without-light` et conserver ce résultat comme **validation partielle**, jamais comme M0 terminé.

---

## Résumé machine-readable

```yaml
status: m0_software_ready_hardware_validation_pending
current_gate: m0_hardware_communication
infrastructure_ready: [mac_mini, local_network, ollama]
documentation_ready: [project, hardware, architecture, mvp_roadmap_quick_catch, wiring_scheme, esp_runtime_readme]
software_ready: [fastapi, mqtt_ingestion, sqlite, jpeg_storage, esp32_firmware, simulator, m0_verifier, mount_checker]
software_evidence: [17_tests_passed, platformio_normal_build_passed, platformio_verify_build_passed, simulated_m0_report_passed]

v0_5:
  scope: [m0, m1, m2]
  requires_ai: false
  exit_gate: 24h_reliable_calibrated_telemetry

mvp:
  scope: [m3, m4, m5, m6, m7]
  organism: Arabidopsis_thaliana
  exit_gate: complete_local_replayable_culture_cycle

transfer:
  scope: [m8]
  exit_gate: second_species_same_hardware_and_architecture

next_actions:
  - finish_wiring
  - configure_firmware_secrets
  - flash_verification_firmware
  - run_read_only_hardware_check
  - run_safe_pump_check
  - run_one_hour_twenty_cycle_endurance
  - add_and_verify_physical_light
```
