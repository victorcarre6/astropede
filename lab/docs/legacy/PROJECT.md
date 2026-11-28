# PlantAI — Projet

Système expérimental de culture autonome d'*Arabidopsis thaliana* piloté par un LLM local.

> Dernière mise à jour : **03:09**

---

## Finalité

PlantAI est un **démonstrateur de faisabilité frugal** destiné en priorité aux startups et laboratoires agrochimiques. Il doit montrer qu'un assemblage matériel accessible et une IA locale peuvent former une boucle autonome, sûre et traçable de monitoring et de contrôle de croissance.

La valeur démontrée porte sur le **système** : acquisition continue, métriques biologiques, interprétation contextualisée par un RAG scientifique, décisions structurées, validation déterministe, commande de l'irrigation et de l'éclairage, puis mesure de la réponse biologique.

Le premier essai ne vise ni une conclusion agronomique statistiquement généralisable ni une validation réglementaire.

---

## Périmètre

| Axe | V1 — démonstrateur *Arabidopsis* | V2 — transfert |
|---|---|---|
| Organisme | 1 *Arabidopsis thaliana* sur substrat | seconde espèce démonstratrice, puis multi-plantes ; hydroponie possible |
| Finalité | preuve de faisabilité frugale du monitoring et du contrôle de croissance par IA | preuve de transférabilité à une autre plante |
| Public cible | startups et laboratoires agrochimiques | partenaires pilotes et cas d'usage appliqués |
| Contrôlé | irrigation et éclairage | mêmes fonctions, paramètres adaptés |
| Observé non contrôlé | température et humidité de l'air, CO₂ | contrôle actif de la température et de l'humidité possible |
| Vision | feuilles et rosette, 1 image/jour | caméra racines dédiée possible |
| IA | Ling-3.0-tiny local + RAG + LangGraph | VLM multimodal et apprentissage par renforcement possibles |
| Données | SQLite + `sqlite-vec` + filesystem local | même architecture |
| Interface | dernière photo et courbes de métriques | dashboard complet |

### Hors V1

Seconde espèce · caméra racines · pot transparent · contrôle actif température/humidité · injection CO₂ · hydroponie · multi-plantes · VLM · apprentissage par renforcement.

---

## Trajectoire expérimentale

1. **Premier essai — *Arabidopsis thaliana*.** Valider le fonctionnement de bout en bout sur un organisme compact, bien documenté et compatible avec la vision de rosette du MVP.
2. **Deuxième essai — autre plante.** Démontrer la transférabilité vers une espèce plus directement évocatrice pour un cas d'usage agrochimique.

La seconde espèce sera choisie après le retour d'expérience sur *Arabidopsis*. Le transfert doit réutiliser la même architecture et le même hardware ; les adaptations portent principalement sur la configuration expérimentale, les seuils, le corpus RAG et les métriques biologiques.

---

## Critères de réussite

### V1

Un cycle de culture complet démontre qu'un système local peut monitorer une plante et piloter sa croissance par IA à coût minimal.

Chaque décision est **rejouable** :

```text
mesure → métriques → état estimé → documents RAG cités → raisonnement
        → action proposée → verdict du guard → action exécutée
        → observation post-action → évaluation
```

Le coût du démonstrateur est documenté dans une BOM et son fonctionnement ne dépend d'aucun service cloud.

### V2

Une expérience sur une seconde espèce réutilise la même architecture et le même hardware. Les adaptations de configuration, de RAG et de métriques sont documentées ; aucune nouvelle architecture spécifique à l'espèce n'est créée.

---

## Principes directeurs

- toute action est structurée et validée ;
- seul un **Safety Guard déterministe** autorise une action physique ;
- une défaillance IA ne met pas la plante en danger ;
- une perte réseau ou backend ramène le hardware à un état sûr ;
- les données brutes restent accessibles et archivées ;
- les décisions n'utilisent que des métriques calibrées ;
- les documents RAG utilisés sont traçables ;
- chaque action porte une observation attendue ;
- chaque expérience et chaque décision sont rejouables ;
- les traces agentiques sont reliées à une instance LangFuse locale ;
- le coût matériel et logiciel est minimisé et documenté ;
- aucun service cloud n'est requis pour exécuter l'expérience ;
- le passage à une seconde espèce valide la transférabilité du système ;
- les résultats constituent une preuve de faisabilité, pas une validation réglementaire.

---

## Boucle fonctionnelle

```text
PERCEPTION → ANALYSE → ÉTAT → RETRIEVAL → RÉFLEXION
          → PROPOSITION → VALIDATION → ACTION → OBSERVATION → ÉVALUATION
```

| Boucle | Intervalle initial | Rôle |
|---|---:|---|
| acquisition capteurs | 1 min | produire la télémétrie brute |
| contrôles de sûreté | 1 min | détecter seuils critiques et défaillances |
| agrégation métriques | 15 min | calculer statistiques et tendances |
| cycle agent | 2 h | interpréter l'état et proposer une action |
| capture et analyse quotidienne | 24 h | suivre morphologie, couleur et croissance |
| observation post-irrigation | +30 min | mesurer la réponse à l'action |

Ces valeurs sont les valeurs initiales du démonstrateur. Elles sont versionnées dans la configuration expérimentale et adaptées lors du transfert à une seconde espèce.

---

## Livrables

- un dispositif physique documenté et reproductible ;
- une BOM complète avec coût ;
- un firmware unique pour acquisition, caméra et actionneurs ;
- un backend local pour ingestion, métriques, vision, RAG et agent ;
- une base locale rejouable regroupant mesures, décisions et résultats ;
- un corpus scientifique traçable ;
- une interface présentant l'état, la dernière image et les courbes principales ;
- un rapport de l'essai *Arabidopsis*, puis du transfert à une seconde espèce.

---

## Documentation canonique

| Document | Contenu |
|---|---|
| [[PROJECT]] | finalité, périmètre et critères de réussite |
| [[HARDWARE]] | inventaire, BOM, branchements et validation physique |
| [[ARCHITECTURE]] | architecture logicielle, flux et contrats techniques |
| [[MVP]] | état courant, périmètre de livraison, roadmap et prochaines actions |

---

## Résumé machine-readable

```yaml
project:
  name: PlantAI
  status: m0_in_progress
  status_date: 2026-09-03
  type: low_cost_feasibility_demonstrator
  target_audience: [agrochemical_labs, agritech_startups]

experiment:
  phase_1: Arabidopsis_thaliana_end_to_end_demo
  phase_2: second_species_transfer_demo
  culture_medium: substrate

objectives:
  autonomous_lifecycle_control: true
  scientific_rag: true
  experiment_memory: true
  explainable_actions: true
  demonstrate_system_feasibility: true
  demonstrate_cross_species_transfer: true
  regulatory_validation: false

constraints:
  local_first: true
  cloud_required: false
  cost: minimized_and_documented
  decisions_replayable: true
  deterministic_safety_guard: true
```
