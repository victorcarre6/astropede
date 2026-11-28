# Décisions de conception

Mise à jour le **28:11 (2026)**.

Le [runbook](RUNBOOK.md) décrit les preuves, l’arrêt et la reprise pour les agents de code. La simulation couvre les régressions et scénarios de panne reproductibles. Le banc ESP32 fournit les observations physiques sur la version effectivement flashée. La phase 3 utilise les mesures de la plante pour adapter la configuration dans les limites d’un protocole approuvé.

Le 23:11, la pré-version `tempo/` a fourni une implémentation M0 plus avancée que la fiche initiale : carte GOOUUU ESP32-S3-CAM unique et Arduino/PlatformIO, plutôt que deux cartes et MicroPython. Réutiliser ce socle évite de reconstruire API, transport, stockage et outils de banc. Les [arbitrages et limites de récupération](RECUPERATION.md) distinguent les tests rejoués, les anciennes annonces et les preuves physiques absentes.

La [conception technique reprise](ARCHITECTURE.md) décrit le pipeline cible et le socle implémenté. La [roadmap](ROADMAP.md) conserve les quatre phases ; les anciennes roadmaps restent dans la [fiche initiale](../../PROJECT.md) et [legacy/MVP](legacy/MVP.md). Le [wiki NAS](/Volumes/nas/wiki_master/personnel/projets/astropede/index.md) conserve le cadrage antérieur à cette récupération.

Le 28:11, un profil de banc USB dédié réutilise l’initialisation matérielle du firmware tout en quittant `setup()` avant le démarrage réseau et en réservant `loop()` au diagnostic série. Il permet un premier flash sur carte seule, sans secrets ni réception de commande d’actionnement. Les lectures GPIO et la taille d’un JPEG constituent des observations logicielles : elles ne qualifient ni la tension des sorties, ni les capteurs externes, ni la qualité de l’image. Le firmware réseau et son risque d’arrêt pompe retardé restent un chantier distinct avant actionnement.
