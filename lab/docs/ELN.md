# Cahier de laboratoire

## 28:11 (2026) — Préparation du premier push, sans commande

- **Départ** : dépôt Git initialisé par l’humain. `.git/` présent et index standard `.git/index` absent ; aucune commande shell/Git exécutée et aucun stage, commit ou push réalisé. Inspections, éditions et suppressions effectuées par API filesystem uniquement ; `.git/` laissé intact.
- **Exclusions** : `.gitignore` couvre désormais tout `/data/` (dont Flash privée, binaires et rapports), `/tempo/`, environnements, builds PlatformIO/Python, métadonnées de packaging, configurations `.env*` et `secrets.h`. Les exemples `.env.example` et `secrets.example.h` restent candidats au suivi. Métadonnées macOS `.DS_Store` et `._*` exclues ; aucune donnée utile retirée.
- **Nettoyage** : 8 fichiers `.DS_Store` (53 280 octets) et 11 dossiers de cache Python/pytest supprimés hors des arbres Git, environnements, builds et pré-version. Finder peut recréer ses métadonnées, qui restent ignorées. Environnements, artefacts de compilation, source `tempo/` et sauvegarde Flash de 16 777 216 octets préservés.
- **Contrôles sans Git** : 24 cas de chemins (exclusions et exemples conservés) vérifiés par un contrôle filesystem des règles utilisées ; 58 fichiers candidats avant et après mise à jour du suivi. Aucun fichier candidat de plus de 1 Mo et aucun motif de clé privée/token à haute confiance détecté dans ces sources candidates. Cette inspection ciblée ne constitue pas un audit de secrets exhaustif ; aucun contenu de configuration privée ou de sauvegarde Flash lu pendant cette préparation. Les candidats ne sont pas une sortie Git : aucun contrôle natif Git exécuté, conformément à la demande.
- **Suivi et limites** : point de reprise et deux TODO actualisés ; anciennes traces sans Git conservées comme historique. Aucun code applicatif modifié, aucun test/build relancé. Aucun nouvel apport durable pour les wikis local/master ; cette préparation relève du suivi du dépôt. Le premier commit et le push restent à réaliser par l’humain ou dans une session qui les autorise.

## 28:11 (2026) — Installation autonome et premier flash du banc USB

- **Départ** : phase 1 ouverte, carte identifiée ESP32-S3/Flash 16 Mo/PSRAM intégrée 8 Mo ; actionneurs déconnectés selon confirmation humaine. Dossier sans Git ; source firmware de départ SHA256 `8d425e1a2b12d9fd07877edc8ceaf8015ea00de0af64942bafd3167987b51eb3`.
- **Installation** : premier `make install` refusé par la résolution DNS PyPI dans le bac à sable. Relance avec accès réseau autorisé : succès, environnement `.venv` créé sans copier celui de `tempo/`. Python 3.14.7 ; FastAPI 0.165.0, Pydantic 2.14.4, httpx 0.29.0, paho-mqtt 2.2.0, pytest 9.2.0 et PlatformIO 6.2.0. Imports `backend` et `scripts` dirigés vers le code actif. `.venv/bin/python -m pip check` : aucune dépendance cassée.
- **Tests** : `make test` : compileall réussi, **17 passed**, un avertissement tiers Starlette sur l’utilisation de httpx. Le support Python 3.9 déclaré reste non testé ; le TODO a été séparé de l’installation désormais vérifiée.
- **Changement** : profil `esp32-s3-cam-usb-bench`, USB CDC au boot, réutilisation de l’initialisation caméra/sorties ; JSON série périodique avec tailles mémoire, uptime, reset, JPEG et lectures LOW des broches. Aucune connexion Wi-Fi/MQTT ni handler de commande appelé dans ce profil. L’exemple public permet de compiler sans configuration réseau locale. Fonctionnement des deux profils réseau préservé ; leur risque temporel pompe reste à traiter avant actionnement.
- **Builds** : `make firmware-build-usb-bench` : échec de téléchargement PlatformIO dans le bac à sable, puis succès après autorisation réseau. Chaîne ESP32 installée dans `.platformio` du dossier actif : plateforme 6.12.0, Arduino-ESP32 2.0.17, esptool 4.9.0. `make firmware-build` : les deux profils réseau réussissent avec l’exemple public temporaire ; celui-ci est supprimé dans un `finally`. Le changement de sélection de profils a invalidé le cache du profil de banc ; recompilation réussie en 6,284 s, puis copie des artefacts hors cache.
- **Binaire de banc identifié** : 441024 octets, SHA256 `3ad4586676a1f09f86082fa5c3793dfffa41943de3db31030378e4e67d28abb3` ; source SHA256 `a3bb313aadbed8a434f36a27e1b102fff16d69430bb8e2272ba7f24d7dc73d51`. Binaire, ELF, bootloader, partitions et manifeste préservés dans `data/firmware/usb-bench-20261128/` (ignoré). `image_info` : checksum et validation hash valides. `nm -C` : fonctions connectWifi/connectMqtt et handlers de commande absents du binaire lié. Les builds réseau ne sont pas candidats à ce premier flash.
- **Préservation avant flash** : seconde séquence BOOT + RESET confirmée par l’humain, carte seule sur USB ; interface ROM `303a:1001`, `/dev/cu.usbmodem11401`. Sauvegarde complète 16 Mo lancée avec la commande ci-dessous, accès série autorisé. Le stub est temporairement chargé en RAM, aucune écriture Flash demandée pour cette sauvegarde. Le fichier local privé est ignoré et n’est ni inspecté textuellement ni copié dans un wiki.

