#!/usr/bin/env bash
# One-command local setup for Khoj with a local LLM through Ollama (macOS only).
# Installs what is missing, starts Docker and Ollama, downloads the model,
# configures and starts Khoj, then checks that it works. Safe to re-run.
# When the Mac could be set up in more than one way, it asks.
#
# Options (environment variables)
#   MODEL=llama3.2:3b         use this Ollama model instead of choosing one
#   INSTALL_WITH=brew         install missing apps with Homebrew (or "official")
#   ASSUME_DEFAULTS=1         never ask, always take the default answer
#   NO_OPEN=1                 do not open the browser at the end
#   DRY_RUN=1                 print install and start commands instead of running them

set -euo pipefail

# The repository root, found from this file's own location (works when sourced too).
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

MODEL="${MODEL:-}"
INSTALL_WITH="${INSTALL_WITH:-}"
APPS_DIR="${APPS_DIR:-/Applications}"
DEFAULT_MODEL="gemma3:4b"
SMALL_MODEL="llama3.2:3b"
SERVICES=(database sandbox search server)
KHOJ_PORT=42110
KHOJ_URL="http://localhost:$KHOJ_PORT"
OLLAMA_URL="http://localhost:11434"
COMPOSE_FILE="docker-compose.yml"
DOCKER_APP="$APPS_DIR/Docker.app"
ORBSTACK_APP="$APPS_DIR/OrbStack.app"
OLLAMA_APP="$APPS_DIR/Ollama.app"

# Find tools even when this terminal has no PATH set up for them yet.
for dir in /opt/homebrew/bin /usr/local/bin "$HOME/.orbstack/bin" \
           "$DOCKER_APP/Contents/Resources/bin" "$OLLAMA_APP/Contents/Resources"; do
  case ":$PATH:" in *":$dir:"*) ;; *) PATH="$PATH:$dir" ;; esac
done
export PATH

say()  { printf '\n==> %s\n' "$*"; }
info() { printf '    %s\n' "$*"; }
skip() { printf '    already done, skipping (%s)\n' "$*"; }
warn() { printf '    WARNING %s\n' "$*"; }
die()  { printf '\nERROR %s\n' "$*" >&2; exit 1; }
run()  { if [ -n "${DRY_RUN:-}" ]; then printf '    [dry-run] %s\n' "$*"; else "$@"; fi; }
interactive() { [ -t 0 ] && [ -z "${ASSUME_DEFAULTS:-}" ]; }

# choose "question" option1 option2 ...   prints the chosen option, the first one is the default
choose() {
  local question=$1 answer i opt
  shift
  if ! interactive; then echo "$1"; return; fi
  while true; do
    printf '    %s\n' "$question" >&2
    i=1
    for opt in "$@"; do printf '      %d) %s\n' "$i" "$opt" >&2; i=$((i + 1)); done
    printf '    choose 1-%d [1] ' "$#" >&2
    read -r answer || answer=""
    answer=${answer:-1}
    if [[ "$answer" =~ ^[0-9]+$ ]] && [ "$answer" -ge 1 ] && [ "$answer" -le "$#" ]; then
      eval "echo \"\${$answer}\""
      return
    fi
    printf '    please enter a number from 1 to %d\n' "$#" >&2
  done
}

# confirm "question" y|n   the second argument is the default answer
confirm() {
  local question=$1 default=$2 answer hint="y/N"
  [ "$default" = y ] && hint="Y/n"
  if ! interactive; then [ "$default" = y ]; return; fi
  printf '    %s [%s] ' "$question" "$hint" >&2
  read -r answer || answer=""
  case "${answer:-$default}" in y|Y|yes|YES) return 0 ;; *) return 1 ;; esac
}

# Wait until a URL answers, or give up after the given number of seconds.
wait_for() {
  local url=$1 timeout=$2 waited=0
  until curl -s -o /dev/null "$url"; do
    sleep 2
    waited=$((waited + 2))
    if [ "$waited" -ge "$timeout" ]; then return 1; fi
    if [ $((waited % 60)) -eq 0 ]; then info "still waiting ($((waited / 60)) min)"; fi
  done
  return 0
}

has() { command -v "$1" >/dev/null 2>&1; }

