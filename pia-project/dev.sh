#!/usr/bin/env bash
# Run Khoj locally for our PIA work (macOS).
#   ./pia-project/dev.sh          start everything (installs anything missing on the first run)
#   ./pia-project/dev.sh logs     follow the Khoj server logs
#   ./pia-project/dev.sh stop     stop Khoj
#   ./pia-project/dev.sh reset    stop Khoj and delete all its data
set -euo pipefail
source "$(cd "$(dirname "$0")" && pwd)/setup.sh"
cd "$REPO_ROOT"

case "${1:-up}" in
  up)    main ;;
  logs)  compose logs -f server ;;
  stop)  compose down ;;
  reset) compose down -v ;;
  *)     echo "Usage ./pia-project/dev.sh [up|logs|stop|reset]" >&2; exit 1 ;;
esac