```bash
.venv/bin/python .platformio/packages/tool-esptoolpy/esptool.py \
  --chip esp32s3 --port /dev/cu.usbmodem11401 --baud 460800 \
  --before no_reset --after no_reset read_flash 0 0x1000000 \
  data/firmware/pre-usb-bench-20261128.bin
```

- **Sauvegarde terminée** : sortie 0, 16 777 216 octets lus en 389,2 s ; fichier `data/firmware/pre-usb-bench-20261128.bin` de mode 0600, SHA256 `cd0f30ac9491da499eaf2167f07b5accf23cf6779c506110431aa766f346273e`. Taille et hash locaux vérifiés, restauration non testée. Aucun contenu brut conservé dans les documents.
- **Premier flash** : commande ci-dessous, cible explicite `/dev/cu.usbmodem11401`, sortie 0, **SUCCESS** en 12,719 s. Les quatre blocs écrits (bootloader, partitions, boot_app0 et application) passent la vérification de hash esptool. L’application est le binaire de banc identifié plus haut ; aucune configuration réseau réelle fournie.

```bash
PLATFORMIO_CORE_DIR="$PWD/.platformio" .venv/bin/platformio run \
  --project-dir backend/esp/firmware -e esp32-s3-cam-usb-bench \
  --target upload --upload-port /dev/cu.usbmodem11401
.venv/bin/python data/reports/usb-bench-20261128-check.py /dev/cu.usbmodem11401
```

- **Contrôle initial après flash** : le vérificateur série sur 22 s reçoit zéro trame JSON et échoue ; rapport conservé dans `data/reports/usb-bench-20261128-initial.json`. Ce résultat ne constitue pas un test négatif des mémoires/caméra. Une capture du boot ouverte sans commande montre `boot:0x0 (DOWNLOAD(USB/UART0))` et `waiting for download` après `USB_UART_CHIP_RESET` : la carte est restée en téléchargement après le reset automatique. RESET physique seul demandé à l’humain, console ouverte pour observer la suite. La phase 1 reste ouverte ; un état GPIO lu par logiciel ne remplace pas une mesure électrique.

