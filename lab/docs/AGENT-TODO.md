# Actions agent

- [x] 28:11 — Préparer le premier push sans commande shell/Git : exclusions des données privées, configurations locales, environnements, builds et pré-version ; caches/métadonnées supprimés, exemples publics conservés, 24 cas de chemins contrôlés et inspection ciblée des sources candidates. Aucun stage, commit ou push.

- [x] 28:11 — Préparer le profil `esp32-s3-cam-usb-bench` : console USB CDC, caméra/JPEG et états logiciels des sorties, sans connexion réseau ni commande d’actionnement ; les trois profils compilent. Artefacts et manifeste sous `data/firmware/usb-bench-20261128/`.
- [x] 28:11 — Sauvegarder les 16 Mo de Flash, flasher le profil USB identifié puis vérifier 23 trames sur 22 s après RESET physique : tous les contrôles passent, mémoire/caméra/JPEG et lectures LOW ; rapport `data/reports/usb-bench-20261128.json`.

- [x] 28:11 — Identifier l’interface série USB : `/dev/cu.usbmodem1234561`, Espressif Device, VID:PID `303a:4001` ; carte seule sur USB confirmée. Tentative ROM sans écriture Flash : échec de synchronisation, modèle et mémoires non identifiés.
- [x] 28:11 — Après BOOT + RESET manuel, réénumérer le port et exécuter `flash_id` sans stub ni écriture Flash : ESP32-S3 QFN56 révision 0.2, Flash 16 Mo, PSRAM intégrée 8 Mo annoncée par esptool. Dernier port observé `/dev/cu.usbmodem11401` ; modèle mémoire cohérent avec N16R8, tests mémoire et firmware restant à qualifier.

- [x] 23:11 — Appliquer [prompt_tempo.md](prompt_tempo.md) : socle M0 intégré au wiki master, pages de cadrage/reprise réconciliées, index/journaux et suivi local mis à jour ; contrôles documentaires effectués, verrou libéré. Aucun test, build ni essai matériel relancé.

- [x] 22:11 — Consigner les quatre phases et les arbitrages de distillation dans le wiki NAS.
- [x] 23:11 — Préparer les consignes communes, la reprise et le runbook autonome du dépôt.
- [x] 23:11 — Examiner la pré-version fournie dans `tempo/`, récupérer le socle M0 et sa documentation utile, préserver les sources et réexécuter les 17 tests sur le code actif.
- [x] 23:11 — Recompiler les profils `esp32-s3-cam` et `esp32-s3-cam-verify` avec les dépendances disponibles et la configuration réseau d’exemple ; deux succès, aucun flash, exemple temporaire supprimé.
- [x] 23:11 — Revérifier le wiki NAS après reconnexion : montage NFS et lecture confirmés, mais création du verrou d’écriture refusée (`Operation not permitted`) ; aucune mise à jour du master effectuée.
- [x] 23:11 — Préparer [prompt_tempo.md](prompt_tempo.md) pour la mise à jour documentaire du wiki NAS dans une session disposant de l’accès en écriture ; tâche non exécutée ici.
- [x] 28:11 — Vérifier l’installation propre avec `make install` dans `.venv` sous Python 3.14.7 ; imports du code actif, `make test` : 17 passed, un avertissement tiers ; `pip check` : aucune dépendance cassée.
- [ ] 28:11 — Vérifier Python 3.9 avant de confirmer la compatibilité minimale déclarée ; l’installation propre du 28:11 n’a été testée que sous Python 3.14.7.
- [ ] 23:11 — Corriger et tester l’ordonnancement firmware avant actionnement : le POST JPEG synchrone et les autres appels bloquants peuvent retarder l’arrêt de la pompe, qui dépend de `loop()`.
- [ ] 23:11 — Compléter les régressions héritées : simulateur recevant un JSON non objet et bail lumineux absent ; gating des resets du vérificateur ; propagation des options MQTT au backend dans `mount_check.sh`. Voir [RECUPERATION](RECUPERATION.md).
- [ ] 23:11 — Rejouer le scénario simulé de bout en bout sur un broker isolé et conserver un rapport ; l’accès au socket Docker a été refusé dans cette session. La pré-version annonce un succès sans rapport source disponible.
- [ ] 22:11 — Sur Helios, confirmer la carte et le montage hérités, identifier le port USB, vérifier flash/capture série/télémétrie du firmware existant en état sûr et consigner la trace de référence. Aucun flash pendant la récupération ; le 28:11, premier flash et télémétrie série du profil USB vérifiés. Référence physique, mesure électrique des sorties et répétition complète de la procédure restent à qualifier.
