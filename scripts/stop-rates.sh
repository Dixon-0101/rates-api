#!/bin/bash
# Detiene la API de tasas. El historial (volumen rates_data) se conserva.
# Con "source" se relanza en un proceso aparte: así un error no cierra la terminal (ni la sesión SSH).
if [[ "${BASH_SOURCE[0]}" != "$0" ]]; then
  bash "${BASH_SOURCE[0]}" "$@"
  return $?
fi
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
echo "🛑 Deteniendo contenedores..."
docker compose down
echo "✅ Detenido (el historial de tasas se conserva)"
