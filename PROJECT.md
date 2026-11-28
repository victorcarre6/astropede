# PlantAI — Fiche projet

> **Fiche historique du projet Astropède.** Depuis le 23:11 (2026), l’objectif et le périmètre courants sont tenus dans [lab/docs/PROJECT.md](lab/docs/PROJECT.md), avec le [plan de développement](lab/docs/ROADMAP.md) et le [runbook Helios](lab/docs/RUNBOOK.md). Les jalons M0 à M7, l’architecture et les exemples ci-dessous restent la référence de conception initiale.

> **Pré-version récupérée le 23:11 (2026).** Le socle actif comporte désormais backend, firmware et tests. La configuration héritée utilise une carte GOOUUU ESP32-S3-CAM et Arduino/PlatformIO. Les mentions « rien démarré », MicroPython et deux ESP32 ci-dessous décrivent l’état historique ; consulter [le bilan de récupération](lab/docs/RECUPERATION.md) et [la documentation technique active](lab/docs/ARCHITECTURE.md).

Système expérimental de culture autonome d'*Arabidopsis thaliana* piloté par un LLM local. Capteurs → métriques calibrées → état de plante → RAG scientifique → décision structurée → garde-fou déterministe → actionneurs → observation de la réponse biologique.

>[!tldr] Thèse du projet
>Un LLM ne pilote **jamais** un actionneur. Il produit une *proposition structurée* qu'un validateur Python déterministe autorise ou rejette. Le système reste capable de maintenir la plante en vie même si le LLM est absent, incohérent ou hors service.