# Docker Compose, with a fallback to the binary bundled in Docker Desktop.
compose() {
  if docker compose version >/dev/null 2>&1; then
    docker compose "$@"
  elif [ -x "$DOCKER_APP/Contents/Resources/cli-plugins/docker-compose" ]; then
    "$DOCKER_APP/Contents/Resources/cli-plugins/docker-compose" "$@"
  elif has docker-compose; then
    docker-compose "$@"
  else
    die "Docker Compose was not found. Reinstall Docker Desktop and run this script again."
  fi
}

check_system() {
  [ "$(uname -s)" = "Darwin" ] || die "This script supports macOS only."
  [ -f "$COMPOSE_FILE" ] || die "Could not find $COMPOSE_FILE. Run this script from inside the khoj-pia repository."
  local free_gb
  free_gb=$(( $(df -k . | awk 'NR == 2 {print $4}') / 1048576 ))
  if [ "$free_gb" -lt 10 ]; then
    warn "only ${free_gb} GB of free disk space, about 10 GB is needed on the first run"
    confirm "Continue anyway?" y || die "Stopped. Free up some disk space and run this script again."
  fi
}

choose_model() {
  if [ -z "$MODEL" ]; then
    local ram_gb
    ram_gb=$(( $(sysctl -n hw.memsize) / 1073741824 ))
    if [ "$ram_gb" -lt 12 ]; then
      info "this Mac has ${ram_gb} GB of RAM, a smaller model may be needed"
      MODEL="$(choose "Which model should Khoj use?" \
        "$SMALL_MODEL (smaller, better for less RAM)" \
        "$DEFAULT_MODEL (our default, needs more RAM)")"
      MODEL="${MODEL%% *}"
    else
      MODEL="$DEFAULT_MODEL"
    fi
  fi
  [[ "$MODEL" == *:* ]] || MODEL="$MODEL:latest"   # Ollama lists untagged models as name:latest
  info "using model $MODEL"
}

# Ask once how to install missing apps. Homebrew is the default when it is available.
choose_install_method() {
  case "$INSTALL_WITH" in
    brew|official) ;;
    "")
      if has brew; then
        case "$(choose "How should missing apps be installed?" "Homebrew" "official installers from the vendors")" in
          Homebrew) INSTALL_WITH=brew ;;
          *) INSTALL_WITH=official ;;
        esac
      else
        INSTALL_WITH=official
      fi
      ;;
    *) die "INSTALL_WITH must be 'brew' or 'official', got '$INSTALL_WITH'." ;;
  esac
  if [ "$INSTALL_WITH" = brew ] && ! has brew; then
    info "Homebrew is not installed, using the official installers instead"
    INSTALL_WITH=official
  fi
  info "installing with $INSTALL_WITH"
}

install_docker_desktop() {
  choose_install_method
  if [ "$INSTALL_WITH" = brew ]; then
    run brew install --cask docker-desktop
    info "accepting the Docker license (your Mac password may be asked)"
    run sudo "$DOCKER_APP/Contents/MacOS/install" --accept-license --user="$USER"
  else
    local arch tmp
    arch="$(uname -m)"
    [ "$arch" = arm64 ] || arch=amd64
    tmp="$(mktemp -d)"
    info "downloading Docker Desktop for $arch (about 600 MB)"
    run curl -fL --progress-bar -o "$tmp/Docker.dmg" "https://desktop.docker.com/mac/main/$arch/Docker.dmg"
    info "installing Docker Desktop (your Mac password may be asked)"
    run sudo hdiutil attach -nobrowse -quiet -mountpoint "$tmp/mnt" "$tmp/Docker.dmg"
    run sudo "$tmp/mnt/Docker.app/Contents/MacOS/install" --accept-license --user="$USER"
    run sudo hdiutil detach -quiet "$tmp/mnt"
    rm -rf "$tmp"
  fi
}

# Space separated list of Docker runtimes installed on this Mac.
docker_runtimes() {
  local list=""
  [ -d "$DOCKER_APP" ] && list="$list docker-desktop"
  [ -d "$ORBSTACK_APP" ] && list="$list orbstack"
  has colima && list="$list colima"
  echo "$list"
}

use_context() {
  has docker && docker context inspect "$1" >/dev/null 2>&1 && run docker context use "$1" >/dev/null
  return 0
}

