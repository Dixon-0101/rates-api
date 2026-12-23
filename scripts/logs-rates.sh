#!/bin/bash
# Logs en vivo del recolector y de la API. Uso: ./scripts/logs-rates.sh [líneas]
# Con "source" se relanza en un proceso aparte: así un error no cierra la terminal (ni la sesión SSH).
if [[ "${BASH_SOURCE[0]}" != "$0" ]]; then
  bash "${BASH_SOURCE[0]}" "$@"
  return $?
fi
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
docker compose logs -f --tail "${1:-100}" collector api
