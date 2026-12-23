#!/bin/bash
# Importa los .xls históricos del BCV que estén en ./bcv_xls (lo repetido se ignora).
# Uso: copiar los .xls a ./bcv_xls (sin paréntesis en el nombre) y correr ./scripts/import-xls.sh
# Con "source" se relanza en un proceso aparte: así un error no cierra la terminal (ni la sesión SSH).
if [[ "${BASH_SOURCE[0]}" != "$0" ]]; then
  bash "${BASH_SOURCE[0]}" "$@"
  return $?
fi
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
shopt -s nullglob
FILES=(bcv_xls/*.xls)
if [ ${#FILES[@]} -eq 0 ]; then
  echo "❎ No hay .xls en ./bcv_xls"
  exit 1
fi
# El contenedor corre sin privilegios (usuario "rates"): los .xls copiados como root suelen quedar legibles
# solo para root. Son datos públicos del BCV, así que se dejan legibles para todos.
chmod a+rX bcv_xls "${FILES[@]}"
CONTAINER_FILES=()
for file in "${FILES[@]}"; do CONTAINER_FILES+=("/bcv_xls/$(basename "$file")"); done
echo "📥 Importando ${#FILES[@]} archivo(s)..."
docker compose run --rm -v "$PWD/bcv_xls:/bcv_xls:ro" collector python -m rates_api import-xls --files "${CONTAINER_FILES[@]}"
echo "✅ Importación terminada"
