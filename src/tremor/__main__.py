"""Entry point: ``python -m tremor``."""

from __future__ import annotations

import logging

from .bot import run
from .config import Config


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s | %(message)s",
    )
    run(Config.from_env())


if __name__ == "__main__":
    main()
