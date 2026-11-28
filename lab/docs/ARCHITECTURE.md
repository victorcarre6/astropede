# PlantAI — Architecture logicielle

Architecture cible du démonstrateur défini dans [[PROJECT]]. Le backend, le firmware, le stockage, le RAG et l'inférence s'exécutent localement ; le périmètre et l’ordre d’implémentation sont dans [PROJECT](PROJECT.md) et la [roadmap actuelle](ROADMAP.md).

> Source : pré-version PlantAI du **03:09**, récupérée le **23:11 (2026)**. Les jalons M0–M8 cités ici sont ceux de [legacy/MVP](legacy/MVP.md), distincts des quatre phases actives. Les fonctions cibles ne sont pas toutes implémentées ; voir [RECUPERATION](RECUPERATION.md).

> [!tldr] Principe
> Un backend Python unique regroupe API, services, persistance, vision et agent. Les effets de bord restent derrière des adapters. **Le LLM ne commande jamais directement le hardware : seul le Safety Guard déterministe peut autoriser une action.**

---

## Vue système

```text
                     ┌──────────────────────────────────┐
                     │        MAC MINI LOCAL            │
                     │                                  │
                     │ FastAPI · scheduler · MQTT       │
                     │ SQLite + sqlite-vec · filesystem │
                     │ Metrics · Vision · RAG           │
                     │ LangGraph · Ollama · LangFuse    │
                     │ Safety Guard · action dispatcher │
                     └────────────────┬─────────────────┘
                                MQTT + HTTP
                    ┌─────────────────▼─────────────────┐
                    │ GOOUUU ESP32-S3-CAM N16R8        │
                    │ capteurs · caméra · pompe · LED   │
                    │ watchdog · état sûr autonome      │
                    └───────────────────────────────────┘
```

| Couche | Choix retenu | Contrat |
|---|---|---|
| Firmware | Arduino-ESP32 + PlatformIO | acquisition, JPEG, MQTT/HTTP, actionnement et watchdog |
| Communication | Mosquitto/MQTT + HTTP | télémétrie et commandes par MQTT ; images par HTTP |
| API | Python + FastAPI + Pydantic | validation à chaque frontière |
| Persistance | SQLite + `sqlite-vec` + filesystem | données structurées et vecteurs en base ; images sur disque |
| Métriques | services Python déterministes | données calibrées vers `PlantState` |
| Vision | PlantCV + OpenCV + NumPy | image vers métriques, sans appel LLM |
| Agent | LangGraph + MCP stdio | raisonnement structuré et outils locaux traçables |
| Inférence | Ollama + Ling-3.0-tiny | interprétation d'état, jamais décision physique souveraine |
| Observabilité | LangFuse local | traces des cycles et appels agentiques |
| Interface | TypeScript + React | consommateur de l'API, sans logique métier |

---

## Arborescence

```text
.
├── backend/
│   ├── agent/
│   │   ├── mcp/
│   │   │   └── tools/
│   │   ├── nodes/
│   │   └── rag/
│   ├── api/
│   ├── core/
│   ├── db/
│   ├── esp/
│   │   ├── firmware/
│   │   └── mqtt/
│   ├── models/
│   ├── services/
│   └── vision/
├── config/
│   ├── mosquitto.conf
│   └── prompts.yaml
├── data/
│   ├── images/
│   └── rag/
├── frontend/
├── lab/
│   └── docs/
├── scripts/
├── tests/
├── compose.yaml
├── Makefile
└── pyproject.toml
```

Les implémentations sont ajoutées dans ces frontières. Aucun package runtime parallèle de premier niveau `agent/`, `firmware/`, `rag/`, `vision/` ou `dashboard/` ne doit être créé.

---

## Responsabilités