start_runtime() {
  case "$1" in
    docker-desktop) use_context desktop-linux; run open -a "$DOCKER_APP" ;;
    orbstack)       use_context orbstack; run open -a "$ORBSTACK_APP" ;;
    colima)         run colima start ;;
  esac
  [ -n "${DRY_RUN:-}" ] && return 0
  local waited=0
  until docker info >/dev/null 2>&1; do
    sleep 3
    waited=$((waited + 3))
    if [ "$waited" -eq 30 ]; then info "still starting. If a Docker window opened, finish its screens."; fi
    if [ $((waited % 60)) -eq 0 ]; then info "still waiting for Docker ($((waited / 60)) min)"; fi
    if [ "$waited" -ge 600 ]; then die "Docker did not start within 10 minutes. Open it manually, then run this script again."; fi
  done
  return 0
}

ensure_docker() {
  say "Checking Docker"
  if has docker && docker info >/dev/null 2>&1; then
    skip "Docker is running"
    return
  fi
  local runtimes runtime
  runtimes="$(docker_runtimes)"
  if [ -z "$runtimes" ]; then
    info "no Docker runtime found, installing Docker Desktop"
    install_docker_desktop
    runtimes="docker-desktop"
  fi
  # shellcheck disable=SC2086
  set -- $runtimes
  runtime=$1
  if [ "$#" -gt 1 ]; then
    runtime="$(choose "Several Docker runtimes are installed. Which one should run Khoj?" "$@")"
  fi
  [ "$runtime" = colima ] && warn "with Colima, Khoj may not reach Ollama on your Mac. Docker Desktop or OrbStack is recommended."
  info "starting $runtime"
  start_runtime "$runtime"
}

install_ollama() {
  choose_install_method
  if [ "$INSTALL_WITH" = brew ]; then
    run brew install ollama
  else
    local tmp
    tmp="$(mktemp -d)"
    info "downloading Ollama"
    run curl -fL --progress-bar -o "$tmp/Ollama.zip" "https://ollama.com/download/Ollama-darwin.zip"
    run ditto -x -k "$tmp/Ollama.zip" "$tmp"
    if [ -w "$APPS_DIR" ]; then
      run mv "$tmp/Ollama.app" "$APPS_DIR/"
    else
      run sudo mv "$tmp/Ollama.app" "$APPS_DIR/"
    fi
    rm -rf "$tmp"
  fi
}

start_ollama() {
  if [ -d "$OLLAMA_APP" ]; then
    run open -a "$OLLAMA_APP"
  elif has brew && brew list --formula ollama >/dev/null 2>&1; then
    run brew services start ollama
  elif [ -n "${DRY_RUN:-}" ]; then
    info "[dry-run] nohup ollama serve &"
  else
    nohup ollama serve >"${TMPDIR:-/tmp}/ollama.log" 2>&1 &
  fi
  [ -n "${DRY_RUN:-}" ] && return 0
  if ! wait_for "$OLLAMA_URL" 30; then
    # The app can take a while on its first launch. Fall back to running the server directly.
    nohup ollama serve >"${TMPDIR:-/tmp}/ollama.log" 2>&1 &
    wait_for "$OLLAMA_URL" 60 || die "Ollama did not start. Run 'ollama serve' in another terminal and try again."
  fi
}

ensure_ollama() {
  say "Checking Ollama"
  if has ollama; then
    skip "Ollama is installed"
  else
    install_ollama
  fi
  if curl -s "$OLLAMA_URL" 2>/dev/null | grep -q "Ollama"; then
    skip "Ollama is running"
  elif curl -s -o /dev/null "$OLLAMA_URL"; then
    die "Port 11434 is used by another program, not Ollama. Stop that program and run this script again."
  else
    info "starting Ollama"
    start_ollama
  fi

  say "Checking model $MODEL"
  if ollama list 2>/dev/null | awk 'NR > 1 {print $1}' | grep -qx "$MODEL"; then
    skip "$MODEL is downloaded"
  else
    run ollama pull "$MODEL"
  fi
}

