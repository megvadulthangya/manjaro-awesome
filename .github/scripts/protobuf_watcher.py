#!/usr/bin/env python3
"""Protobuf Watcher entry point - instantiates Switch and runs watch()."""

import logging
import sys
from pathlib import Path

script_dir = Path(__file__).parent
sys.path.insert(0, str(script_dir))

try:
    from modules.common.config_loader import ConfigLoader
    from modules.switch import Switch
except ImportError as exc:
    logging.error(f"Failed to import modules: {exc}")
    sys.exit(1)

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


def main() -> int:
    try:
        repo_root = ConfigLoader.get_repo_root()
    except RuntimeError as exc:
        logger.error(f"Cannot determine repo root: {exc}")
        return 1

    switch = Switch(repo_root)
    return switch.watch()


if __name__ == "__main__":
    sys.exit(main())