| Module | Possède | Ne possède jamais |
|---|---|---|
| `backend/esp/firmware` | acquisition brute, caméra, commande physique, watchdog, état sûr | calibration scientifique, règle agentique |
| `backend/esp/mqtt` | transport et mapping topics ↔ modèles | règle de sécurité |
| `backend/api` | HTTP, validation frontière, sérialisation | SQL, calcul métier |
| `backend/core` | configuration, logging, infrastructure commune | cas d'usage métier |
| `backend/models` | contrats échangés entre modules | I/O, orchestration |
| `backend/db` | connexion, migrations, repositories | décision, agrégation métier |
| `backend/services` | cas d'usage déterministes, métriques et Safety Guard | prompt, routage HTTP |
| `backend/agent` | état LangGraph, raisonnement, ordre des étapes | accès direct GPIO, MQTT ou SQL |
| `backend/agent/mcp` | exposition des services en outils | duplication de logique métier |
| `backend/agent/rag` | ingestion, embeddings, retrieval, provenance | décision d'action |
| `backend/vision` | image vers métriques numériques | appel LLM |
| `frontend` | affichage et appels API | règle métier |
| `config` | paramètres et prompts versionnés | secrets, logique applicative |
| `data` | images et corpus runtime | code source |

---

## Dépendances autorisées

```text
frontend → backend/api
                ↓
         backend/services ← backend/agent → backend/agent/{mcp,rag}
                ↓                              ↓
       backend/{db,vision,esp/mqtt}           Ollama
                ↓
         SQLite · filesystem · ESP32

backend/{models,core} ← utilisables par le backend sans dépendance vers l'agent
```

Règles :

- les entrypoints appellent les services ; jamais l'inverse ;
- les nœuds LangGraph orchestrent et délèguent les calculs déterministes aux services ;
- un outil MCP adapte un service existant, sans seconde implémentation ;
- le service d'action est l'unique chemin vers MQTT après verdict du Safety Guard ;
- le RAG et la vision retournent des objets structurés ;
- le firmware partage des schémas réseau avec le backend, pas ses modules Python ;
- le frontend consomme exclusivement l'API ;
- toute dépendance contraire à ce graphe doit être supprimée avant merge.

---

## Processus runtime

| Processus | Entrée | Responsabilité |
|---|---|---|
| FastAPI | HTTP | API, upload image, consultation, déclenchement manuel |
| client MQTT | broker local | télémétrie, statuts, commandes et résultats |
| scheduler | temps/événements | acquisitions dérivées, agrégations, cycles agent et observations différées |
| serveur MCP stdio | harnais agent | outils locaux structurés et traçables |
| Ollama | requêtes locales | Ling-3.0-tiny et modèle d'embeddings |
| LangFuse | traces locales | cycles, appels modèle/outils, latence et erreurs |
| firmware | capteurs/commandes | acquisition, JPEG, actionnement et état sûr |

FastAPI, MQTT et scheduler démarrent dans un même runtime Python en V1. Les frontières internes permettent de les séparer ultérieurement sans modifier les contrats.

### État implémenté pour M0

