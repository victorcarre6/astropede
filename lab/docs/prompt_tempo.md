# Mettre à jour le wiki NAS après récupération de PlantAI

Travaille depuis `/Users/victorcarre/code/astropede`. Mets à jour le wiki master `/Volumes/nas/wiki_master` avec les connaissances utiles de la pré-version PlantAI récupérée dans Astropède. Réalise cette mise à jour documentaire jusqu’à vérification, sans redemander une autorisation déjà donnée. Respecte les permissions effectives de la nouvelle session.

## Consignes et sources

Lis `AGENTS.md`, puis applique les skills **wiki-master** et **project-wiki** installés. Les copies locales se trouvent dans `/Users/victorcarre/.codex/skills/`. Respecte `.agentignore` s’il existe. Vérifie le montage réel du NAS avec `mount` ou `df -P` sous macOS ; son existence seule ne suffit pas.

Lis le suivi et les sources locales suivantes :

- `lab/docs/QUICK_CATCH.md`, `AGENT-TODO.md` et `HUMAN-TODO.md` ;
- `lab/docs/wiki/index.md` et `lab/docs/wiki/composants/socle-m0.md` ;
- `lab/docs/RECUPERATION.md` et les entrées pertinentes de `lab/docs/ELN.md` ;
- `lab/docs/PROJECT.md`, `ROADMAP.md` et `RUNBOOK.md` ;
- `lab/docs/HARDWARE.md`, `ARCHITECTURE.md` et `SCHEME.md`, pour les seuls détails nécessaires à la synthèse.

Consulte l’index du master, puis le dossier `/Volumes/nas/wiki_master/personnel/projets/astropede/`, notamment `index.md`, `phases.md`, `helios-et-banc.md` et `boucles-de-developpement.md`. Cherche les apports déjà présents avant de rédiger. Relis les journaux pertinents pour préserver les contributions concurrentes.

Le wiki local et le bilan de récupération sont les sources principales. Vérifie ponctuellement un détail dans le code actif si nécessaire. Aucun scan d’autres projets, de `tempo/.venv`, de `.platformio`, des builds, bases, images ou secrets n’est nécessaire. Ne lis ni ne copie `secrets.h`, `.env` ou des credentials.

## Contexte acquis à vérifier dans les sources

Le 23 novembre 2026, la pré-version a été trouvée dans **`tempo/` à la racine du projet**, pas dans `~/tempo`. Le code utile a déjà été récupéré dans le dossier actif ; il ne faut pas recommencer cette opération.

- Le socle M0 contient FastAPI, contrats Pydantic, ingestion MQTT, SQLite, stockage JPEG, firmware Arduino/PlatformIO, simulateur, vérificateur et contrôleur de montage.
- La configuration héritée utilise **une GOOUUU ESP32-S3-CAM N16R8** pour caméra, capteurs et pompe, avec éclairage piloté différé. Elle remplace comme base technique la piste initiale MicroPython à deux cartes. L’inventaire, les GPIO et le montage restent à confirmer physiquement.
- Les **17 tests ont passé** avant et après copie sous Python **3.14.7**, avec l’environnement fourni dans `tempo/.venv`. Le code importé est celui du dossier actif. L’installation propre et le support Python 3.9 déclaré n’ont pas été vérifiés.
- Les deux profils **`esp32-s3-cam`** et **`esp32-s3-cam-verify`** ont été recompilés avec les dépendances disponibles et les placeholders réseau de l’exemple public. Aucun flash ni essai physique n’a été réalisé ; le `secrets.h` temporaire a été supprimé.
- La simulation complète est déclarée réussie par la pré-version, mais aucun rapport source n’a été retrouvé. Elle n’a pas été rejouée pendant la récupération, car l’accès au socket Docker était refusé.
- Le POST JPEG synchrone peut bloquer `loop()` et retarder l’arrêt de la pompe. Ce constat de lecture impose correction et test avant actionnement ; aucun dépassement temporel n’a été mesuré sur carte.
- Autres limites héritées : bail lumineux absent du simulateur, traitement fragile des JSON non objets, critères de reset partiels du vérificateur, options MQTT du contrôleur non propagées au backend, et `sensors_ready` qui atteste l’ADC configuré sans prouver la présence des capteurs.
- La calibration, le Safety Guard de culture, la vision, le RAG, l’agent et le frontend ne sont pas implémentés.

