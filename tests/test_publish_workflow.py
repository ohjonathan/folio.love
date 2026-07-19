"""Regression contract for the PyPI publish workflow (.github/workflows/publish.yml).

Two groups:

* **Helper unit tests** exercise ``.github/scripts/check_release_tag.py`` directly
  (format validation, exact tag/version match, and the process exit code that
  actually gates the workflow job).
* **Structural contract** parses the workflow YAML and asserts the hardening
  invariants with parsed-object equality/identity rather than fragile substring
  matching.

All tests are deterministic and credential-free; nothing here runs the live
publishing workflow.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
HELPER_PATH = REPO_ROOT / ".github" / "scripts" / "check_release_tag.py"
PUBLISH_YML = REPO_ROOT / ".github" / "workflows" / "publish.yml"
TESTS_YML = REPO_ROOT / ".github" / "workflows" / "tests.yml"
REPO_PYPROJECT = REPO_ROOT / "pyproject.toml"


def _load_helper():
    spec = importlib.util.spec_from_file_location("check_release_tag", HELPER_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # defensive: stable identity across tests
    spec.loader.exec_module(module)
    return module


helper = _load_helper()


# --------------------------------------------------------------------------- #
# Group A — helper unit tests                                                  #
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "tag, valid",
    [
        ("v1.7.0", True),
        ("v1.8.0-rc1", True),
        ("v1.8.0.post1", True),
        ("v10.20.30", True),
        ("main", False),
        ("", False),
        ("1.7.0", False),
        ("vfoo", False),
        ("v1.7", False),
        ("v1.7.0\nevil=x", False),  # embedded newline must not be accepted
    ],
)
def test_is_valid_tag_format(tag, valid):
    assert helper.is_valid_tag_format(tag) is valid


def test_check_passes_on_exact_match():
    # No exception == pass.
    helper.check("v1.7.0", "1.7.0")


@pytest.mark.parametrize(
    "tag, version",
    [
        ("v1.8.0", "1.7.0"),  # version mismatch
        ("main", "1.7.0"),    # malformed / branch-like
        ("", "1.7.0"),        # empty
        ("1.7.0", "1.7.0"),   # missing 'v' prefix
    ],
)
def test_check_rejects(tag, version):
    with pytest.raises(ValueError):
        helper.check(tag, version)


def test_read_project_version_from_tmp(tmp_path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[project]\nname = "x"\nversion = "9.9.9"\n', encoding="utf-8")
    assert helper.read_project_version(pyproject) == "9.9.9"


def test_read_project_version_from_repo_roundtrips():
    # Do not hard-code the current version: assert the real pyproject version is
    # a well-formed tag body that matches itself through the guard.
    version = helper.read_project_version(REPO_PYPROJECT)
    assert isinstance(version, str) and version
    assert helper.is_valid_tag_format(f"v{version}")
    helper.check(f"v{version}", version)  # must not raise


def test_main_exit_codes(monkeypatch, tmp_path):
    """main() must translate validation outcomes into the exit codes GHA gates on."""
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[project]\nname = "x"\nversion = "9.9.9"\n', encoding="utf-8")
    monkeypatch.setenv("PYPROJECT_PATH", str(pyproject))

    monkeypatch.setenv("RELEASE_TAG", "v9.9.9")
    assert helper.main() == 0  # exact match -> build may proceed

    monkeypatch.setenv("RELEASE_TAG", "v1.0.0")
    assert helper.main() == 1  # mismatch -> job fails before build

    monkeypatch.setenv("RELEASE_TAG", "main")
    assert helper.main() == 1  # branch-like -> job fails before build

    monkeypatch.delenv("RELEASE_TAG", raising=False)
    assert helper.main() == 1  # missing input -> job fails before build


# --------------------------------------------------------------------------- #
# Group B — structural workflow contract                                      #
# --------------------------------------------------------------------------- #
def _load_workflow(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _on(wf: dict) -> dict:
    # YAML 1.1: PyYAML parses the bare key ``on`` as the boolean True.
    return wf[True] if True in wf else wf["on"]


def _steps(wf: dict) -> list:
    return wf["jobs"]["publish"]["steps"]


def _find(steps: list, pred):
    return next(s for s in steps if pred(s))


def _index(steps: list, pred) -> int:
    return next(i for i, s in enumerate(steps) if pred(s))


def _is_checkout(s):
    return str(s.get("uses", "")).startswith("actions/checkout")


def _is_guard(s):
    # Match the step that *invokes* the guard script, not one that merely names it
    # in a comment (the resolve step references it in a "keep in sync" note).
    return any(
        line.strip().startswith("python") and "check_release_tag.py" in line
        for line in str(s.get("run", "")).splitlines()
    )


def _is_install(s):
    return "pip install" in str(s.get("run", ""))


def _is_build(s):
    return "python -m build" in str(s.get("run", ""))


def _is_publish(s):
    return str(s.get("uses", "")).startswith("pypa/gh-action-pypi-publish")


@pytest.fixture(scope="module")
def wf():
    return _load_workflow(PUBLISH_YML)


def test_tag_push_trigger_retained(wf):
    assert "v*" in _on(wf)["push"]["tags"]


def test_workflow_dispatch_requires_string_tag_input(wf):
    tag_input = _on(wf)["workflow_dispatch"]["inputs"]["tag"]
    assert tag_input["required"] is True
    assert tag_input["type"] == "string"


def test_least_privilege_permissions(wf):
    # Exact equality also discharges "no broad write permissions".
    assert wf["jobs"]["publish"]["permissions"] == {
        "contents": "read",
        "id-token": "write",
    }


def test_per_tag_concurrency_without_cancellation(wf):
    concurrency = wf["concurrency"]
    group = concurrency["group"]
    assert concurrency["cancel-in-progress"] is False
    assert group.startswith("publish-")
    # Resolved from event context (works for both push and dispatch)...
    assert "github.event.inputs.tag" in group
    assert "github.ref_name" in group
    # ...never from steps.* (invalid in the concurrency context; would fail at runtime).
    assert "steps." not in group


def test_run_name_shows_requested_tag(wf):
    assert "github.event.inputs.tag" in wf["run-name"]


def test_checkout_targets_resolved_tag_not_default_ref(wf):
    checkout = _find(_steps(wf), _is_checkout)
    assert checkout["with"]["ref"] == "refs/tags/${{ steps.resolve.outputs.tag }}"


def test_guard_is_wired_to_resolved_tag(wf):
    guard = _find(_steps(wf), _is_guard)
    assert "steps.resolve.outputs.tag" in guard["env"]["RELEASE_TAG"]


def test_version_guard_runs_before_tooling_build_and_publish(wf):
    steps = _steps(wf)
    resolve_i = _index(steps, lambda s: s.get("id") == "resolve")
    checkout_i = _index(steps, _is_checkout)
    guard_i = _index(steps, _is_guard)
    install_i = _index(steps, _is_install)
    build_i = _index(steps, _is_build)
    publish_i = _index(steps, _is_publish)
    assert resolve_i < checkout_i < guard_i < install_i < build_i < publish_i


def test_build_and_publish_cannot_run_after_validation_failure(wf):
    steps = _steps(wf)
    guard = _find(steps, _is_guard)
    # The guard must not be allowed to soft-fail.
    assert guard.get("continue-on-error") is not True
    # Build/publish must not re-enable themselves on failure.
    for step in (_find(steps, _is_build), _find(steps, _is_publish)):
        cond = str(step.get("if", ""))
        assert "always()" not in cond
        assert "failure()" not in cond
        assert "cancelled()" not in cond


def test_publish_step_has_no_skip_existing(wf):
    publish = _find(_steps(wf), _is_publish)
    assert "skip-existing" not in (publish.get("with") or {})


def test_no_environment_added(wf):
    assert "environment" not in wf["jobs"]["publish"]


@pytest.mark.parametrize("path", [PUBLISH_YML, TESTS_YML])
def test_workflow_files_are_valid_yaml(path):
    # Validates YAML *syntax* (not the GitHub Actions schema) since actionlint is
    # not an established dependency in this repo.
    assert isinstance(yaml.safe_load(path.read_text(encoding="utf-8")), dict)