| Bloc | Implémentation disponible |
|---|---|
| API | `GET /api/v1/health`, `POST /api/v1/images`, `GET /api/v1/images/latest`, `GET /api/v1/telemetry/latest`, `GET /api/v1/actions/{action_id}` |
| MQTT | ingestion Paho MQTT 2.x des télémétries, statuts et résultats d'action |
| Persistance | SQLite : `sensor_readings`, `device_statuses`, `images`, `action_results`, `events` ; JPEG sur filesystem |
| Firmware | deux profils réseau et un profil de banc USB sans réseau/commande d’actionnement pour la cible N16R8 ; contrôles dans [ELN](ELN.md), procédure dans [ESP32](../../backend/esp/README.md#premier-diagnostic-sur-usb) |
| Vérification | simulateur ESP32 et rapport JSON `scripts/verify_m0.py` |

Le scheduler, la calibration, les métriques biologiques, la vision, le Safety Guard, l'agent, le RAG et le frontend restent hors de M0.

`scripts/verify_m0.py` publie directement les commandes de commissionnement uniquement après l'option explicite `--allow-actuation`. Ce script opérateur est hors du runtime autonome ; dès M4, toute commande applicative passe exclusivement par `action service → Safety Guard → MQTT dispatcher`.

### Temporalités initiales

| Job | Intervalle | Sortie |
|---|---:|---|
| `sensor_acquisition` | 1 min | télémétrie MQTT |
| `safety_checks` | 1 min | événement ou état valide |
| `metric_aggregation` | 15 min | métriques glissantes |
| `agent_cycle` | 2 h | cycle agent sérialisé |
| `image_capture` | 24 h | JPEG + métriques vision |
| `daily_analysis` | 24 h | synthèse de croissance |
| `post_irrigation_observation` | +30 min | delta attendu/observé |

Le scheduler doit accepter ensuite les événements `soil_moisture_critical`, `sensor_failure`, `unexpected_temperature`, `post_action_observation_due` et `camera_image_received`.

---

## Flux principaux

### Télémétrie

```text
ESP32 → MQTT handler → telemetry service → repository
                                   └────→ metrics service → PlantState
```

### Action

```text
agent/API → action service → Safety Guard
                           ├── refus → journalisation
                           └── accord → MQTT dispatcher → ESP32 → résultat
```

### Vision

```text
ESP32-S3-CAM → API image → filesystem + repository
                         → vision pipeline → vision_metrics
```

### Cycle agent

```text
scheduler/API → agent runner → LangGraph → services/MCP
                            → cycle sérialisé intégralement
```

---

## Pipeline de données

Trois états sont conservés et ne sont jamais court-circuités.

| Étage | Exemple | Consommateur |
|---|---|---|
| brut | `substrate_moisture_raw: 1834` | ingestion et archivage |
| calibré | `substrate_moisture_pct: 34.2` | Metrics Engine |
| métriques | moyennes, pentes, intégrales | `PlantState` et agent |

> [!danger] Invariant
> Aucune valeur brute non calibrée n'atteint l'agent et aucune valeur brute ne déclenche seule une action physique.

### Métriques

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

Le moteur doit ajouter VPD, DLI, vitesse de dessèchement, taux de croissance, réponse à l'arrosage, photopériode, exposition thermique cumulée et indicateurs de stress avant la démonstration M7.

### Persistance

| Table | Contenu principal |
|---|---|
| `sensor_readings` | valeur brute, valeur calibrée, unité, qualité, horodatage |
| `metrics` | métriques agrégées et fenêtre |
| `images` | chemin, métadonnées et statut de traitement |
| `vision_metrics` | morphologie et colorimétrie |
| `plant_states` | snapshot JSON complet |
| `agent_cycles` | entrée, contexte, raisonnement, guard, exécution et évaluation |
| `rag_documents` | métadonnées du corpus |
| `rag_retrievals` | passages utilisés par cycle |
| `hypotheses` | hypothèses liées au cycle |
| `actions` | proposition, verdict et commande effective |
| `action_results` | résultat hardware |
| `observations` | réponse mesurée après action |
| `events` | alertes, pannes et déclencheurs scheduler |

---

## PlantState

`PlantState` est l'unique état complet fourni à la partie agentique.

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

Le LLM reçoit uniquement `PlantState`, un historique synthétique, les résultats RAG et les contraintes actives.

---

## Vision

Le LLM ne reçoit jamais l'image. La caméra produit des métriques numériques.

```text
JPEG → preprocessing → segmentation plante/fond
     → PlantCV/OpenCV → morphologie + colorimétrie
     → comparaison temporelle → PlantState
```

```yaml
vision_metrics:
  rosette_area_px: null
  rosette_area_mm2: null
  rosette_diameter_mm: null
  perimeter_mm: null
  solidity: null
  compactness: null
  leaf_green_ratio: null
  yellowing_index: null
  growth_rate_24h_pct: null
```

La capture impose caméra, distance, angle, focus, exposition, fond et éclairage photographique fixes. Un marqueur visible fournit la conversion pixels → dimensions physiques ; sans lui, seules les métriques en pixels sont valides.

---

## RAG et mémoire

### Stockage

- index vectoriel : table virtuelle `sqlite-vec` ;
- embeddings : `nomic-embed-text-v2-moe` via Ollama ;
- métadonnées : tables SQL reliées par identifiant ;
- corpus : publications et protocoles sur croissance, stades, irrigation, lumière, température, humidité, stress et phénotypage.

Chaque document doit fournir `id`, `title`, `authors`, `year`, `source`, `url`, `doi`, `topic`, `document_type` et `confidence`.

### Deux mémoires

| Mémoire | Contenu | Accès |
|---|---|---|
| scientifique | publications, protocoles et guides | retrieval vectoriel filtré par métadonnées |
| expérimentale | états, mesures, actions, réponses et hypothèses de la plante | requêtes SQL |

Les requêtes de retrieval sont dérivées du `PlantState` courant. Chaque passage utilisé est lié au cycle agent correspondant.

Le runtime Python choisi doit autoriser `sqlite3.enable_load_extension(True)` pour charger `sqlite-vec` sous macOS.

---

## Agent LangGraph

### État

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

### Graphe

```text
read_state → analyze → retrieve → reflect → propose_action → safety_guard
                                                              ├── rejected → log_cycle
                                                              └── approved → execute
                                                                    → schedule_observation
                                                                    → observe → evaluate → log_cycle
```

| Nœud | LLM | Responsabilité |
|---|---|---|
| `read_state` | non | réunir mesures, métriques, vision, historique et configuration |
| `analyze` | non | produire tendances et anomalies déterministes |
| `retrieve` | non | sélectionner le contexte scientifique traçable |
| `reflect` | oui | interpréter l'état et formuler des hypothèses |
| `propose_action` | oui/hybride | produire `NO_ACTION`, `IRRIGATE` ou `SET_LIGHT` |
| `safety_guard` | non | approuver ou refuser avec motif |
| `execute` | non | publier une commande validée |
| `observe` | non | comparer réponse attendue et mesurée |
| `evaluate` | non | évaluer action et hypothèse |
| `log_cycle` | non | sérialiser le cycle complet |

### Contrats

- toute sortie LLM est validée par un schéma ; une sortie non parsable est rejetée ;
- aucun texte libre ne devient une commande hardware ;
- si un nœud boucle sur des outils, `messages` utilise le reducer `add_messages` ;
- chaque appel d'outil conserve `{tool, args, output}` comme source de vérité ;
- la docstring d'un outil MCP et les descriptions de ses champs sont écrites pour le modèle ;
- le harnais MCP fournit un outil de todo list obligatoire ;
- la latence est secondaire face à la cohérence et à la traçabilité du cycle.

### Sortie structurée

```json
{
  "plant_status": "mild_water_deficit",
  "hypothesis": "substrate water content is decreasing rapidly",
  "expected_evolution": "moisture may cross lower threshold within 3 hours",
  "action": {"type": "IRRIGATE", "quantity_ml": 8},
  "observation_delay_min": 30,
  "confidence": 0.82,
  "evidence_ids": ["rag_023", "experiment_0082"]
}
```

---

## Safety Guard

```text
LLM propose → logiciel déterministe autorise → microcontrôleur exécute
```

Le guard est du Python pur sans appel LLM. Il refuse toute commande inconnue ou invalide, tout dépassement de budget, toute donnée critique absente ou périmée et toute action vers un actionneur défaillant.

```yaml
irrigation:
  max_ml_per_action: 15
  max_ml_per_day: 40
  minimum_delay_between_actions_min: 60
  forbid_if_sensor_invalid: true
  require_recent_soil_measurement: true

lighting:
  max_daily_photoperiod_h: null
  min_dark_period_h: null
  max_intensity_pct: 100
```

Les deux valeurs `null` doivent être fixées dans le protocole de culture avant l'activation de la commande lumineuse.

```python
class Action(BaseModel):
    id: UUID
    timestamp: datetime
    action_type: Literal["NO_ACTION", "IRRIGATE", "SET_LIGHT"]
    parameters: dict
    reason: str
    confidence: float
```

| Action | Paramètres |
|---|---|
| `IRRIGATE` | `{"volume_ml": 8}` |
| `SET_LIGHT` | `{"enabled": true, "intensity_pct": 70}` |
| `NO_ACTION` | `{}` |

---

## Interfaces

### MQTT

Tous les payloads sont JSON, rejettent les champs inconnus côté backend et comportent `timestamp`, `device_id` et `schema_version: "1.0"`. Une commande ajoute `action_id` et `expires_at` ; le firmware vérifie la cible, les bornes et l'expiration avant toute action.

| Topic | Sens | Contenu |
|---|---|---|
| `plantai/telemetry/environment` | ESP32 → backend | `temperature_c`, `humidity_pct`, `light_raw`, `quality` |
| `plantai/telemetry/substrate` | ESP32 → backend | `substrate_moisture_raw`, `reservoir_level_raw`, `quality` |
| `plantai/device/status` | ESP32 → backend | uptime, RSSI, périphériques, watchdog, cause de reset et sorties |
| `plantai/action/irrigation/set` | backend → ESP32 | `duration_ms` bornée à 100–3000 ms en M0 |
| `plantai/action/light/set` | backend → ESP32 | `enabled` et `intensity_pct` bornée à 0–100 % |
| `plantai/action/result` | ESP32 → backend | exécution effective |
| `plantai/alerts` | bidirectionnel | seuils et pannes |

La commande métier reste exprimée en `volume_ml`. À partir de M1, le service d'action la convertit avec la calibration versionnée en une commande hardware `duration_ms` ; le firmware n'effectue jamais cette conversion scientifique.

Mosquitto est configuré sans authentification pour **M0 sur le réseau local de confiance uniquement**. L'authentification et le chiffrement deviennent obligatoires avant toute exposition à un autre réseau.

### API `/api/v1`

| Domaine | Endpoints |
|---|---|
| santé et état | `GET /health` disponible · `GET /plant/state` à partir de M3 |
| télémétrie | `GET /telemetry/latest` disponible · historique et métriques à partir de M2 |
| actions | `GET /actions/{id}` disponible · liste à partir de M4 |
| cycles IA | `GET /agent/cycles` · `GET /agent/cycles/{id}` · `POST /agent/run` |
| images | `POST /images` en JPEG brut avec headers `X-Device-ID`, `X-Timestamp`, `X-Schema-Version` · `GET /images/latest` |
| configuration | `GET /experiment` · `GET /config` |

---

## Configuration

La configuration expérimentale vit hors du code.

```text
config/
├── agent.yaml
├── actuators.yaml
├── devices.yaml
├── experiment.yaml
├── prompts.yaml
├── safety.yaml
├── scheduler.yaml
└── sensors.yaml
```

- les fichiers YAML et les prompts sont versionnés ;
- les secrets et adresses propres à une machine vivent dans les variables d'environnement ;
- `.env` n'est jamais versionné ;
- modifier l'espèce, le protocole ou les seuils ne modifie aucun fichier Python ;
- l'identité reproductible d'un cycle inclut les versions de configuration, de prompt, de modèle et de code.

---

## Traçabilité

| Bloc | Contenu sérialisé |
|---|---|
| Input | mesures, métriques, `PlantState`, historique, configuration, documents RAG |
| Reasoning | analyse, hypothèse, état estimé et proposition |
| Control | contraintes actives et verdict du guard |
| Output | commande, résultat hardware, observation et évaluation |

Une ligne de `agent_cycles` doit permettre de relire le cycle sans reconstruire un état externe. LangFuse reçoit les mêmes identifiants de cycle et d'appel d'outil ; il complète la base expérimentale, sans la remplacer.

---

## Conventions et vérification

- entrypoints minces et logique métier dans les services ;
- un fichier porte une responsabilité identifiable ;
- aucun dossier `utils/` générique ;
- modèles Pydantic aux frontières, structures simples à l'intérieur ;
- dépendances d'effet de bord injectées : horloge, DB, MQTT, LLM et filesystem ;
- tests unitaires pour calibration, métriques et guard ;
- tests d'intégration pour les flux MQTT, API, agent et vision ;
- tests hardware pour état sûr, watchdog, pompe, caméra et perte réseau ;
- scripts minces appelant une fonction publique existante ;
- aucune importation runtime depuis `lab/` ou `tests/`.

---

## Résumé machine-readable

```yaml
root: .
python_package: backend
entrypoints: [api, scheduler, agent, mcp_stdio]
runtime: local_mac_mini
firmware: arduino_esp32_platformio
controller: goouuu_esp32_s3_cam_n16r8
llm: ling_3_tiny_via_ollama
vector_store: sqlite_vec
observability: local_langfuse
business_logic_owner: backend/services
safety_guard: backend/services/safety_guard
hardware_access_path: backend/services/action_to_guard_to_backend/esp/mqtt
pipelines: [backend/esp/firmware, backend/agent, backend/agent/rag, backend/vision]
forbidden: [llm_to_hardware, api_to_sql, frontend_business_logic, runtime_import_lab_or_tests]
```