La **roadmap active reste celle des quatre phases** du cadrage actuel. Les jalons M0–M8 de `lab/docs/legacy/MVP.md` diffèrent des M0–M7 de la fiche initiale ; ne les fusionne pas comme s’ils étaient identiques. La récupération ne valide aucune phase. La seconde espèce et le positionnement commercial de la pré-version ne sont pas de nouveaux engagements du projet.

## Mise à jour attendue

1. Réconcilie les pages existantes avec ces apports : base technique reprise, limites des preuves, premier chemin de reprise sur Helios. Préserve les critères des quatre phases et l’historique de conception. Dans `phases.md`, distingue la conception initiale de la base récupérée ; dans `helios-et-banc.md`, adapte le point de départ au code disponible sans présenter le banc comme qualifié.
2. Complète une page pertinente plutôt que créer un doublon. Si une page dédiée au socle M0 est nécessaire, ajoute-la dans le dossier Astropède avec un renvoi depuis son index. Synthétise les connaissances ; ne copie pas un corpus brut, les logs ou le récit de session.
3. Utilise le régime de documentation personnelle déjà établi dans `personnel/projets/astropede/`. Cite les sources privées effectivement lues avec leurs chemins actuels. Les anciens chemins Linux peuvent rester des références historiques, mais ne doivent pas être présentés comme les fichiers actifs sur cette machine.
4. Actualise index et journaux concernés, avec une entrée racine concise sans détails personnels inutiles. Conserve les pages au statut `draft`, avec métadonnées OKF et date de génération actuelle. Ne modifie pas le fond d’une page `verified` : documente un éventuel désaccord séparément, conformément au skill.

## Écriture et contrôles

Avant toute écriture NAS, acquiers exclusivement le verrou par `mkdir /Volumes/nas/wiki_master/.write-lock`, sans création des parents. Si le verrou existe, ne le supprime pas. Après acquisition, relis les fichiers visés avant fusion. Utilise des fichiers temporaires dans le même dossier, puis un renommage atomique ; libère uniquement le verrou acquis par cette session, y compris en cas d’échec.

Dans la session précédente, le NAS était monté et lisible, mais ce `mkdir` échouait avec `Operation not permitted`. Si cela se reproduit, rapporte l’erreur réelle et arrête l’écriture ; ne confonds pas refus de permission et NAS déconnecté. Ne contourne pas le verrou, ne monte pas le NAS et ne change pas ses permissions.

Vérifie les pages écrites, leurs sources, les liens absolus au bundle et leurs entrées d’index/journal. Distingue faits observés, déclarations de la pré-version et recommandations. Une relecture sans nouvel apport ne doit pas produire de modifications supplémentaires.

Après succès vérifié, mets à jour le suivi local : `ELN.md`, `QUICK_CATCH.md`, `AGENT-TODO.md` et l’item NAS de `HUMAN-TODO.md`. Coche cet item seulement après la mise à jour réelle du master. Préserve les autres tâches ouvertes et les anciennes traces d’échec. Si tu ajoutes un renvoi utile dans le wiki local, actualise ses métadonnées et son journal.

Ne corrige pas le code, ne relance pas les tests ou builds, n’installe rien, ne démarre aucun service et ne flashe ni n’actionne aucune carte : cette tâche concerne uniquement la documentation. N’annonce pas les résultats antérieurs comme des contrôles réexécutés aujourd’hui.

Termine par un compte rendu bref en français : pages réellement créées ou mises à jour, contrôles documentaires effectués, portée des preuves et éventuels blocages. Indique explicitement quels wikis ont été modifiés et si le verrou a été libéré.