- **RESET et vérification runtime** : l’humain confirme RESET seul. La console ouverte se déconnecte pendant la réénumération (`Device not configured`) ; elle est fermée, puis rouverte sur `/dev/cu.usbmodem11401`. Le même vérificateur série réussit ensuite (sortie 0), sans nouveau flash : **23 trames**, uptime de **364 à 22 004 ms**, Flash **16 777 216 octets**, PSRAM gérée **8 386 199 octets**, PSRAM libre **8 263 103 octets**, caméra prête et JPEG de **7 262 à 10 189 octets** avec marqueurs valides. Les deux broches sont lues LOW sur toutes les trames, uptime strictement croissant ; code de raison de reset rapporté : 0, sans interprétation supplémentaire.
- **Preuves conservées** : `data/reports/usb-bench-20261128.json` (résultat valide et trames), `usb-bench-20261128-initial.json` (échec initial sans trame), `usb-bench-20261128-boot-log.txt` (attente de téléchargement), `usb-bench-20261128-check.py` (auto-contrôle par assertions), manifeste et binaires identifiés sous `data/firmware/usb-bench-20261128/`. Le contrôle compare le SHA256 du binaire compilé au manifeste et exige au moins 10 trames, tailles mémoire compatibles, caméra/JPEG, lectures LOW et uptime croissant. La sauvegarde privée du programme précédent n’a pas été restaurée pour test.
- **Limites et reprise** : le premier firmware de banc et la télémétrie série sont vérifiés. Aucun actionnement, réseau ou capteur externe qualifié ; aucun test exhaustif de RAM, décodage/inspection visuelle des JPEG ou mesure électrique des sorties. La phase 1 reste ouverte pour confirmation de la carte, observations électriques au boot/reset et répétition du chemin de reprise. Le correctif des appels bloquants du firmware réseau reste obligatoire avant actionnement.

- **Clôture documentaire** : suivi, runbook, roadmap (phase 1 laissée ouverte), README et documentation technique actualisés. Wiki local M0 et son journal mis à jour ; pages NAS `helios-et-banc.md` et `socle-m0.md` et journaux personnel/racine fusionnés après relecture sous verrou, via temporaires du même dossier et renommage atomique. Sources/liens/index vérifiés et verrou libéré. Contrôle final : 75 liens locaux existants, sources wiki, cohérence manifeste/source/rapport et absence du fichier réseau temporaire vérifiés. Aucun autre test ou build relancé après les vérifications déjà réussies ; les changements finaux portent sur la documentation.

## 28:11 (2026) — Première détection série USB

- **Départ** : phase 1 ouverte, dossier sans Git à la racine. `sw_vers` et `uname -m` : macOS 26.5.1 (25F80), arm64. L’humain confirme que la carte est seule sur USB, sans actionneur raccordé.
- **Énumération** : `ls -l /dev/cu.usbmodem1234561`, `ioreg -r -c IOSerialBSDClient -l` et `tempo/.venv/bin/python` avec `serial.tools.list_ports.comports()` confirment le port, fabricant Espressif Systems, produit Espressif Device, VID:PID `303a:4001`. Le numéro série USB et l’adresse MAC ne sont pas conservés. Aucun processus utilisateur du port observé avec `lsof` ; ce contrôle ne prouve pas à lui seul l’ouverture du périphérique.
- **Outillage** : Python fourni dans `tempo/.venv` ; esptool 4.9.0 disponible via `tempo/.platformio/packages/tool-esptoolpy/esptool.py`, aide consultée. Aucune installation. `system_profiler SPUSBDataType -detailLevel mini` ne renvoie pas de détail USB ; l’essai complémentaire `ioreg -a -p IOUSB` échoue (`can't open file`). L’énumération PySerial donne néanmoins l’identité USB ci-dessus.
- **Diagnostic ROM** : première ouverture du port refusée dans le bac à sable (`Operation not permitted`). Relance avec accès autorisé au périphérique : commande ci-dessous, sortie 2, `Failed to connect to Espressif device: Invalid head of packet (0x1B)`. Le nom et l’USB ID n’identifient pas à eux seuls le modèle exact ni le firmware. L’échec ne prouve ni un câble défectueux ni une carte défectueuse.

```bash
tempo/.venv/bin/python tempo/.platformio/packages/tool-esptoolpy/esptool.py \
  --port /dev/cu.usbmodem1234561 --baud 115200 \
  --before default_reset --after hard_reset --no-stub --connect-attempts 2 flash_id
```

- **Reprise manuelle réussie** : l’humain effectue et confirme BOOT + RESET, carte seule sur USB. Nouvelle énumération : `USB JTAG/serial debug unit`, Espressif, VID:PID `303a:1001`, `/dev/cu.usbmodem11401`. Seconde commande ci-dessous, accès au périphérique autorisé, sortie **0** : ESP32-S3 QFN56 révision v0.2, PSRAM intégrée **8 MB (AP_3v3)** annoncée par esptool, quartz **40 MHz**, Flash **16 MB**, fabricant SPI `68`, device `4018`, Flash quad à **3,3 V** selon eFuse. Ces caractéristiques sont cohérentes avec la cible N16R8 ; elles ne prouvent ni la marque/révision de carte ni le bon fonctionnement de chaque mémoire.

