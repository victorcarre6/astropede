# Astropède

Astropède vise un cycle de culture autonome et traçable d’*Arabidopsis thaliana*. Les agents de code développent et testent le système sur **Helios**. En exploitation, le LLM de culture propose des actions structurées. Un validateur déterministe autorise les commandes et le firmware dispose d’un mode sûr.

Le dispositif cible une plante en substrat, avec irrigation et éclairage, et tient un mode sûr en cas de perte de communication. La réussite se mesure sur un cycle de culture complet. Pour chaque décision, le journal doit relier les mesures, l’état estimé, les références RAG quand utilisées, la proposition, la validation, l’action physique et l’observation qui suit.

**Base technique reprise le 23:11 (2026).** La pré-version `tempo/` fournit un socle M0 : une GOOUUU ESP32-S3-CAM N16R8 pour capteurs, caméra et pompe, un firmware Arduino/PlatformIO et un backend Python/FastAPI, MQTT, SQLite et JPEG. Le montage initial diffère l’éclairage piloté. La carte et le montage restent à confirmer physiquement ; la récupération ne valide aucune phase. Le fonctionnement reste local et le coût matériel doit être documenté.

Les [critères de passage](ROADMAP.md) et le [runbook Helios](RUNBOOK.md) permettent la reprise locale. Les choix techniques repris sont dans [HARDWARE](HARDWARE.md), [ARCHITECTURE](ARCHITECTURE.md) et [SCHEME](SCHEME.md), avec leur provenance et leurs limites dans [RECUPERATION](RECUPERATION.md). Le [wiki Astropède](/Volumes/nas/wiki_master/personnel/projets/astropede/index.md) conserve les décisions de cadrage. La [fiche PlantAI historique](../../PROJECT.md) et les [documents de pré-version](legacy/PROJECT.md) restent des sources historiques ; leurs roadmaps ne remplacent pas les quatre phases actuelles.
