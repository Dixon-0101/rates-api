import logging
import re
from pathlib import Path

from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool

logger = logging.getLogger(__name__)

MIGRATION_FILE = re.compile(r"^\d+_[\w-]+\.sql$")
# Candado fijo: si arrancan la API y el recolector a la vez, solo uno migra.
MIGRATIONS_LOCK_ID = 727_101


class MigrationRunner:
    """Aplica en orden, una sola vez y cada una en su transacción, los .sql de la carpeta de migraciones."""

    def __init__(self, pool: AsyncConnectionPool, directory: Path) -> None:
        self._pool = pool
        self._directory = directory

    async def run(self) -> None:
        async with self._pool.connection() as connection:
            await connection.execute("SELECT pg_advisory_lock(%s)", (MIGRATIONS_LOCK_ID,))
            try:
                await self._apply_pending(connection)
            finally:
                await connection.execute("SELECT pg_advisory_unlock(%s)", (MIGRATIONS_LOCK_ID,))

    async def _apply_pending(self, connection: AsyncConnection) -> None:
        await connection.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations (name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())"
        )
        await connection.commit()
        cursor = await connection.execute("SELECT name FROM schema_migrations")
        applied = {row[0] for row in await cursor.fetchall()}
        for path in sorted(self._directory.iterdir()):
            if MIGRATION_FILE.match(path.name) and path.name not in applied:
                await self._apply(connection, path)

    @staticmethod
    async def _apply(connection: AsyncConnection, path: Path) -> None:
        async with connection.transaction():
            await connection.execute(path.read_text(encoding="utf-8"))
            await connection.execute("INSERT INTO schema_migrations (name) VALUES (%s)", (path.name,))
        logger.info("Migration applied: %s", path.name)