```bash
tempo/.venv/bin/python tempo/.platformio/packages/tool-esptoolpy/esptool.py \
  --port /dev/cu.usbmodem11401 --baud 115200 \
  --before no_reset --after hard_reset --no-stub --connect-attempts 2 flash_id
```

- **État après diagnostic** : `Hard resetting via RTS pin` annoncé par esptool ; l’énumération suivante retrouve `/dev/cu.usbmodem11401`, VID:PID `303a:1001`. Le démarrage du firmware installé n’a pas été vérifié. Le nom du port peut changer selon l’état USB et le branchement : ne pas coder en dur un port supposé stable.
- **Portée** : synchronisation ROM et lecture d’identifiant Flash réussies, avec réinitialisation demandée ; aucune commande d’écriture/effacement Flash, aucun stub chargé, aucun actionnement et aucun test/build relancé. PSRAM identifiée par les caractéristiques du chip, sans test de mémoire. Firmware installé, caméra, télémétrie et sorties sûres non qualifiés.
- **Reprise** : phase 1 ouverte. Qualifier l’installation et préparer un premier firmware identifié avant flash/capture série/télémétrie en état sûr, cible et port explicitement sélectionnés. Les actionneurs restent déconnectés ; les appels bloquants doivent être traités avant actionnement. Point de reprise et deux TODO actualisés ; confirmation BOOT/RESET cochée. Référence de procédure : https://docs.espressif.com/projects/esptool/en/latest/esp32s3/advanced-topics/boot-mode-selection.html. Les identifiants MAC et numéro de série ne sont pas copiés dans les documents.

- **Wikis et contrôle final** : page locale `composants/socle-m0.md` et son journal actualisés ; page master `personnel/projets/astropede/helios-et-banc.md` et journaux personnel/racine fusionnés sous verrou, relus après écriture atomique ; verrou libéré. Sources, liens, notes et présence dans l’index contrôlés. Deux pages `draft` et 13 sources existantes vérifiées ; aucun identifiant MAC copié dans les documents.

## 23:11 (2026) — Application du prompt de réconciliation NAS

- **Départ** : état local issu de la récupération PlantAI du 23:11, sans révision Git disponible à la racine (`git status --short` et `git rev-parse HEAD` : pas de dépôt Git). Lecture de `prompt_tempo.md`, des consignes et des skills `wiki-master`, `project-wiki` et `ponytail`, du suivi, du wiki local, du bilan et des documents de cadrage/techniques nécessaires.
- **Accès** : `df -P /Volumes/nas` et `mount` confirment le montage NFS réel ; aucune modification du montage ou de ses permissions. `mkdir /Volumes/nas/wiki_master/.write-lock` réussit dans cette session. Pages, index et journaux visés relus après acquisition ; les anciens refus d’écriture restent dans les entrées précédentes.
- **Fusion NAS** : création de `personnel/projets/astropede/socle-m0.md` ; mises à jour de `phases.md`, `helios-et-banc.md`, `boucles-de-developpement.md`, de l’index Astropède, de `personnel/projets/index.md`, de `personnel/log.md` et de `log.md`. Base Arduino à carte unique, sources locales actuelles, interfaces, limites des preuves et reprise consignées. Critères des quatre phases préservés ; M0–M7 et M0–M8 restent distincts. Pages conservées en `draft`.
- **Contrôles effectués** : script documentaire ad hoc via `python3` ; vérification de 31 liens ou sources des pages Astropède, métadonnées et notes de source contrôlées. Écritures par fichiers temporaires dans chaque dossier NAS puis renommage atomique ; les 8 fichiers ont été relus à l’identique du contenu prévu. Contrôle de préservation des journaux antérieurs. Verrou acquis par cette session libéré avec `rmdir()` dans un bloc `finally` ; aucun temporaire laissé par cette fusion.
- **Suivi local** : ajout d’un renvoi NAS dans la page wiki M0, métadonnées et journal local actualisés ; mise à jour de `QUICK_CATCH.md` et des deux TODO. Item humain NAS coché seulement après la fusion vérifiée. Les autres actions restent ouvertes. Contrôle documentaire final via `python3` : 6 pages `draft`, 29 sources et 40 liens valides ; dates et notes cohérentes, 4 actions humaines et 5 actions agent ouvertes préservées, verrou absent et aucun temporaire dans le dossier Astropède NAS. Relecture sans nouvelle modification des wikis.
- **Portée** : mise à jour documentaire uniquement. Les 17 tests sous Python 3.14.7 et les deux compilations sont des résultats antérieurs de récupération, sans réexécution ici. Simulation complète sans rapport source et non rejouée ; aucun flash, actionnement ni service démarré. Installation propre, Python 3.9 et qualification physique restent à vérifier ; le risque d’arrêt pompe retardé reste à corriger/tester avant actionnement.
- **Reprise** : phase 1 ouverte. Confirmer carte, modules et port USB avec l’humain, reprendre flash/capture série/télémétrie avec actionneurs déconnectés selon `RUNBOOK.md`. La tâche documentaire NAS est achevée ; aucun nouvel engagement de périmètre ni modification de code.

