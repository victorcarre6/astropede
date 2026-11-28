# Reprendre Astropède

**Point de reprise au 28:11 (2026).** Premier flash réussi sur carte seule : profil **`esp32-s3-cam-usb-bench`**, sans réseau ni commande d’actionnement. Après RESET physique seul, **23 trames série passent tous les contrôles** : Flash 16 Mo, PSRAM disponible cohérente avec 8 Mo, caméra initialisée, JPEG de 7 262 à 10 189 octets, broches pompe/lumière lues LOW, uptime croissant sur 22 s. Rapport : `data/reports/usb-bench-20261128.json`. La sauvegarde complète du firmware précédent est conservée localement dans `data/firmware/` (privé, ignoré, restauration non testée). Dernier port : `/dev/cu.usbmodem11401` ; toujours le réénumérer avant accès. L’installation `.venv`/`.platformio` est autonome, les 17 tests et les trois builds passent. **Phase 1 encore ouverte** : référence physique de carte, tensions des sorties au boot/reset, qualité visuelle et capteurs à qualifier.

**Historique de récupération au 23:11 (2026).** Phase 1 ouverte. Le socle M0 a été récupéré depuis `tempo/` : backend FastAPI/MQTT/SQLite/JPEG, firmware Arduino/PlatformIO, simulateur, vérificateur et tests. **Contrôles de récupération antérieurs : 17 tests avaient passé** sur le code actif avec Python 3.14.7 et **les deux profils firmware avaient compilé** avec les placeholders réseau. Ces contrôles ne sont pas réexécutés par la mise à jour documentaire NAS. Simulation complète non rejouée : accès Docker refusé. Le détail des contrôles est dans [ELN](ELN.md) et [RECUPERATION](RECUPERATION.md).

1. Garder la carte seule sur USB, sans actionneur. Confirmer sa référence/révision et mesurer les sorties pompe/lumière au boot et au reset avec l’humain ; les lectures LOW du firmware ne remplacent pas un contrôle électrique.
2. Reprendre la console avec le [profil USB](../../backend/esp/README.md#premier-diagnostic-sur-usb). Après un flash depuis BOOT manuel, le reset automatique peut laisser la carte en téléchargement : RESET seul a été nécessaire ici ; rouvrir ensuite la console si l’USB se réénumère.
3. Qualifier ensuite la qualité de l’image et les capteurs un par un, hors tension pour les branchements. Préparer la configuration réseau avant le chemin MQTT/HTTP. Corriger/tester les appels bloquants du firmware réseau avant tout essai actif de pompe ; rejouer la simulation sur broker isolé.
```bash
# environnement local vérifié
make test
make firmware-build-usb-bench
```

Le macOS observé est **26.5.1, arm64**. L’environnement source historique contient Python **3.14.7** et PlatformIO **6.1.19** ; l’environnement actif `.venv` utilise Python **3.14.7** et PlatformIO **6.2.0**. Le dépôt Git a été initialisé par l’humain le **28:11** ; `.gitignore` et le nettoyage sont préparés pour le premier push, sans commande shell/Git, sans stage, commit ou push par l’agent. L’index standard `.git/index` est absent au contrôle. Aucun secret réseau n’est récupéré. Les documents techniques sont [HARDWARE](HARDWARE.md), [ARCHITECTURE](ARCHITECTURE.md) et [SCHEME](SCHEME.md) ; la roadmap active reste celle des quatre phases, les anciens jalons sont dans `legacy/`.

**Wikis actualisés le 28:11 :** socle M0 local et pages NAS [socle M0](/Volumes/nas/wiki_master/personnel/projets/astropede/socle-m0.md) / [Helios et banc](/Volumes/nas/wiki_master/personnel/projets/astropede/helios-et-banc.md) complétés avec installation autonome, premier flash et 23 trames valides. Journaux à jour, verrou NAS libéré. Les traces de récupération et d’échecs antérieurs sont conservées dans ELN.

Suivre les actions dans [AGENT-TODO.md](AGENT-TODO.md) et [HUMAN-TODO.md](HUMAN-TODO.md). Les [preuves de passage](ROADMAP.md) sont consultables dans le dépôt.
