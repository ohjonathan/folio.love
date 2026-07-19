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
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

BASH = shutil.which("bash")
requires_bash = pytest.mark.skipif(BASH is None, reason="bash is required to run the resolver step")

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


def _is_sha_verify(s):
    return "git rev-parse HEAD" in str(s.get("run", ""))


def _is_setup_python(s):
    return str(s.get("uses", "")).startswith("actions/setup-python")


def _resolve_step(wf):
    return _find(_steps(wf), lambda s: s.get("id") == "resolve")


def _run_resolve(wf, env: dict, tmp_path: Path):
    """Execute the resolver step's actual shell under the given event env.

    Returns (exit_code, GITHUB_OUTPUT contents). This exercises the real workflow
    logic (not a reimplementation), so ref-identity behaviour is proven, not asserted
    against a copy.
    """
    gh_output = tmp_path / "gh_output"
    gh_summary = tmp_path / "gh_summary"
    gh_output.write_text("", encoding="utf-8")
    gh_summary.write_text("", encoding="utf-8")
    proc = subprocess.run(
        [BASH, "-c", _resolve_step(wf)["run"]],
        env={
            "PATH": os.environ.get("PATH", ""),
            "GITHUB_OUTPUT": str(gh_output),
            "GITHUB_STEP_SUMMARY": str(gh_summary),
            **env,
        },
        capture_output=True,
        text=True,
    )
    return proc, gh_output.read_text(encoding="utf-8")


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


def test_checkout_uses_immutable_event_commit_not_mutable_tag(wf):
    checkout = _find(_steps(wf), _is_checkout)
    ref = checkout["with"]["ref"]
    # Build the exact commit captured in the event, not the re-resolvable tag name.
    assert ref == "${{ github.sha }}"
    assert "refs/tags/" not in ref
    assert "steps.resolve.outputs.tag" not in ref
    assert "ref_name" not in ref


def test_sha_verification_runs_immediately_after_checkout_before_everything(wf):
    steps = _steps(wf)
    checkout_i = _index(steps, _is_checkout)
    sha_i = _index(steps, _is_sha_verify)
    setup_i = _index(steps, _is_setup_python)
    guard_i = _index(steps, _is_guard)
    install_i = _index(steps, _is_install)
    build_i = _index(steps, _is_build)
    publish_i = _index(steps, _is_publish)
    # Immediately after checkout, and before setup / guard / install / build / publish.
    assert sha_i == checkout_i + 1
    assert sha_i < setup_i < guard_i < install_i < build_i < publish_i


def test_sha_verification_inspects_github_sha_as_env(wf):
    step = _find(_steps(wf), _is_sha_verify)
    assert step["env"]["EXPECTED_SHA"] == "${{ github.sha }}"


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


def test_no_step_can_run_after_a_validation_failure(wf):
    steps = _steps(wf)
    # No validation step (ref/format resolver, SHA verification, version guard) may
    # soft-fail.
    for validator in (_resolve_step(wf), _find(steps, _is_sha_verify), _find(steps, _is_guard)):
        assert validator.get("continue-on-error") is not True
    # No step anywhere may re-enable itself after an upstream failure.
    for step in steps:
        cond = str(step.get("if", ""))
        assert "always()" not in cond
        assert "failure()" not in cond
        assert "cancelled()" not in cond


def test_publish_step_has_no_skip_existing(wf):
    publish = _find(_steps(wf), _is_publish)
    assert "skip-existing" not in (publish.get("with") or {})


def test_no_environment_added(wf):
    assert "environment" not in wf["jobs"]["publish"]


def test_resolver_is_first_step_and_inspects_ref_identity(wf):
    steps = _steps(wf)
    # The ref-identity/format resolver must run before checkout, build, and publish.
    assert steps[0].get("id") == "resolve"
    # It must inspect the ambient workflow identity as data via env vars.
    env = _resolve_step(wf)["env"]
    assert env["REF"] == "${{ github.ref }}"
    assert env["REF_NAME"] == "${{ github.ref_name }}"
    assert env["REF_TYPE"] == "${{ github.ref_type }}"
    assert env["INPUT_TAG"] == "${{ github.event.inputs.tag }}"