## 23:11 (2026) — Prompt pour la session de mise à jour NAS

- À la demande de l’utilisateur, créé [prompt_tempo.md](prompt_tempo.md) dans `lab/docs/` (`laab/docs` interprété comme une faute de frappe).
- Le prompt définit les sources locales et les pages Astropède du master, les apports à réconcilier, les preuves antérieures et leurs limites, le verrou exclusif, les vérifications documentaires et la clôture du suivi.
- Aucune exécution de la tâche future, aucune modification du code ou des wikis. L’item humain NAS reste ouvert jusqu’à une écriture réellement vérifiée dans la prochaine session.

## 23:11 (2026) — Nouvelle vérification du wiki NAS

- À la suite de la reconnexion annoncée, contrôle par `mount` : partage NFS réellement monté sur `/Volumes/nas`. Index et pages Astropède du master accessibles en lecture ; ils ne contiennent pas encore le socle M0 récupéré.
- Le verrou `.write-lock` est absent. Tentative de création exclusive avec `mkdir /Volumes/nas/wiki_master/.write-lock` → **Operation not permitted**, code 1. Aucun verrou acquis et aucune page NAS modifiée. La connexion est disponible, mais l’écriture reste refusée dans cette session ; ne pas confondre ces deux états.
- Le wiki local contient déjà les connaissances à reprendre ; aucun nouvel apport durable ni fichier d’export en attente n’est créé. La reprise exige un contexte autorisé à écrire dans le master, puis acquisition du verrou et relecture des pages avant fusion.

## 23:11 (2026) — Récupération de la pré-version PlantAI

- **Départ** : dossier Astropède documentaire sans Git à la racine ; pré-version fournie dans `tempo/` (et non `~/tempo`). Le code source est préservé ; caches, environnements, données et secrets ne sont pas repris dans les sources actives. Aucun rapport historique n’est présent dans `tempo/data/reports/`.
- **Récupération** : 37 fichiers actifs repris (backend, firmware, scripts, tests, packaging, configuration publique, contrôleur de montage, hardware/architecture/schéma) ; quatre documents sources archivés dans `lab/docs/legacy/`. Ajout de `README.md` et `RECUPERATION.md`. Les 22 fichiers Python et le firmware/configuration sont identiques à la source ; seuls les lanceurs et l’exclusion pytest ont été adaptés pour charger les modules actifs sans explorer `tempo/`.
- **Environnement observé** : hôte `Mac-mini-de-Victor.local`, macOS 26.5.1 (25F80), arm64. Python 3.14.7, pytest 9.1.1, FastAPI 0.141.1, Pydantic 2.13.5, httpx 0.28.1, paho-mqtt 2.1.0 et PlatformIO 6.1.19 dans l’environnement de la pré-version. `uv` et Mosquitto natif non trouvés. `/dev/cu.*` ne liste que Bluetooth et debug-console : pas de cible de flash identifiée.
- **Tests avant copie** : depuis `tempo/`, `.venv/bin/python -m pytest -q -p no:cacheprovider` → **17 passed**, un avertissement de dépréciation Starlette/AnyIO ; avertissement de rehash pyenv non inscriptible, sans échec des tests.
- **Tests du code actif** : `make test PYTHON=tempo/.venv/bin/python` → compileall réussi et **17 passed** ; même avertissement tiers. Contrôle des imports : `backend.__file__` et `scripts.__file__` pointent vers les dossiers actifs à la racine.
- **Lanceurs/configuration** : `bash -n lab/scripts/mount_check.sh`, aide des deux CLI via `tempo/.venv/bin/python -m scripts.… --help`, `make -n simulator verify-sim firmware-build` et `docker compose config --quiet` → succès.
- **Documentation** : 85 liens locaux contrôlés hors archives sources ; liens et sources de la page wiki valides, statut `draft`. Les liens NAS sont laissés distincts des liens internes au bundle.
- **Compilation firmware** : premier essai refusé par un `HTTPClientError` lors du téléchargement ArduinoJson. Après réutilisation locale des bibliothèques déjà présentes dans `tempo/backend/esp/firmware/.pio/libdeps/`, exécution réussie de la commande ci-dessous, avec `secrets.h` temporaire contenant uniquement l’exemple public, supprimé ensuite. Les bibliothèques/builds générés restent ignorés. Deux profils **SUCCESS**, durée PlatformIO totale **13,930 s**. Aucun flash.

