# Runbook de développement sur Helios

Mise à jour le **28:11 (2026)**. Point d’entrée commun à Codex et Claude Code. Pour reprendre, lire [l’état courant](QUICK_CATCH.md), les [critères de passage](ROADMAP.md) et les actions [agent](AGENT-TODO.md) et [humain](HUMAN-TODO.md).

Pour lancer la première session depuis la racine du dossier sur Helios, donner à l’agent cette instruction.

> Lis AGENTS.md et lab/docs/RUNBOOK.md, puis reprends la phase 1 avec le socle récupéré de tempo/. Relève la carte et l’outillage avec moi, confirme la compatibilité du firmware existant, puis vérifie le premier chemin de flash et de capture série.

## Première session — phase 1

| Étape | Vérification à enregistrer |
|---|---|
| Ouvrir le dossier sur **Helios**, identifier le checkout et relever macOS, l’architecture et les outils disponibles. | Nom de l’hôte, version de macOS, architecture, révision de départ si disponible et outillage observé. |
| Avec l’humain, identifier la référence et la révision de la carte, le câblage et les sorties qui doivent rester sûres au démarrage et au reset. Brancher l’ESP32 par USB. | Cible identifiée et port associé à la carte. Configuration du montage et méthode d’observation des sorties notées. |
| Confirmer la compatibilité de la carte avec le firmware Arduino/PlatformIO récupéré. Identifier la cible et le port, flasher avec les actionneurs déconnectés et capturer la sortie série. | Commandes exactes, résultat du flash, message de démarrage, télémétrie minimale et résultat du contrôle de l’état sûr. |
| Relancer la séquence selon la procédure consignée. | Trace de référence et procédure réutilisable, avec étape manuelle et condition de reprise si nécessaire. |

Le socle [récupéré de la pré-version](RECUPERATION.md) utilise **Arduino-ESP32/PlatformIO**, avec une GOOUUU ESP32-S3-CAM N16R8 unique. MicroPython et les deux cartes de la fiche historique ne constituent plus la base de développement. Le port et la compatibilité avec le matériel présent restent à confirmer ; aucun flash n’a été exécuté pendant la récupération.

```bash
# installation propre, puis contrôles sans carte
make install
make test

# premier diagnostic sur carte seule, sans configuration réseau
make firmware-build-usb-bench

# pour le firmware réseau, créer puis renseigner secrets.h localement
cp backend/esp/firmware/include/secrets.example.h backend/esp/firmware/include/secrets.h
make firmware-build
make firmware-ports

# après identification de la cible et du port ; actionneurs déconnectés
make firmware-upload-verify
make firmware-monitor

# vérification réseau sans commande d’actionnement
lab/scripts/mount_check.sh --mode read-only
```

L’installation propre dans `.venv` et les 17 tests sont vérifiés le **28:11 (2026)** sous Python 3.14.7. Le support Python 3.9 déclaré reste à vérifier. Pour le premier flash sur carte seule, utiliser le profil `esp32-s3-cam-usb-bench` et la [procédure USB](../../backend/esp/README.md#premier-diagnostic-sur-usb) : aucun réseau ni commande d’actionnement, état logiciel des sorties et captures JPEG observés par série. Préserver le firmware présent et nommer explicitement le port avant le flash.

Le fichier `.env.example` documente les variables du processus mais ne les charge pas. Consigner les commandes effectivement validées dans le wiki local. Avant toute commande active de pompe, traiter les opérations firmware bloquantes listées dans [AGENT-TODO](AGENT-TODO.md) : le POST JPEG peut retarder l’arrêt d’une impulsion. Le montage, les tensions et la BOM de [HARDWARE](HARDWARE.md) et [SCHEME](SCHEME.md) sont hérités et restent à qualifier avec l’humain.

## Boucle d’un agent de code

1. **Reprendre.** Lire la phase, le dernier résultat et la tâche ouverte. Fixer le résultat observable, le périmètre de modification, le contrôle de référence et le budget d’itérations ou de temps avant de démarrer.
2. **Modifier et vérifier sur Helios.** Partir de la révision ou de l’état identifié. Conserver les vérifications d’acceptation. Exécuter les tests et enregistrer leur résultat. Avant un flash, identifier la cible et éviter les opérations simultanées sur la même carte.
3. **Décider sur les preuves.** Quand un contrôle échoue, corriger dans le budget disponible. Conserver la dernière révision validée et ses artefacts. Arrêter quand l’objectif est vérifié, le budget atteint, ou la reprise dépend d’un accès, d’une mesure ou d’une intervention humaine.
4. **Rendre la reprise possible.** Dans [ELN.md](ELN.md), consigner la phase, la tâche, la date, la révision, la configuration, la cible, les commandes, les résultats, la nature de la preuve et le chemin des traces. Mettre le prochain pas dans [QUICK_CATCH.md](QUICK_CATCH.md) et l’action ouverte dans le TODO approprié.

## Passage de la simulation au matériel

- **Phase 2.** Utiliser la simulation pour les scénarios de régression. Passer sur le banc sans plante pour les preuves physiques. Documenter les contrôles encore manuels. Vérifier vision, RAG et LLM sur des jeux de test identifiés. La validation de phase exige les trois types de preuves listés dans la [roadmap](ROADMAP.md).
- **Phase 3.** Partir d’un protocole approuvé qui fixe les changements admissibles, les limites d’action, la qualité et la fraîcheur des mesures, les fenêtres de déploiement et d’observation, les critères d’acceptation et les conditions de retour arrière. Garder la version validée précédente. Tester chaque révision avant déploiement, vérifier démarrage, liaison et première télémétrie après déploiement, puis comparer les mesures à la référence. En cas d’échec, rétablir la version précédente selon le protocole. Si l’état est incertain, passer en mode sûr et demander une intervention.
- **Phase 4.** Associer la configuration, les données et chaque incident à la version effectivement testée. Appliquer les critères et la durée de campagne du protocole.

Le choix d’un lanceur et l’automatisation des vérifications se feront sur Helios avec les commandes de banc établies. Le contrat documentaire permet de mener les itérations dès la phase 1.
