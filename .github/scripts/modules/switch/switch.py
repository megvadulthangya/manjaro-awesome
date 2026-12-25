"""
Switch Module - Protobuf version watcher.

Switch watches the Protobuf package version in Manjaro Testing. When it
changes, she asks Keymaker to bump the Compiz PKGBUILDs and asks Link to
push the changes so the existing Builder workflow rebuilds them.
"""

import logging
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple

from modules.keymaker import Keymaker
from modules.link import Link

logger = logging.getLogger(__name__)


class Switch:
    """Watch Protobuf and orchestrate Compiz rebuilds through Keymaker and Link."""

    TRACKING_DIR = ".build_tracking"
    TRACKING_FILE = "protobuf-version"
    COMPIZ_PACKAGES = (
        "compiz-easy-patch",
        "compiz-easy-patch-git",
    )

    def __init__(self, repo_root: Path):
        self.repo_root = repo_root
        self.keymaker = Keymaker(repo_root)
        self.link = Link(repo_root)
        self.tracking_file = repo_root / self.TRACKING_DIR / self.TRACKING_FILE

    def watch(self) -> int:
        """Check Protobuf, bump both Compiz packages when needed, and push."""
        logger.info("SWITCH_WATCH_START")

        current_version = self._query_protobuf_version()
        if not current_version:
            logger.error("SWITCH_ABORT reason=protobuf_version_unavailable")
            return 1

        logger.info(f"SWITCH_PROTOBUF_VERSION current={current_version}")

        previous_version = self._read_tracked_version()
        if previous_version is None:
            return self._initialize_baseline(current_version)
        if not previous_version:
            return 1

        if previous_version == current_version:
            logger.info(f"SWITCH_NO_CHANGE protobuf={current_version}")
            return 0

        logger.info(
            f"SWITCH_PROTOBUF_CHANGED previous={previous_version} current={current_version}"
        )

        package_paths: List[Tuple[str, Path]] = []
        for package_name in self.COMPIZ_PACKAGES:
            pkgbuild_path = self.repo_root / package_name / "PKGBUILD"
            if not pkgbuild_path.is_file():
                logger.error(
                    f"SWITCH_ABORT reason=pkgbuild_missing package={package_name} "
                    f"path={pkgbuild_path}"
                )
                return 1
            package_paths.append((package_name, pkgbuild_path))

        bumped: List[Tuple[str, Path]] = []
        for package_name, pkgbuild_path in package_paths:
            if not self.keymaker.bump(
                pkgbuild_path,
                current_version,
                target_kind="protobuf",
                create_pending=False,
            ):
                logger.error(f"SWITCH_KEYMAKER_FAIL package={package_name}")
                return 1
            bumped.append((package_name, pkgbuild_path))

        if not self._write_tracked_version(current_version):
            logger.error("SWITCH_ABORT reason=tracking_write_failed")
            return 1

        # Keep the tracking state in the same PAT-authenticated commit as
        # the PKGBUILDs. Compiz is not a kernel module, so it uses no .pending
        # marker; the persisted Protobuf version prevents duplicate bumps.
        logger.info(f"SWITCH_KEYMAKER_COMPLETE packages={list(self.COMPIZ_PACKAGES)}")
        if not self.link.push(
            bumped,
            extra_paths=[self.tracking_file],
            commit_message=(
                f"[Keymaker -> Link] Compiz rebuild for Protobuf "
                f"{previous_version}->{current_version}"
            ),
        ):
            logger.error("SWITCH_LINK_PUSH_FAIL")
            return 1

        logger.info(
            f"SWITCH_WATCH_SUCCESS protobuf={previous_version}->{current_version} "
            f"packages={list(self.COMPIZ_PACKAGES)}"
        )
        return 0

    def _initialize_baseline(self, current_version: str) -> int:
        """Persist the first observed version without triggering a rebuild."""
        if not self._write_tracked_version(current_version):
            logger.error("SWITCH_BASELINE_FAIL reason=tracking_write_failed")
            return 1

        logger.info(f"SWITCH_BASELINE_SET protobuf={current_version}")
        if not self.link.push(
            [],
            extra_paths=[self.tracking_file],
            commit_message=f"[Switch -> Link] initialized Protobuf tracking: {current_version}",
        ):
            logger.error("SWITCH_BASELINE_PUSH_FAIL")
            return 1

        logger.info("SWITCH_BASELINE_PERSISTED")
        return 0

    def _query_protobuf_version(self) -> Optional[str]:
        """Return the repository version of Protobuf using pacman -Si."""
        try:
            result = subprocess.run(
                ["pacman", "-Si", "protobuf"],
                capture_output=True,
                text=True,
                check=False,
                timeout=30,
            )
        except subprocess.TimeoutExpired:
            logger.error("SWITCH_PACMAN_QUERY_TIMEOUT package=protobuf")
            return None
        except Exception as exc:
            logger.error(f"SWITCH_PACMAN_QUERY_EXCEPTION package=protobuf error={exc}")
            return None

        if result.returncode != 0:
            logger.error(
                "SWITCH_PACMAN_QUERY_FAIL package=protobuf "
                f"stderr={(result.stderr or '').strip()[:300]}"
            )
            return None

        for line in result.stdout.splitlines():
            key, separator, value = line.partition(":")
            if separator and key.strip() == "Version":
                version = value.strip()
                return version or None

        logger.error("SWITCH_PACMAN_VERSION_MISSING package=protobuf")
        return None

    def _read_tracked_version(self) -> Optional[str]:
        """Read the last Protobuf version successfully handled by Switch."""
        if not self.tracking_file.exists():
            return None

        try:
            version = self.tracking_file.read_text(encoding="utf-8").strip()
        except Exception as exc:
            logger.error(f"SWITCH_TRACKING_READ_FAIL error={exc}")
            return ""

        if not version:
            logger.error("SWITCH_TRACKING_READ_FAIL reason=empty_file")
            return ""
        return version

    def _write_tracked_version(self, version: str) -> bool:
        """Write the Protobuf version that has been persisted with the change."""
        try:
            self.tracking_file.parent.mkdir(parents=True, exist_ok=True)
            self.tracking_file.write_text(version + "\n", encoding="utf-8")
            return True
        except Exception as exc:
            logger.error(f"SWITCH_TRACKING_WRITE_FAIL error={exc}")
            return False
