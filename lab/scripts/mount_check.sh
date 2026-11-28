#!/usr/bin/env bash

set -Eeuo pipefail


usage() {
    cat <<'EOF'
Usage: lab/scripts/mount_check.sh [options]

Teste le montage ESP32 M0 avec un niveau de risque explicite.

Options:
  --mode MODE                 read-only (défaut), smoke ou endurance
  --flash                     flasher le profil esp32-s3-cam-verify avant le test
  --without-light             aucune source lumineuse physique n'est raccordée
  --yes                       autoriser l'actionnement sans saisir ACTIVER
  --keep-services             laisser les services démarrés par le script actifs
  --device-id ID              identifiant ESP32 (défaut: plantai-esp32-01)
  --mqtt-host HOST            broker vu par ce script (défaut: 127.0.0.1)
  --mqtt-port PORT            port MQTT local (défaut: valeur de secrets.h)
  --api-url URL               API vue par ce script (défaut: http://127.0.0.1:8000)
  --timeout SECONDS           attente télémétrie/JPEG (défaut: 45)
  --pump-duration-ms MS       impulsion pompe bornée (défaut: 500)
  --confirm-safe-boot         atteste pompe/lumière OFF au boot et au reset
  --confirm-pump-flow         atteste le débit physique observé
  --confirm-light-output      atteste ON/intensité/OFF de la lumière physique
  -h, --help                  afficher cette aide

Modes:
  read-only   santé API/MQTT, télémétries, statut, JPEG et sorties observées OFF.
              N'envoie aucune commande physique.
  smoke       une impulsion pompe, puis lumière 20 % et OFF. Demande une
              autorisation explicite et les observations physiques.
  endurance   gate M0 complet: 20 cycles pompe, 20 JPEG, suivi 1 h et les trois
              confirmations physiques. Refusé avec --without-light.

Exemples:
  lab/scripts/mount_check.sh --mode read-only
  lab/scripts/mount_check.sh --mode smoke --without-light
  lab/scripts/mount_check.sh --mode endurance --confirm-safe-boot \
    --confirm-pump-flow --confirm-light-output
EOF
}


fail() {
    local message="$1"

    printf 'ERREUR: %s\n' "$message" >&2
    exit 1
}


info() {
    local message="$1"

    printf '\n==> %s\n' "$message"
}


require_command() {
    local command_name="$1"

    command -v "$command_name" >/dev/null 2>&1 || fail "commande absente: $command_name"
}


is_local_host() {
    local host="$1"

    [[ "$host" == "127.0.0.1" || "$host" == "localhost" || "$host" == "::1" ]]
}


port_is_open() {
    local host="$1"
    local port="$2"

    nc -z -w 1 "$host" "$port" >/dev/null 2>&1
}


api_is_healthy() {
    curl --fail --silent --show-error \
        --max-time 2 \
        "$api_url/api/v1/health" \
        >/dev/null 2>&1
}


confirm_actuation() {
    local answer

    if [[ "$assume_yes" == true ]]; then
        return
    fi
    [[ -t 0 ]] || fail "actionnement refusé hors terminal; ajouter --yes après contrôle physique"

    printf '%s\n' \
        "La pompe va être actionnée. Vérifier la boucle hydraulique, le fusible," \
        "la diode, la masse commune et l'absence de fuite."
    printf 'Saisir ACTIVER pour continuer : '
    read -r answer
    [[ "$answer" == "ACTIVER" ]] || fail "actionnement annulé"
}


confirm_observation() {
    local already_confirmed="$1"
    local prompt="$2"
    local answer

    if [[ "$already_confirmed" == true ]]; then
        return
    fi
    [[ -t 0 ]] || fail "observation physique manquante: $prompt"

    printf '%s [oui/N] : ' "$prompt"
    read -r answer
    [[ "$answer" == "oui" ]] || fail "observation physique non confirmée"
}


cleanup() {
    local exit_code=$?

    trap - EXIT

    if [[ "$keep_services" == false && -n "$api_pid" ]] && \
        kill -0 "$api_pid" >/dev/null 2>&1; then
        kill "$api_pid" >/dev/null 2>&1 || true
        wait "$api_pid" 2>/dev/null || true
    fi

    if [[ "$broker_started" == true && "$keep_services" == false ]]; then
        docker compose stop mqtt >/dev/null 2>&1 || true
    fi

    if (( exit_code != 0 )) && [[ -n "$api_log" && -f "$api_log" ]]; then
        printf '\nDernières lignes du backend démarré par le script :\n' >&2
        tail -n 40 "$api_log" >&2 || true
    fi

    if [[ "$keep_services" == true && -n "$api_pid" ]] && \
        kill -0 "$api_pid" >/dev/null 2>&1; then
        printf 'Backend conservé: PID %s, log %s\n' "$api_pid" "$api_log"
    fi

    if [[ "$keep_services" == false && -n "$api_log" && -f "$api_log" ]]; then
        rm -f -- "$api_log"
    fi

    exit "$exit_code"
}


script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_root="$(cd "$script_dir/../.." && pwd)"
cd "$repo_root"

mode="read-only"
flash=false
without_light=false
assume_yes=false
keep_services=false
device_id="plantai-esp32-01"
mqtt_host="127.0.0.1"
mqtt_port=""
api_url="http://127.0.0.1:8000"
timeout_s="45"
pump_duration_ms="500"
confirm_safe_boot=false
confirm_pump_flow=false
confirm_light_output=false

while (( $# > 0 )); do
    case "$1" in
        --mode)
            (( $# >= 2 )) || fail "valeur manquante après --mode"
            mode="$2"
            shift 2
            ;;
        --flash)
            flash=true
            shift
            ;;
        --without-light)
            without_light=true
            shift
            ;;
        --yes)
            assume_yes=true
            shift
            ;;
        --keep-services)
            keep_services=true
            shift
            ;;
        --device-id)
            (( $# >= 2 )) || fail "valeur manquante après --device-id"
            device_id="$2"
            shift 2
            ;;
        --mqtt-host)
            (( $# >= 2 )) || fail "valeur manquante après --mqtt-host"
            mqtt_host="$2"
            shift 2
            ;;
        --mqtt-port)
            (( $# >= 2 )) || fail "valeur manquante après --mqtt-port"
            mqtt_port="$2"
            shift 2
            ;;
        --api-url)
            (( $# >= 2 )) || fail "valeur manquante après --api-url"
            api_url="${2%/}"
            shift 2
            ;;
        --timeout)
            (( $# >= 2 )) || fail "valeur manquante après --timeout"
            timeout_s="$2"
            shift 2
            ;;
        --pump-duration-ms)
            (( $# >= 2 )) || fail "valeur manquante après --pump-duration-ms"
            pump_duration_ms="$2"
            shift 2
            ;;
        --confirm-safe-boot)
            confirm_safe_boot=true
            shift
            ;;
        --confirm-pump-flow)
            confirm_pump_flow=true
            shift
            ;;
        --confirm-light-output)
            confirm_light_output=true
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            fail "option inconnue: $1"
            ;;
    esac
done

[[ "$mode" == "read-only" || "$mode" == "smoke" || "$mode" == "endurance" ]] || \
    fail "--mode doit valoir read-only, smoke ou endurance"
[[ "$mqtt_port" == "" || "$mqtt_port" =~ ^[0-9]+$ ]] || fail "--mqtt-port doit être un entier"
[[ "$timeout_s" =~ ^[0-9]+([.][0-9]+)?$ ]] || fail "--timeout doit être un nombre positif"
[[ "$pump_duration_ms" =~ ^[0-9]+$ ]] || fail "--pump-duration-ms doit être un entier"
(( pump_duration_ms >= 100 && pump_duration_ms <= 3000 )) || \
    fail "--pump-duration-ms doit rester entre 100 et 3000"

if [[ "$mode" == "endurance" && "$without_light" == true ]]; then
    fail "le gate endurance M0 exige une source lumineuse physique"
fi

python_bin="$repo_root/.venv/bin/python"
secrets_file="$repo_root/backend/esp/firmware/include/secrets.h"
api_pid=""
api_log=""
broker_started=false
trap cleanup EXIT

info "Préflight logiciel et configuration firmware"
require_command curl
require_command nc
require_command rg
[[ -x "$python_bin" ]] || fail ".venv absente; exécuter make install"
[[ -f "$secrets_file" ]] || fail "secrets.h absent; copier secrets.example.h puis le renseigner"
if rg --quiet 'CHANGE_ME' "$secrets_file"; then
    fail "secrets.h contient encore CHANGE_ME"
fi

firmware_mqtt_host="$(sed -nE 's/^constexpr char MQTT_HOST\[\] = "([^"]+)";/\1/p' "$secrets_file")"
firmware_mqtt_port="$(sed -nE 's/^constexpr unsigned int MQTT_PORT = ([0-9]+);/\1/p' "$secrets_file")"
firmware_api_url="$(sed -nE 's/^constexpr char API_BASE_URL\[\] = "([^"]+)";/\1/p' "$secrets_file")"

[[ -n "$firmware_mqtt_host" ]] || fail "MQTT_HOST illisible dans secrets.h"
[[ -n "$firmware_mqtt_port" ]] || fail "MQTT_PORT illisible dans secrets.h"
[[ -n "$firmware_api_url" ]] || fail "API_BASE_URL illisible dans secrets.h"
if is_local_host "$firmware_mqtt_host"; then
    fail "MQTT_HOST du firmware doit être l'adresse LAN du serveur, pas localhost"
fi
if [[ "$firmware_api_url" =~ ^https?://(localhost|127\.0\.0\.1|\[::1\])([:/]|$) ]]; then
    fail "API_BASE_URL du firmware doit être accessible depuis l'ESP32"
fi
if [[ -z "$mqtt_port" ]]; then
    mqtt_port="$firmware_mqtt_port"
fi

printf 'Firmware -> MQTT %s:%s | API %s\n' \
    "$firmware_mqtt_host" \
    "$firmware_mqtt_port" \
    "$firmware_api_url"
printf 'Contrôle -> MQTT %s:%s | API %s\n' "$mqtt_host" "$mqtt_port" "$api_url"

if [[ "$flash" == true ]]; then
    info "Détection de la carte et flash du firmware de vérification"
    require_command make
    make firmware-ports
    make firmware-upload-verify
    sleep 5
fi

info "Disponibilité du broker MQTT"
if port_is_open "$mqtt_host" "$mqtt_port"; then
    printf 'Broker déjà joignable.\n'
else
    is_local_host "$mqtt_host" || fail "broker distant injoignable sur $mqtt_host:$mqtt_port"
    require_command docker
    docker info >/dev/null 2>&1 || fail "Docker n'est pas démarré"
    docker compose up -d mqtt
    broker_started=true

    for _attempt in {1..20}; do
        if port_is_open "$mqtt_host" "$mqtt_port"; then
            break
        fi
        sleep 1
    done
    port_is_open "$mqtt_host" "$mqtt_port" || fail "le broker MQTT n'écoute pas après 20 s"
fi

info "Disponibilité du backend"
if api_is_healthy; then
    printf 'Backend déjà joignable.\n'
else
    api_authority="${api_url#*://}"
    api_authority="${api_authority%%/*}"
    api_host="${api_authority%%:*}"
    api_port="8000"
    if [[ "$api_authority" == *:* ]]; then
        api_port="${api_authority##*:}"
    fi
    [[ "$api_port" =~ ^[0-9]+$ ]] || fail "port API invalide dans $api_url"
    is_local_host "$api_host" || fail "backend distant injoignable sur $api_url"

    api_log="$(mktemp "${TMPDIR:-/tmp}/plantai-api.XXXXXX")"
    "$python_bin" -m uvicorn backend.api.app:app \
        --host 0.0.0.0 \
        --port "$api_port" \
        >"$api_log" 2>&1 &
    api_pid=$!

    for _attempt in {1..30}; do
        if api_is_healthy; then
            break
        fi
        if ! kill -0 "$api_pid" >/dev/null 2>&1; then
            fail "le backend s'est arrêté pendant son démarrage"
        fi
        sleep 1
    done
    api_is_healthy || fail "le backend ne répond pas après 30 s"
fi

verifier=(
    "$python_bin"
    -m scripts.verify_m0
    --device-id "$device_id"
    --mqtt-host "$mqtt_host"
    --mqtt-port "$mqtt_port"
    --api-url "$api_url"
    --timeout "$timeout_s"
    --pump-duration-ms "$pump_duration_ms"
)

case "$mode" in
    read-only)
        info "Contrôle read-only: aucune commande d'actionnement"
        verifier+=(--validation-level hardware_read_only)
        if ! "${verifier[@]}"; then
            fail "contrôle read-only en échec; consulter le rapport data/reports/m0-hardware_read_only-*"
        fi
        printf '\nSUCCÈS: télémétries, caméra, MQTT et état sûr observés. Aucun actionneur testé.\n'
        ;;
    smoke)
        confirm_observation \
            "$confirm_safe_boot" \
            "Pompe et lumière sont-elles restées OFF au boot et au reset ?"
        confirm_actuation

        info "Smoke test: une impulsion pompe et un cycle logique lumière"
        verifier+=(
            --validation-level hardware_smoke
            --allow-actuation
            --pump-cycles 1
            --cycle-interval 0
            --light-hold-seconds 5
        )
        if ! "${verifier[@]}"; then
            fail "smoke test protocolaire en échec; consulter data/reports/m0-hardware_smoke-*"
        fi

        confirm_observation "$confirm_pump_flow" "La pompe a-t-elle réellement débité sans fuite ?"
        if [[ "$without_light" == false ]]; then
            confirm_observation \
                "$confirm_light_output" \
                "La lampe a-t-elle répondu à ON 20 %, puis OFF ?"
            printf '\nSUCCÈS: smoke test électrique, protocolaire et physique confirmé.\n'
        else
            printf '\nSUCCÈS PARTIEL: pompe confirmée; GPIO47 testé logiquement, sans lampe physique.\n'
        fi
        ;;
    endurance)
        [[ "$confirm_safe_boot" == true ]] || fail "ajouter --confirm-safe-boot"
        [[ "$confirm_pump_flow" == true ]] || fail "ajouter --confirm-pump-flow après un smoke test observé"
        [[ "$confirm_light_output" == true ]] || fail "ajouter --confirm-light-output après un smoke test observé"
        confirm_actuation

        info "Gate M0: 20 cycles pompe, cycle lumière et observation pendant 1 h"
        verifier+=(
            --validation-level hardware_protocol
            --allow-actuation
            --pump-cycles 20
            --cycle-interval 10
            --light-hold-seconds 5
            --monitor-seconds 3600
            --confirm-safe-boot
            --confirm-pump-flow
            --confirm-light-output
        )
        if ! "${verifier[@]}"; then
            fail "gate M0 en échec; consulter data/reports/m0-hardware_protocol-*"
        fi
        printf '\nSUCCÈS: tous les gates matériels et protocolaires M0 sont satisfaits.\n'
        ;;
esac