configure_compose() {
  say "Configuring $COMPOSE_FILE to use Ollama with $MODEL"
  local backup
  backup="$(mktemp)"
  cp "$COMPOSE_FILE" "$backup"
  sed -i '' -E \
    -e 's|^([[:space:]]*)#[[:space:]]*- OPENAI_BASE_URL=http://host\.docker\.internal:11434/v1/|\1- OPENAI_BASE_URL=http://host.docker.internal:11434/v1/|' \
    -e "s|^([[:space:]]*)#?[[:space:]]*- KHOJ_DEFAULT_CHAT_MODEL=.*|\\1- KHOJ_DEFAULT_CHAT_MODEL=$MODEL|" \
    "$COMPOSE_FILE"
  if ! { grep -q '^[[:space:]]*- OPENAI_BASE_URL=http://host.docker.internal:11434/v1/' "$COMPOSE_FILE" \
      && grep -q "^[[:space:]]*- KHOJ_DEFAULT_CHAT_MODEL=$MODEL\$" "$COMPOSE_FILE"; }; then
    cp "$backup" "$COMPOSE_FILE"
    rm -f "$backup"
    die "Could not update $COMPOSE_FILE automatically. Ask the team for help."
  fi
  if cmp -s "$backup" "$COMPOSE_FILE"; then
    skip "$COMPOSE_FILE already uses $MODEL"
  else
    info "updated $COMPOSE_FILE"
  fi
  rm -f "$backup"
}

start_khoj() {
  say "Starting Khoj (${SERVICES[*]})"
  if [ -z "$(compose ps -q --status running server 2>/dev/null)" ] && lsof -nP -iTCP:"$KHOJ_PORT" -sTCP:LISTEN >/dev/null 2>&1; then
    die "Port $KHOJ_PORT is already used by another program ($(lsof -nP -iTCP:"$KHOJ_PORT" -sTCP:LISTEN | awk 'NR == 2 {print $1}')). Stop it and run this script again."
  fi
  run compose up -d "${SERVICES[@]}"
  [ -n "${DRY_RUN:-}" ] && return 0
  info "waiting for Khoj at $KHOJ_URL (the first start can take several minutes)"
  wait_for "$KHOJ_URL" 600 || die "Khoj did not respond within 10 minutes. Check the logs with './pia-project/dev.sh logs'."
}

registered_models() {
  compose exec -T database psql -U postgres -d postgres -Atc "select name from database_chatmodel;" 2>/dev/null || true
}

verify_khoj() {
  say "Checking that Khoj works"
  [ -n "${DRY_RUN:-}" ] && { info "[dry-run] skipping checks"; return 0; }

  if compose exec -T server curl -s --max-time 10 http://host.docker.internal:11434/api/tags 2>/dev/null | grep -q "\"$MODEL\""; then
    info "Khoj can reach Ollama and sees $MODEL"
  else
    die "Khoj cannot reach Ollama on your Mac. Check that Ollama is running, then run './pia-project/dev.sh reset' and this script again."
  fi

  local models others waited=0
  models="$(registered_models)"
  while ! printf '%s\n' "$models" | grep -qx "$MODEL"; do
    sleep 2
    waited=$((waited + 2))
    if [ "$waited" -ge 60 ]; then die "Khoj did not register $MODEL. Run './pia-project/dev.sh reset' and this script again."; fi
    models="$(registered_models)"
  done
  info "Khoj registered $MODEL"

  others="$(printf '%s\n' "$models" | grep -vx "$MODEL" | tr '\n' ' ' || true)"
  if [ -n "${others// /}" ]; then
    warn "Khoj still has models from an earlier run: $others"
    if confirm "Reset Khoj data so only $MODEL is used? This deletes chats and documents." n; then
      run compose down -v
      start_khoj
      verify_khoj
    fi
  fi
}

main() {
  cd "$REPO_ROOT"
  check_system
  choose_model
  ensure_docker
  ensure_ollama
  configure_compose
  start_khoj
  verify_khoj

  say "Khoj is ready at $KHOJ_URL"
  info "daily use   ./pia-project/dev.sh   (also: logs, stop, reset)"
  [ -n "${NO_OPEN:-}" ] || [ -n "${DRY_RUN:-}" ] || open "$KHOJ_URL"
}

# Run only when executed, so dev.sh and tests can reuse the functions.
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  main "$@"
fi
