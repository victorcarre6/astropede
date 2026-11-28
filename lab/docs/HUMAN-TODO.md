# Actions humaines

- [x] 28:11 — Initialiser le dépôt Git : action annoncée par l’humain et présence de `.git/` confirmée ; l’agent prépare les fichiers sans exécuter de commande ni modifier les métadonnées Git.

- [x] 28:11 — Après le premier flash USB, effectuer RESET seul pour quitter le téléchargement ; manipulation confirmée et firmware de banc observé ensuite sur 23 trames.

- [x] 28:11 — Répéter BOOT + RESET pour le premier flash de diagnostic ; carte seule sur USB confirmée, port ROM réénuméré `/dev/cu.usbmodem11401`.

- [x] 28:11 — Séquence BOOT + RESET réalisée et confirmée, carte seule sur USB. L’interface passe de `303a:4001` à `303a:1001` et le diagnostic ROM réussit : ESP32-S3, Flash 16 Mo, PSRAM intégrée 8 Mo annoncée par esptool. Garder les actionneurs déconnectés pour la suite.

- [x] 23:11 — Pour intégrer le socle M0 au wiki master, lancer une session disposant du droit d’écriture sur `/Volumes/nas/wiki_master` avec [prompt_tempo.md](prompt_tempo.md). Après reconnexion, le NAS est monté et lisible, mais `mkdir /Volumes/nas/wiki_master/.write-lock` échoue avec `Operation not permitted`. L’autorisation de mise à jour est déjà donnée ; c’est l’accès effectif en écriture qui manque. Les apports sont dans `lab/docs/wiki/composants/socle-m0.md` et `RECUPERATION.md` ; aucune page NAS n’a été modifiée. **Résolu le 23:11 dans la présente session :** accès en écriture effectif, fusion NAS vérifiée, index/journaux actualisés et verrou libéré ; le refus décrit ci-dessus appartient à la session précédente.
- [ ] 28:11 — Phase 1. Confirmer la référence/révision physique de la carte et les labels de ses broches, puis mesurer au multimètre les sorties pompe (`GPIO21`) et lumière (`GPIO47`) par rapport à GND au démarrage et au reset, actionneurs toujours déconnectés. Le chip N16R8, le premier flash, la PSRAM disponible, la capture JPEG et les lectures GPIO LOW sont vérifiés par logiciel ; cela ne qualifie pas la tension réelle ou le câblage. Consigner l’observation selon [RUNBOOK](RUNBOOK.md).
- [ ] 23:11 — Confirmer l’inventaire et la disponibilité de l’étage pompe (MOSFET compatible 3,3 V, alimentation séparée, fusible et protections) avant tout essai physique ; les manques de [HARDWARE](HARDWARE.md) sont hérités et non revérifiés. Renseigner les secrets Wi-Fi/réseau localement dans `backend/esp/firmware/include/secrets.h`, jamais dans les documents.
- [ ] 23:11 — Pour rejouer la simulation de bout en bout, utiliser une session ayant accès au daemon Docker sur Helios ou exécuter les commandes de [README](../../README.md) localement après installation. L’accès au socket Docker est refusé dans la session de récupération. Isoler le broker de toute carte réelle ; conserver le rapport `data/reports/m0-simulated_protocol-*.json`.
- [ ] 22:11 — Phase 3. Installer la plante sur le montage qualifié et approuver le protocole d’essai et de déploiement automatique avant le premier déploiement sur plante.
