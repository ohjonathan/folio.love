"""Release metadata contracts for the v1.8.0 package."""

from pathlib import Path
try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 compatibility
    import tomli as tomllib

import folio


def test_v1_8_release_metadata_and_base_dependency_floors():
    project = tomllib.loads(
        (Path(__file__).parents[1] / "pyproject.toml").read_text(encoding="utf-8")
    )["project"]

    assert project["version"] == "1.8.0"
    assert folio.__version__ == "1.8.0"
    assert "markitdown[pptx]>=0.1" in project["dependencies"]
    assert "anthropic>=0.114.0" in project["dependencies"]