**Statut au 2026-09-01 : rien démarré.** Spécification papier ; le dépôt ne contient que ce document. Prochain pas → [[PROJECT#M0 — Communication hardware|§M0]].

**Machine de travail : le Mac mini.** Développement, backend, Ollama, SQLite et corpus RAG vivent tous sur cette machine ; les deux ESP32 sont les seuls éléments distants. Tous les chemins, commandes et vérifications de ce document s'entendent donc *sur le Mac mini*, sous macOS/Apple Silicon.

---

## Vue d'ensemble

| Axe | V1 (cible MVP) | V2 |
|---|---|---|
| Organisme | 1 *Arabidopsis thaliana*, substrat | multi-plantes, hydroponie possible |
| Contrôlé | irrigation (pompe), éclairage (LED) | idem |
| Observé non contrôlé | T° air, humidité air, CO₂ | contrôle CO₂ / T° / humidité |
| Vision | 1 ESP32-S3-CAM → feuilles/rosette, 1 image/jour | + caméra racines (pot de labo transparent) |
| IA | Ling-3.0-tiny via Ollama + RAG local + LangGraph | VLM multimodal, apprentissage par renforcement |
| Données | SQLite (+ sqlite-vec) + filesystem | idem |
| Dashboard | 1 vue : dernière photo + courbes de métriques | dashboard complet |

**Critère de réussite V1** : un cycle de culture complet dont **chaque** décision est rejouable — mesure, métriques dérivées, état estimé, documents RAG cités, raisonnement, action proposée, verdict du guard, action exécutée, observation post-action.

## Principes directeurs

Quatorze contraintes non négociables, en trois familles.

**Sûreté** — P1 le LLM ne touche jamais le hardware · P2 toute action est structurée et validée · P3 les règles de sécurité sont déterministes · P4 le système fonctionne sans LLM · P13 une défaillance IA ne met pas la plante en danger · P14 une perte réseau déclenche un mode hardware sûr.

**Données & traçabilité** — P5 les données brutes restent accessibles · P6 les décisions n'utilisent que des métriques calibrées · P7 les documents RAG utilisés sont traçables · P8 chaque action porte une observation attendue · P9 chaque expérience est rejouable.

**Découplage** — P10 hardware / IA / vision / RAG restent indépendants · P11 le LLM est derrière une abstraction · P12 la configuration expérimentale vit hors du code.

---

## Boucle fonctionnelle

```text
PERCEPTION → ANALYSE → ÉTAT → RETRIEVAL → RÉFLEXION
          → PROPOSITION → VALIDATION → ACTION → OBSERVATION → ÉVALUATION
```

Cette boucle n'est pas monolithique : elle se décompose en **temporalités indépendantes**, chacune avec son propre déclencheur.

| Boucle | Intervalle | Rôle |
|---|---|---|
| `sensor_acquisition` | 1 min | lecture capteurs → MQTT |
| `safety_checks` | 1 min | seuils critiques, capteurs invalides, actionneurs défaillants |
| `metric_aggregation` | 15 min | statistiques glissantes, pentes, dérivées |
| `agent_cycle` | 2 h | cycle IA complet (voir [[PROJECT#Agent LangGraph|§Agent]]) |
| `image_capture` | 24 h | prise de vue standardisée |
| `daily_analysis` | 24 h | bilan journalier, tendances de croissance |
| `post_irrigation_observation` | +30 min après action | mesure de la réponse à l'irrigation |

Évolution prévue : `cron` → scheduler événementiel, déclenché par `soil_moisture_critical`, `sensor_failure`, `unexpected_temperature`, `post_action_observation_due`, `camera_image_received`.

---

## Architecture

```text
                     ┌───────────────────────────────┐
                     │   MAC MINI (dev + runtime)    │
                     │                               │
                     │  FastAPI                      │
                     │   ├── telemetry service       │
                     │   ├── experiment service      │
                     │   ├── image service           │
                     │   └── action service          │
                     │                               │
                     │  SQLite (+ sqlite-vec)        │
                     │        ↓                      │
                     │  Metrics Engine → PlantState  │
                     │        ↓                      │
                     │  RAG → LangGraph → Ollama     │
                     │        ↓                      │
                     │  Safety Guard                 │
                     │        ↓                      │
                     │  Action Dispatcher            │
                     └───────┬───────────────┬───────┘
                           MQTT            HTTP
                    ┌────────▼──────┐ ┌─────▼──────────┐
                    │ ESP32 Control │ │ ESP32-S3-CAM   │
                    │ sensors       │ │ leaf image     │
                    │ pump · LED    │ │ acquisition    │
                    └───────────────┘ └────────────────┘
```

| Couche | Stack | Note |
|---|---|---|
| Firmware | ESP32 · MicroPython | ESP-IDF autorisé seulement si un composant est mal supporté |
| Communication | MQTT (Mosquitto) · HTTP | MQTT = télémétrie + commandes ; HTTP = upload images |
| Backend | Python · FastAPI · Pydantic | validation de schéma à toutes les frontières |
| Orchestration IA | LangGraph · `langchain.ChatOllama` | toute la logique agentique tourne sur le Mac mini |
| Vision | PlantCV · OpenCV · NumPy | image → métriques, jamais image → LLM |
| Données | SQLite · sqlite-vec · filesystem | métriques + vecteurs dans un seul store |
| Dashboard | TypeScript · React | consommateur pur de l'API, phase ultérieure |

Le microcontrôleur ne réalise **aucun** raisonnement IA. Ses responsabilités : acquisition capteurs, validation bas niveau, publication télémétrie, réception commandes, contrôle pompe et LED, watchdog, et un mode dégradé autonome en cas de perte réseau.

### [Ling-3.0-tiny](https://huggingface.co/inclusionAI/Ling-3.0-tiny)

Modèle déjà installé et prêt à l'emploi dans l'Ollama du Mac mini.

- **7,9 B paramètres totaux, 1,3 B activés par token** — MoE à 128 experts routés (8 routés + 1 partagé par token), architecture alternée KDA-MLA 3:1.
- **Contexte 256 K**, licence MIT, tool calling supporté (`--tool-call-parser ling3`).
- Validé par ses auteurs pour du déploiement local sur Apple Silicon et **Mac mini** — ~86-90 tok/s sur M4 Pro, soit exactement la cible de ce projet.

⚠️ **1,3 B de paramètres actifs par token** !
→ Capacité de raisonnement limitée : le modèle est un *interpréteur d'état*, pas un décideur souverain. D'où l'obligation absolue de sorties structurées et du guard déterministe en aval ([[PROJECT#Safety Guard|§Safety Guard]]).

>[!quote] Conséquence de conception
>Le choix d'un petit modèle n'est pas une limite subie mais un pari architectural : si le système tient avec 1,3 B actifs, c'est que l'intelligence réside dans le pipeline (métriques calibrées, RAG tracé, contraintes explicites) et non dans le modèle. Un modèle plus gros devient alors une amélioration, jamais une dépendance.

> Référencé par : [[PROJECT#Safety Guard|§Safety Guard]]

---

## Pipeline de données

### Télémétrie

Trois états successifs, jamais court-circuités.

| Étage | Exemple | Consommateur |
|---|---|---|
| **Brut** | `substrate_moisture_raw: 1834`, `device_id`, `timestamp` ISO-8601 | ingestion, archivage |
| **Calibré** | `substrate_moisture_pct: 34.2`, `air_temperature_c: 22.8`, `co2_ppm: 620` | Metrics Engine |
| **Métriques** | pentes, moyennes glissantes, intégrales | PlantState, agent |

⚠️ **Aucune valeur `raw` ne doit atteindre l'agent** !
→ Une lecture ADC non calibrée n'a pas d'unité physique ; l'interpréter revient à raisonner sur du bruit.

### Metrics Engine

```text
raw sensor data → calibrated values → rolling statistics → trends → métriques biologiques
```

```yaml
metrics:
  substrate_moisture_pct: 31.2
  substrate_moisture_slope_2h: -3.4
  temperature_mean_2h: 23.7
  humidity_mean_2h: 58.4
  co2_mean_2h: 630
  light_integral_24h: null
  time_since_last_irrigation_h: 17.3
  irrigation_24h_ml: 8
  plant_area_change_24h_pct: 5.8
```

Ces métriques sont l'unique matière première de [[PROJECT#PlantState|§PlantState]] : ce qui n'est pas ici n'existe pas pour l'agent.

Métriques à ajouter ensuite : VPD, DLI, vitesse de dessèchement du substrat, taux de croissance, réponse à l'arrosage, photopériode, exposition thermique cumulée, indicateurs de stress.

### Persistance

SQLite pour tout ce qui est structuré, filesystem pour les images, documents RAG et artefacts.

| Table | Contenu | Colonnes notables |
|---|---|---|
| `sensor_readings` | mesures unitaires | `raw_value`, `calibrated_value`, `unit`, `quality` |
| `metrics` | métriques agrégées | horodatées, fenêtre glissante |
| `images` · `vision_metrics` | photos + phénotypage dérivé | chemin fichier + métriques numériques |
| `plant_states` | états estimés | snapshot JSON complet |
| `agent_cycles` | un cycle IA complet | `plant_state_json`, `retrieved_context_json`, `hypothesis_json`, `proposal_json`, `guard_json`, `result_json`, `evaluation_json` |
| `rag_documents` · `rag_retrievals` | corpus + quels passages ont servi à quel cycle | traçabilité P7 |
| `hypotheses` | hypothèses émises | liées au cycle |
| `actions` · `action_results` | proposé vs exécuté | `guard_status`, `requested_by`, `executed` |
| `observations` | réponse mesurée post-action | delta attendu / observé |
| `events` | alertes, pannes, franchissements de seuil | source du futur scheduler événementiel |

> Référencé par : [[PROJECT#Traçabilité|§Traçabilité]]

---

## [Vision](https://plantcv.readthedocs.io/)

Le LLM ne reçoit **jamais** l'image. La caméra est un capteur comme un autre : elle produit des nombres.

```text
ESP32-S3-CAM → JPEG → preprocessing → segmentation plante/fond
             → PlantCV/OpenCV → métriques morphologiques + colorimétriques
             → comparaison temporelle → PlantState
```

```yaml
vision_metrics:
  rosette_area_px:      null
  rosette_area_mm2:     null
  rosette_diameter_mm:  null
  perimeter_mm:         null
  solidity:             null      # compacité de la rosette
  compactness:          null
  leaf_green_ratio:     null      # santé chlorophyllienne
  yellowing_index:      null      # sénescence / carence
  growth_rate_24h_pct:  null
```

Prise de vue **standardisée**, sinon les comparaisons temporelles sont sans valeur : caméra fixe, distance fixe, angle fixe, fond constant, éclairage photographique constant, marqueur géométrique de calibration dans le champ.

⚠️ **Sans marqueur de calibration, `rosette_area_mm2` est incalculable** !
→ Seul `rosette_area_px` reste disponible, et il dérive à la moindre variation mécanique.

---

## RAG

Apporter au raisonnement des connaissances externes **vérifiables** : biologie d'*Arabidopsis*, stades de développement, arrosage, substrat, lumière, photopériode, température, humidité, stress, phénotypage, protocoles expérimentaux.

### [sqlite-vec](https://github.com/asg017/sqlite-vec)

Stockage vectoriel comme extension de la base SQLite déjà prévue — un seul store pour métriques et corpus, aucune dépendance serveur.

| Composant | Choix | Justification |
|---|---|---|
| Index vectoriel | `sqlite-vec` (table virtuelle `vec0`) | pas de service à administrer, sauvegarde = copie d'un fichier |
| Embeddings | `nomic-embed-text-v2-moe` via Ollama (candidat, `ollama pull` à faire) | local, multilingue, cohérent avec le tout-local |
| Métadonnées | table `rag_documents` SQL classique, jointe par `id` | filtrage et traçabilité en SQL standard |

⚠️ **`sqlite-vec` est une extension chargeable** !
→ Le projet tournant sous macOS, le risque est concret : le Python système d'Apple est compilé **sans** `enable_load_extension`. Vérifier dès M5 avec `python3 -c "import sqlite3; sqlite3.connect(':memory:').enable_load_extension(True)"` ; en cas d'échec, passer par un Python Homebrew ou `uv`.

### Corpus et métadonnées

Sources prioritaires : TAIR, protocoles *Arabidopsis*, articles scientifiques, guides de culture institutionnels, publications de phénotypage.

```text
data/rag/
├── growth/              ├── temperature/     ├── phenotyping/
├── development_stages/  ├── humidity/        └── protocols/
├── irrigation/          ├── stress/
└── lighting/
```

Chaque document porte obligatoirement : `id`, `title`, `authors`, `year`, `source`, `url`, `doi`, `topic`, `document_type`, `confidence`.

### Retrieval guidé par l'état

Les requêtes ne sont pas écrites à la main : elles sont **dérivées du PlantState courant**.

```text
PlantState: soil_drying=high · growth_stage=rosette · temperature=normal
  → "Arabidopsis rosette water requirements substrate"
  → "Arabidopsis drought response vegetative stage"
```

### Deux mémoires distinctes

| Mémoire | Contenu | Accès |
|---|---|---|
| **Knowledge** | publications, protocoles, guides — savoir général sur l'espèce | RAG vectoriel |
| **Experimental** | historique de *cette* plante : observations, actions, réponses, hypothèses, états, croissance, arrosages, environnement | requêtes SQL sur l'historique |

`connaissance générale + histoire de la plante courante → décision contextuelle`

---

## PlantState

Objet central échangé entre tous les composants IA.

```python
class PlantState(BaseModel):
    timestamp: datetime
    growth_stage: str | None

    substrate_moisture_pct: float
    substrate_moisture_slope: float
    air_temperature_c: float
    air_humidity_pct: float
    co2_ppm: float
    light_lux: float

    time_since_last_irrigation_h: float
    irrigation_24h_ml: float

    rosette_area_mm2: float | None
    growth_rate_24h_pct: float | None
    yellowing_index: float | None

    alerts: list[str]
```

Le LLM ne reçoit que : `PlantState` + historique synthétique + résultats RAG + contraintes disponibles. Rien d'autre.

> Référencé par : [[PROJECT#Agent LangGraph|§Agent LangGraph]] · [[PROJECT#Pipeline de données|§Pipeline de données]]

---

## [Agent LangGraph](https://langchain-ai.github.io/langgraph/)

### État du graphe

`plant_state` est la sérialisation de [[PROJECT#PlantState|§PlantState]] ; les autres clés s'accumulent au fil du graphe.

```python
class AgentState(TypedDict):
    plant_state: dict
    experiment_context: dict
    retrieved_documents: list
    hypothesis: dict | None
    proposed_action: dict | None
    guard_result: dict | None
    execution_result: dict | None
    observation: dict | None
    evaluation: dict | None
```

### Graphe principal

```text
read_state → analyze → retrieve → reflect → propose_action → safety_guard
                                                              ├── rejected → log_cycle
                                                              └── approved → execute
                                                                    → schedule_observation
                                                                    → observe → evaluate → log_cycle
```

### Responsabilité des nœuds

| Nœud | LLM ? | Entrée → Sortie |
|---|---|---|
| `read_state` | non | dernières mesures, métriques glissantes, métriques vision, historique d'actions, config → `plant_state` |
| `analyze` | **non** | métriques → tendances, anomalies, résumé environnemental |
| `retrieve` | non | `plant_state` → `scientific_context[]`, chaque document traçable |
| `reflect` | **oui** | état + contexte → interprétation, problèmes, hypothèses, évolution anticipée |
| `propose_action` | oui / hybride | hypothèse → `NO_ACTION` \| `IRRIGATE` \| `SET_LIGHT` |
| `safety_guard` | **non** | proposition → `approved` / `rejected` + motif |
| `execute` | non | action → publication MQTT |
| `observe` | non | compare réponse attendue vs mesurée |
| `evaluate` | non | efficacité de l'action, cohérence de l'hypothèse, réponse inattendue |
| `log_cycle` | non | écrit `agent_cycles` |

### Contrats d'implémentation

À préserver en écrivant le graphe :

- Si `reflect` ou `propose_action` boucle sur des outils, `messages` doit rester `Annotated[list[BaseMessage], add_messages]` — le reducer est **load-bearing**, l'enlever casse silencieusement l'accumulation d'historique.
- Un enregistrement `{tool, args, output}` par appel d'outil est la **source de vérité** pour rejouer un cycle ; ne pas se contenter du texte final.
- Outils exposés en MCP : la docstring d'un `@mcp.tool()` **est** sa description vue par le modèle, et `Annotated[str, Field(description=…)]` **est** son schéma d'entrée. Documenter pour le LLM, pas pour le lecteur humain.

### Sortie structurée obligatoire

```json
{
  "plant_status": "mild_water_deficit",
  "hypothesis": "substrate water content is decreasing rapidly",
  "expected_evolution": "moisture may cross lower threshold within 3 hours",
  "action": { "type": "IRRIGATE", "quantity_ml": 8 },
  "observation_delay_min": 30,
  "confidence": 0.82,
  "evidence_ids": ["rag_023", "experiment_0082"]
}
```

⚠️ **Aucun texte libre ne sert jamais de commande hardware** !
→ Une sortie non parsable est un cycle rejeté, pas une action approximative.

> Référencé par : [[PROJECT#Boucle fonctionnelle|§Boucle fonctionnelle]] · [[PROJECT#PlantState|§PlantState]]

---

## Safety Guard

```text
LLM propose → logiciel déterministe autorise → microcontrôleur exécute
```

Python pur, zéro appel LLM. Le modèle n'a aucun accès direct aux actionneurs.

```yaml
irrigation:
  max_ml_per_action: 15
  max_ml_per_day: 40
  minimum_delay_between_actions_min: 60
  forbid_if_sensor_invalid: true
  require_recent_soil_measurement: true

lighting:
  max_daily_photoperiod_h: null    # à fixer selon le protocole de culture
  min_dark_period_h: null
  max_intensity_pct: 100
```

**Refus automatique** : commande inconnue · quantité négative · dépassement de la dose par action · dépassement du budget journalier · capteur critique invalide · absence de données récentes · actionneur déclaré défaillant.

Un refus n'est pas une erreur : il est journalisé dans `agent_cycles.guard_json` avec son motif, et le cycle se termine proprement par `log_cycle`.

> Référencé par : [[PROJECT#Ling-3.0-tiny|§Ling-3.0-tiny]]

### Schéma d'action

```python
class Action(BaseModel):
    id: UUID
    timestamp: datetime
    action_type: Literal["NO_ACTION", "IRRIGATE", "SET_LIGHT"]
    parameters: dict
    reason: str
    confidence: float
```

| Type | `parameters` |
|---|---|
| `IRRIGATE` | `{"volume_ml": 8}` |
| `SET_LIGHT` | `{"enabled": true, "intensity_pct": 70}` |
| `NO_ACTION` | `{}` |

---

## Interfaces

### MQTT

Payloads JSON uniquement, avec `timestamp` ISO-8601, `device_id` et `schema_version` obligatoires.

| Topic | Sens | Contenu |
|---|---|---|
| `plantai/telemetry/environment` | ESP32 → backend | T°, humidité, lumière, CO₂ |
| `plantai/telemetry/substrate` | ESP32 → backend | humidité substrat brute + calibrée |
| `plantai/device/status` | ESP32 → backend | santé, uptime, watchdog |
| `plantai/action/irrigation/set` | backend → ESP32 | volume mL |
| `plantai/action/light/set` | backend → ESP32 | on/off + intensité |
| `plantai/action/result` | ESP32 → backend | exécution effective |
| `plantai/alerts` | bidirectionnel | seuils, pannes |

### API `/api/v1`

| Domaine | Endpoints |
|---|---|
| Santé & état | `GET /health` · `GET /plant/state` |
| Télémétrie | `GET /telemetry/latest` · `GET /telemetry/history` · `GET /metrics/latest` |
| Actions | `GET /actions` · `GET /actions/{id}` |
| Cycles IA | `GET /agent/cycles` · `GET /agent/cycles/{id}` · `POST /agent/run` |
| Images | `POST /images` · `GET /images/latest` |
| Config | `GET /experiment` · `GET /config` |

Le dashboard TypeScript est un consommateur pur de cette API — aucune logique métier côté front.

---

## Traçabilité

Chaque cycle IA doit permettre de reconstruire quatre blocs.

| Bloc | Contenu |
|---|---|
| **Input** | données capteurs · métriques · PlantState · historique · documents RAG |
| **Reasoning** | hypothèse · état estimé · décision structurée |
| **Control** | proposition · contraintes actives · verdict du guard |
| **Output** | commande · résultat hardware · observation · évaluation |

L'intégralité de ces quatre blocs tient dans une ligne de `agent_cycles` ([[PROJECT#Persistance|§Persistance]]) : un cycle se relit sans reconstituer d'état externe.

Les prompts et les versions logicielles sont versionnés au même titre que le code : un cycle rejoué avec un autre prompt n'est pas le même cycle.

>[!tldr] Observabilité (piste, hors V1)
>Une fois le graphe stable, brancher un harnais d'évaluation LangFuse sur les cycles enregistrés : juge par étape + juge d'objectif, checks déterministes sur les métriques réelles, agrégation latence/coût. Les cycles étant déjà sérialisés intégralement dans `agent_cycles`, ils constituent un dataset d'évaluation gratuit.

---

## Repo et configuration

La configuration expérimentale vit **hors du code** (P12) : changer d'espèce, de seuils ou de protocole ne doit toucher aucun `.py`.

```text
config/
├── agent.yaml       ├── devices.yaml      ├── safety.yaml     ├── sensors.yaml
├── actuators.yaml   ├── experiment.yaml   └── scheduler.yaml
```

```yaml
# config/experiment.yaml
species: Arabidopsis thaliana
experiment_id: arabidopsis_001
culture: { type: substrate }
vision: { enabled: true, leaf_camera: true, root_camera: false }
agent:  { autonomous: true }
```

```text
plant-ai/
├── README.md · pyproject.toml · .env.example
├── config/                     # cf. ci-dessus
├── firmware/
│   ├── controller/             # ESP32 : capteurs, pompe, LED, watchdog
│   └── camera/                 # ESP32-S3-CAM : capture + upload HTTP
├── backend/plantai/
│   ├── api/ · core/ · db/ · models/ · services/ · mqtt/ · scheduler/
├── agent/
│   ├── graph.py · state.py
│   ├── nodes/                  # analyze · retrieve · reflect · propose
│   │                           # guard · execute · observe · evaluate
│   └── prompts/                # versionnés
├── rag/
│   └── ingestion/ · retrieval/ · documents/
├── vision/
│   └── pipeline.py · segmentation.py · phenotyping.py · calibration.py
├── data/
│   └── plantai.db · images/ · rag/
├── tests/
│   └── unit/ · integration/ · hardware/
└── scripts/
    └── calibrate_pump.py · calibrate_soil_sensor.py · run_agent.py · seed_rag.py
```

---

## Roadmap

Ordre imposé par une règle simple : **rien de plus haut dans la pile tant que la couche du dessous n'est pas mesurée fiable**. L'IA arrive en M6, après qu'une plante ait déjà survécu sans elle.

| Jalon | Objectif | Definition of Done | Statut |
|---|---|---|---|
| **M0** | Communication hardware | lecture capteurs stable + commande pompe stable + commande LED stable | ☐ todo |
| **M1** | Calibration | `target_ml → pump_duration → measured_ml` cohérent ; `raw ADC → moisture %` | ☐ todo |
| **M2** | Pipeline de données | 24 h de télémétrie fiable en base | ☐ todo |
| **M3** | Contrôle déterministe | plante maintenue **sans IA** (`water_if_required()`, `apply_light_schedule()`, `validate_action()`) | ☐ todo |
| **M4** | Vision | 1 image/jour → aire de rosette + indice colorimétrique + tendance de croissance | ☐ todo |
| **M5** | RAG | question environnementale → passages scientifiques pertinents et sourcés | ☐ todo |
| **M6** | Agent LangGraph | cycle complet rejouable de bout en bout | ☐ todo |
| **M7** | Boucle fermée | hypothèse → action → réponse biologique → évaluation → mémoire | ☐ todo |

### M0 — Communication hardware

`ESP32 → capteurs → MQTT → Mac mini`, puis `Mac mini → MQTT → pompe / LED`. Aucune intelligence, uniquement du transport vérifié dans les deux sens.

> Référencé par : [[PROJECT#PlantAI — Fiche projet|§statut]]

### Première expérience fonctionnelle (fin M7)

1. mesurer l'humidité du substrat → 2. observer sa diminution sur plusieurs heures → 3. détecter un seuil ou une trajectoire critique → 4. proposer une irrigation → 5. valider le volume → 6. administrer X mL → 7. attendre 30 min → 8. remesurer → 9. comparer réponse observée / attendue → 10. enregistrer le cycle.

Cette boucle **est** le MVP.

---

## Résumé machine-readable

```yaml
project:
  name: PlantAI
  organism: Arabidopsis thaliana
  status: not_started
  status_date: 2026-09-01

objective:
  autonomous_lifecycle_control: true
  scientific_rag: true
  experiment_memory: true
  explainable_actions: true

hardware:
  controller: ESP32           # MicroPython
  camera: ESP32-S3-CAM
  host: mac_mini              # dev + backend + Ollama + SQLite, macOS/Apple Silicon
  sensors: [air_temperature, air_humidity, substrate_moisture, light, co2]
  actuators: [irrigation, lighting]

ai:
  runtime: ollama
  model: Ling-3.0-tiny        # 7.9B total / 1.3B actifs, MoE, 256K ctx, MIT
  multimodal: false
  orchestration: LangGraph
  structured_output: mandatory
  llm_direct_hardware_access: false
  deterministic_safety_guard: true

rag:
  vector_store: sqlite-vec
  embeddings: nomic-embed-text-v2-moe   # candidat
  metadata_required: true

backend:
  language: Python
  api: FastAPI
  validation: Pydantic

storage:
  structured: SQLite
  vectors: sqlite-vec
  images: filesystem

communication:
  telemetry: MQTT
  commands: MQTT
  images: HTTP

frontend:
  language: TypeScript
  phase: later

agent_loop: [read_state, analyze, retrieve, reflect, propose,
             guard, execute, observe, evaluate, log]

MVP: [telemetry, irrigation, lighting, safety, leaf_vision, rag, autonomous_agent_loop]

future: [root_vision, hydroponics, multiple_plants, advanced_phenotyping,
         event_driven_scheduler, langfuse_evaluation]
```

---

📚 [LangGraph](https://langchain-ai.github.io/langgraph/) · 📚 [PlantCV](https://plantcv.readthedocs.io/) · 📚 [sqlite-vec](https://github.com/asg017/sqlite-vec) · 🔗 [Ling-3.0-tiny](https://huggingface.co/inclusionAI/Ling-3.0-tiny) · 🔗 [TAIR](https://www.arabidopsis.org/)
