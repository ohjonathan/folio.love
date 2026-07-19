"""Fail unless RELEASE_TAG exactly matches 'v' + [project].version of the checked-out tree.

The publish workflow (.github/workflows/publish.yml) checks out ``refs/tags/<tag>`` and
then runs this script against *that tree's* ``pyproject.toml``, so a PyPI publication is
bound to the exact version tag: publication is refused unless
``RELEASE_TAG == "v" + project_version``.

The workflow runs on Python 3.13, where ``tomllib`` is in the standard library
(the version is intentionally read with stdlib ``tomllib``). The ``tomli`` fallback
below exists only so the unit tests can import this module on the Python 3.10 CI leg,
mirroring ``tests/test_packaging.py``; it is dead code on the 3.13 publish runner.

Keep ``TAG_RE`` in sync with the bash pre-filter in publish.yml.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 unit-test leg only; the workflow runs on 3.13
    import tomli as tomllib

# A version tag: v followed by MAJOR.MINOR.PATCH, with an optional pre/post/dev
# suffix separated by '-' or '.' (e.g. v1.8.0, v1.8.0-rc1, v1.8.0.post1).
TAG_RE = re.compile(r"^v[0-9]+\.[0-9]+\.[0-9]+([-.][0-9A-Za-z.]+)?$")


def is_valid_tag_format(tag: str) -> bool:
    """Return True iff *tag* looks like a version tag (vMAJOR.MINOR.PATCH[...])."""
    return bool(TAG_RE.fullmatch(tag or ""))


def read_project_version(pyproject_path) -> str:
    """Return ``[project].version`` from *pyproject_path* (stdlib tomllib on 3.11+)."""
    data = tomllib.loads(Path(pyproject_path).read_text(encoding="utf-8"))
    return data["project"]["version"]


def check(tag: str, project_version: str) -> None:
    """Raise ValueError unless *tag* is well-formed and equals 'v' + *project_version*."""
    if not is_valid_tag_format(tag):
        raise ValueError(
            f"refusing to publish: {tag!r} is not a version tag (expected vMAJOR.MINOR.PATCH)"
        )
    expected = f"v{project_version}"
    if tag != expected:
        raise ValueError(
            f"refusing to publish: tag {tag!r} != {expected!r} derived from pyproject.toml"
        )


def main() -> int:
    tag = os.environ.get("RELEASE_TAG", "")
    pyproject = Path(os.environ.get("PYPROJECT_PATH", "pyproject.toml"))
    try:
        version = read_project_version(pyproject)
        check(tag, version)
    except (ValueError, KeyError, OSError) as exc:  # ValueError also covers TOMLDecodeError
        print(f"::error::{exc}", file=sys.stderr)
        return 1
    print(f"OK: release tag {tag} matches pyproject version {version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