# --------------------------------------------------------------------------- #
# Group C — resolver behaviour (runs the actual step shell)                   #
# --------------------------------------------------------------------------- #
def _dispatch_env(ref, ref_name, ref_type, input_tag):
    return {
        "EVENT_NAME": "workflow_dispatch",
        "REF": ref,
        "REF_NAME": ref_name,
        "REF_TYPE": ref_type,
        "INPUT_TAG": input_tag,
    }


@requires_bash
def test_dispatch_from_main_fails(wf, tmp_path):
    proc, out = _run_resolve(
        wf, _dispatch_env("refs/heads/main", "main", "branch", "v1.8.0"), tmp_path
    )
    assert proc.returncode != 0
    assert "tag=" not in out


@requires_bash
def test_dispatch_from_other_branch_fails(wf, tmp_path):
    proc, out = _run_resolve(
        wf, _dispatch_env("refs/heads/feature/x", "feature/x", "branch", "v1.8.0"), tmp_path
    )
    assert proc.returncode != 0
    assert "tag=" not in out


@requires_bash
def test_dispatch_from_wrong_tag_fails(wf, tmp_path):
    proc, out = _run_resolve(
        wf, _dispatch_env("refs/tags/v1.8.1", "v1.8.1", "tag", "v1.8.0"), tmp_path
    )
    assert proc.returncode != 0
    assert "tag=" not in out


@requires_bash
def test_dispatch_empty_input_fails(wf, tmp_path):
    proc, out = _run_resolve(
        wf, _dispatch_env("refs/tags/v1.8.0", "v1.8.0", "tag", ""), tmp_path
    )
    assert proc.returncode != 0
    assert "tag=" not in out


@requires_bash
def test_dispatch_from_matching_tag_passes(wf, tmp_path):
    proc, out = _run_resolve(
        wf, _dispatch_env("refs/tags/v1.8.0", "v1.8.0", "tag", "v1.8.0"), tmp_path
    )
    assert proc.returncode == 0, proc.stderr
    assert "tag=v1.8.0" in out


@requires_bash
def test_tag_push_resolution_still_valid(wf, tmp_path):
    proc, out = _run_resolve(
        wf,
        {
            "EVENT_NAME": "push",
            "REF": "refs/tags/v1.8.0",
            "REF_NAME": "v1.8.0",
            "REF_TYPE": "tag",
            "INPUT_TAG": "",
        },
        tmp_path,
    )
    assert proc.returncode == 0, proc.stderr
    assert "tag=v1.8.0" in out


@requires_bash
def test_sha_verification_passes_on_match_and_fails_on_mismatch(wf, tmp_path):
    """Execute the actual SHA-verification shell against a real git HEAD."""
    git = shutil.which("git")
    if git is None:
        pytest.skip("git is required")
    repo = tmp_path / "repo"
    repo.mkdir()
    git_env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@t",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@t",
    }
    subprocess.run([git, "init", "-q"], cwd=repo, check=True, env=git_env)
    subprocess.run(
        [git, "commit", "-q", "--allow-empty", "-m", "init"], cwd=repo, check=True, env=git_env
    )
    head = subprocess.run(
        [git, "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True, env=git_env
    ).stdout.strip()

    script = _find(_steps(wf), _is_sha_verify)["run"]

    def run(expected_sha):
        return subprocess.run(
            [BASH, "-c", script],
            cwd=repo,
            env={
                "PATH": os.environ.get("PATH", ""),
                "EXPECTED_SHA": expected_sha,
                "GITHUB_STEP_SUMMARY": str(tmp_path / "summary"),
            },
            capture_output=True,
            text=True,
        )

    assert run(head).returncode == 0
    assert run("0" * 40).returncode != 0


@pytest.mark.parametrize("path", [PUBLISH_YML, TESTS_YML])
def test_workflow_files_are_valid_yaml(path):
    # Validates YAML *syntax* (not the GitHub Actions schema) since actionlint is
    # not an established dependency in this repo.
    assert isinstance(yaml.safe_load(path.read_text(encoding="utf-8")), dict)
