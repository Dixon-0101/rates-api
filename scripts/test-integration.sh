#!/bin/bash
# Corre las pruebas de integración contra un PostgreSQL desechable en Docker (se borra al terminar).
# Con "source" se relanza en un proceso aparte: así un error no cierra la terminal (ni la sesión SSH).
if [[ "${BASH_SOURCE[0]}" != "$0" ]]; then
  bash "${BASH_SOURCE[0]}" "$@"
  return $?
fi
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."

CONTAINER_NAME="rates-api-test-db"
POSTGRES_IMAGE="postgres:17.6-alpine3.21"
HOST_PORT=55435
PASSWORD="test-only"
MAX_WAIT_SECONDS=30

cleanup() {
  docker rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true
}
trap cleanup EXIT
cleanup

echo "🐘 Levantando PostgreSQL de pruebas..."
docker run -d --name "$CONTAINER_NAME" -e POSTGRES_PASSWORD="$PASSWORD" -e POSTGRES_DB=rates_test \
  -p "127.0.0.1:$HOST_PORT:5432" "$POSTGRES_IMAGE" >/dev/null
for _ in $(seq "$MAX_WAIT_SECONDS"); do
  if docker exec "$CONTAINER_NAME" pg_isready -U postgres -d rates_test >/dev/null 2>&1; then
    break
  fi
  sleep 1
done
# pg_isready puede responder durante el arranque inicial: una consulta real confirma que está listo.
until docker exec "$CONTAINER_NAME" psql -U postgres -d rates_test -c "SELECT 1" >/dev/null 2>&1; do sleep 1; done

echo "🧪 Corriendo pruebas de integración..."
TEST_DATABASE_URL="postgresql://postgres:$PASSWORD@127.0.0.1:$HOST_PORT/rates_test" \
  .venv/bin/python -m pytest -m integration -q "$@"
