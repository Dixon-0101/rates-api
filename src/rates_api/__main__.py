"""
Punto de entrada.

    python -m rates_api serve                       API HTTP
    python -m rates_api collect                     lee el BCV cada BCV_INTERVAL_S
    python -m rates_api import-xls --files a.xls    carga los .xls históricos del BCV
"""

import argparse
import asyncio
import logging
import os
import sys
from pathlib import Path

import uvicorn

from rates_api.bootstrap import Container, build_api, build_container
from rates_api.config.invalid_settings import InvalidSettings
from rates_api.config.settings import Settings
from rates_api.infrastructure.bcv.bcv_xls_reader import BcvXlsReader

logger = logging.getLogger("rates_api")
EXIT_FAILURE = 1


def main() -> None:
    args = _parse_args()
    try:
        settings = Settings.from_env(os.environ, require_tokens=args.action == "serve")
    except InvalidSettings as error:
        sys.stderr.write(f"Fatal error: {error}\n")
        sys.exit(EXIT_FAILURE)
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    container = build_container(settings)
    if args.action == "serve":
        uvicorn.run(build_api(settings, container), host=settings.host, port=settings.port, log_level="warning")
        return
    runners = {"collect": _collect, "import-xls": lambda c: _import_xls(c, args.files)}
    asyncio.run(_with_database(container, runners[args.action]))


async def _with_database(container: Container, action) -> None:
    await container.pool.open()
    try:
        await container.migrations.run()
        await action(container)
    finally:
        await container.pool.close()


async def _collect(container: Container) -> None:
    logger.info("Collecting BCV rates")
    await container.collector.run_forever()


async def _import_xls(container: Container, files: list[str]) -> None:
    reader = BcvXlsReader()
    for name in files:
        publications = reader.read(Path(name))
        new_rows = await container.importer.run(publications)
        logger.info("%s: %d sheets, %d new rows", name, len(publications), new_rows)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="rates_api", description="API de la tasa oficial del BCV")
    parser.add_argument("action", choices=["serve", "collect", "import-xls"])
    parser.add_argument("--files", nargs="*", default=[], help="import-xls: los .xls del BCV")
    return parser.parse_args()


if __name__ == "__main__":
    main()
