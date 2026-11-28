# Roadmap

Mise à jour le **28:11 (2026)**. Phase active **1**. Les critères de passage ci-dessous reprennent le [cadrage du NAS](/Volumes/nas/wiki_master/personnel/projets/astropede/phases.md). Le socle M0 de `tempo/` est récupéré ; les preuves physiques restent à produire. Les jalons de la pré-version sont conservés dans [legacy/MVP.md](legacy/MVP.md), sans remplacer ces quatre phases.

- [DONE] 22:11 — Cadrer le développement agentique et l’inscrire dans le wiki NAS.
- [DONE] 23:11 — Préparer le socle local Codex et Claude Code et le [runbook Helios](RUNBOOK.md).
- [DONE] 23:11 — Récupérer backend, firmware, simulateur, vérificateur, tests et documentation de la pré-version ; 17 tests passent après copie.
- [DONE] 28:11 — Installation autonome, 17 tests et trois builds ; premier flash du profil USB sans réseau, 23 trames valides avec caméra/JPEG et lectures GPIO LOW. Mesures électriques et confirmation physique restent requises.
- [TODO] 22:11 — Phase 1. Construire avec l’humain le squelette ESP32 sur Helios.
  - Point de départ. Profil USB de banc flashé et observé sur ESP32-S3 N16R8 ; confirmer la référence physique de carte et mesurer l’état sûr au démarrage et au reset. Corriger les opérations bloquantes avant tout essai actif de pompe.
  - Sortie attendue. Carte identifiée et flashée depuis Helios, démarrage et télémétrie minimale observés, état de sortie sûr au démarrage et au reset. Matériel, montage, procédure et trace de référence consignés.
- [TODO] 22:11 — Phase 2. Livrer une version prête pour la plante, prouvée en simulation, sur banc et sur jeux de test.
  - Sortie attendue. La simulation couvre le cas nominal, les mesures invalides ou périmées, les commandes hors limites et la perte puis la reprise du lien. Le banc ESP32 sans plante démontre flash USB, télémétrie, commandes et refus, mode sûr à la perte du lien et reprise. Automatiser flash et tests physiques quand le montage le permet. Sur jeux de test identifiés, la vision produit des métriques, le RAG fournit des références, et une proposition LLM rejouable traverse le validateur avec cas approuvé et refusé. Vérifier le fonctionnement déterministe avec LLM indisponible ou sortie invalide. Identifier révision, configuration et preuves.
- [TODO] 22:11 — Phase 3. Installer la plante et converger vers une configuration candidate sous protocole approuvé.
  - Sortie attendue. Montage étalonné, référence mesurée, candidat versionné évalué sur la plante, résultats comparés et retour à la dernière version validée documenté. Les déploiements automatiques respectent le protocole approuvé.
- [TODO] 22:11 — Phase 4. Exécuter et documenter la campagne en conditions réelles.
  - Sortie attendue. Cycle réalisé selon les critères et la durée du protocole. Bilan par version testée, avec mesures, décisions rejouables et incidents ou interventions consignés.