```bash
PLATFORMIO_CORE_DIR="$PWD/tempo/.platformio" PLATFORMIO_SETTING_ENABLE_TELEMETRY=no \
  tempo/.venv/bin/python -m platformio run --project-dir backend/esp/firmware \
  -e esp32-s3-cam -e esp32-s3-cam-verify
```

- **Artefacts de compilation** : `backend/esp/firmware/.pio/build/<profil>/firmware.bin`, chacun 981184 octets. SHA256 normal : `7a45c55206eaff0cbe1a59bb49ce76faa062539e850af5c73665827dbeac71b5` ; vérification : `32adbb959170595bb9df55cdfbbbb6f21a9364ae817a5cb21783d43e6f092b85`. Ces binaires utilisent les placeholders réseau, pas une configuration exploitable sur carte. Aucun `secrets.h` n’est conservé.
- **Limite d’environnement** : `docker info --format '{{.ServerVersion}}'` → accès au socket Docker refusé (`operation not permitted`). Pas de démarrage de broker/API, pas de simulation complète rejouée. La configuration Compose est valide ; cela ne prouve pas le runtime.
- **Limites héritées** : POST JPEG bloquant pouvant retarder l’arrêt pompe ; simulateur incomplet pour le bail lumineux/JSON non objet ; critères de reset partiels du vérificateur ; options MQTT du contrôleur à propager au backend. Consignées dans `RECUPERATION.md` et `AGENT-TODO.md`, sans élargir cette récupération en refonte du code.
- **Reprise** : confirmer carte, modules et port avec l’humain ; reprendre le flash et la télémétrie sans actionneur. Corriger les délais firmware avant essai actif. La roadmap en quatre phases reste active, aucune phase validée par la copie ou la compilation. Installation propre et compatibilité Python 3.9 restent à vérifier.
- **Wikis** : wiki local complété sur le socle M0 et les limites des preuves. NAS monté en NFS et pages Astropède consultées ; master non modifié, car l’écriture NAS est hors des racines autorisées de cette session. Aucun export en attente n’est créé.

## 23:11 (2026) — Initialisation du dépôt agentique

- Créé les consignes communes dans [AGENTS.md](../../AGENTS.md) et leur import dans [CLAUDE.md](../../CLAUDE.md).
- Retenu un [runbook local](RUNBOOK.md) pour les deux agents. La reprise et les critères de passage sont disponibles dans le dépôt en l’absence du NAS.
- Le dossier visible sur Nyx contient la documentation de projet. La première session Helios doit identifier l’environnement, la carte, les commandes et les contrôles effectivement utilisables.

## 22:11 (2026) — Cadrage sur Nyx

- Relu la fiche PlantAI et le parc documenté sur le NAS. Helios hébergera tout le développement, dès le premier flash.
- Retenu quatre phases. La phase 2 combine simulation et banc réel sans plante, avec vision, RAG et LLM vérifiés sur données de test. La phase 3 autorise le déploiement automatique dans un protocole approuvé.
- Documenté les critères de passage et la reprise dans le [wiki Astropède](/mnt/nas/wiki_master/personnel/projets/astropede/index.md). Le banc et l’outillage Helios restent à qualifier.
