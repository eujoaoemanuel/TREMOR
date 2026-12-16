"""Entry point: ``python -m tremor``."""

from __future__ import annotations

import logging
import sys

from .config import Config, ConfigError


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s | %(message)s",
    )
    try:
        config = Config.from_env()
    except ConfigError as exc:
        sys.exit(f"\nTremor can't start: {exc}\n")

    from .bot import run  # imported late so a bad .env fails fast and readably

    run(config)


if __name__ == "__main__":
    main()
