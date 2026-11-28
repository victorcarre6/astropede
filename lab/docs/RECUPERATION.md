# Récupération de la pré-version PlantAI

**23:11 (2026).** Source fournie : `tempo/` dans le dossier Astropède ; `~/tempo` n’existe pas. Le code source de cette pré-version est conservé. Aucun dépôt Git n’est présent à la racine : l’état de départ est le dossier documentaire du 23:11 et la copie locale de la pré-version, sans révision Git disponible.

## Éléments repris

| Origine dans `tempo/` | Destination / rôle |
|---|---|
| `backend/`, sans `.pio`, caches ni `secrets.h` | même arborescence : API, contrats Pydantic, ingestion MQTT, SQLite, JPEG et firmware |
| `scripts/` et `tests/`, sans caches | simulateur, vérificateur M0 et 17 tests |
| `pyproject.toml`, `Makefile`, `compose.yaml`, `.env.example`, `.gitignore` | installation, commandes et configuration publique |
| `config/mosquitto.conf` | broker M0 sans authentification sur réseau local de confiance |
| `lab/scripts/mount_check.sh` | contrôleur opérateur read-only / smoke / endurance |
| `lab/docs/HARDWARE.md`, `ARCHITECTURE.md`, `SCHEME.md` | documentation technique reprise et liens corrigés |
| `lab/docs/PROJECT.md`, `MVP.md`, `schema_explanation.md` et `README.md` | copies sources dans `lab/docs/legacy/`, sans fusion de leurs anciennes roadmaps |

Les environnements `.venv`, `.platformio`, les builds `.pio`, bases, images, rapports, secrets et variantes `*_COMPRESSED.md` ne sont pas importés dans les sources actives. Les dépendances déjà présentes ont été réutilisées pour la compilation ; les bibliothèques locales et nouveaux builds restent dans les chemins ignorés. `config/prompts.yaml` est vide ; aucun code d’agent, de RAG, de vision ou de frontend n’est présent à récupérer.

## Arbitrages

- **Hardware** : reprendre la carte unique GOOUUU ESP32-S3-CAM N16R8 et Arduino/PlatformIO comme base concrète, à confirmer sur la carte disponible. Cela remplace la piste MicroPython à deux cartes de la fiche initiale.
- **Montage** : démarrer sans lampe pilotée comme dans la pré-version. La validation physique de la lumière reste requise pour le M0 complet de cette pré-version ; elle ne conditionne pas le premier flash de phase 1.
- **Pilotage** : conserver les quatre phases du cadrage du 22:11. Les identifiants M0–M8 du MVP récupéré diffèrent des M0–M7 de la fiche racine ; ils ne constituent pas une nouvelle roadmap active.
- **Périmètre** : la frugalité et le fonctionnement local sont cohérents avec Astropède. Le transfert à une seconde espèce, le positionnement commercial et les outils MCP/LangFuse décrits dans la pré-version restent des pistes documentées, pas des fonctionnalités ajoutées à cette récupération.
- **Portabilité** : les lanceurs Python utilisent désormais `python -m scripts.…`, pour charger le package du dossier courant. Pytest exclut `tempo/`. Aucun changement de logique métier n’est introduit.

## Ce que les preuves établissent

La pré-version annonce 17 tests, deux builds et une simulation réussis. Les tests ont été réexécutés ici avant et après copie ; les deux profils firmware ont été recompilés avec les placeholders réseau de l’exemple public, sans flash. La simulation complète n’a pas été rejouée : le socket Docker est inaccessible dans cette session. Aucun rapport source n’a été retrouvé dans `tempo/data/reports/`.

Le résultat des vérifications de cette récupération est consigné dans [ELN](ELN.md). Les tests utilisent l’environnement Python 3.14.7 de `tempo/.venv`, avec dépendances déjà installées. Le package importé est bien le `backend/` actif. Le support Python 3.9 déclaré dans le packaging n’a pas été exécuté.

## Limites repérées avant exploitation

Cette lecture vise la récupération, pas un audit exhaustif.

| Limite observée | Conséquence / suite |
|---|---|
| `uploadImage()` fait un POST synchrone ; `stopCompletedPumpPulse()` s’exécute dans `loop()` | un appel bloquant peut prolonger la pompe au-delà de `duration_ms` ; corriger et tester avant actionnement |
| le simulateur ne reproduit ni le bail lumineux de cinq minutes ni l’ordonnancement embarqué | un succès simulé ne prouve pas le mode sûr physique ni les limites temporelles du firmware |
| `_publish_rejection()` suppose un objet JSON après une erreur Pydantic | ajouter les cas JSON non objet pour éviter un crash du callback du simulateur |
| `_build_report()` n’exige l’absence de reset que dans le gate d’endurance | ne pas traiter les rapports partiels comme une qualification de stabilité |
| `sensors_ready = true` décrit l’ADC configuré, pas la présence des capteurs | qualifier chaque capteur et le multiplexage par une observation physique |
| le contrôleur de montage démarre le backend avec les valeurs MQTT par défaut | vérifier la propagation de `--mqtt-host` / `--mqtt-port` avant usage sur un port personnalisé |
| aucun Safety Guard de culture ni calibration n’est implémenté | les commandes M0 sont du commissionnement opérateur ; elles n’autorisent aucune culture autonome |

Le multiplexage analogique et l’inventaire sont des choix hérités, sans nouvelle validation électrique. Ne pas les présenter comme un câblage déjà qualifié ni comme une recommandation d’achat vérifiée.
