"""Contract tests for the programmatic ``folio setup llm`` service."""

from __future__ import annotations

from pathlib import Path
import os
import stat
import subprocess
from types import SimpleNamespace

import pytest
import yaml

import folio.setup as setup_service
from folio.config import ENV_RECORD_TERMINATORS, FolioConfig
from folio.setup import (
    SetupPublicationError,
    SetupSecurityError,
    SetupStateError,
    SetupValidationError,
    apply_setup,
    prepare_setup,
)


DEFAULT_MODELS = {
    "anthropic": "claude-sonnet-5",
    "openai": "gpt-5.6-terra",
    "google": "gemini-3.5-flash",
}

_RECORD_TERMINATORS = sorted(ENV_RECORD_TERMINATORS, key=ord)
_INVALID_ENV_VALUE_MARKERS = ["\x00", *_RECORD_TERMINATORS]


def _default_model(provider: str) -> str:
    return DEFAULT_MODELS[provider]


def _prepare(tmp_path: Path, **kwargs):
    return prepare_setup(
        tmp_path / "folio.yaml",
        default_model_resolver=_default_model,
        **kwargs,
    )


def _apply(plan, secret: str = "test-secret", **kwargs):
    kwargs.setdefault("skip_network_check", True)
    return apply_setup(plan, secret, **kwargs)


def _write_yaml(path: Path, value: dict) -> None:
    path.write_text(yaml.safe_dump(value, sort_keys=False), encoding="utf-8")


def _load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _git(directory: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(directory), *args],
        check=check,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def _init_git(directory: Path) -> None:
    _git(directory, "init", "-q")


def test_prepare_then_apply_creates_minimal_safe_config(tmp_path):
    plan = _prepare(tmp_path)

    assert not plan.config_path.exists()
    assert plan.profile_name == "default"
    assert plan.provider == "anthropic"
    assert plan.model == "claude-sonnet-5"
    assert plan.api_key_env == "ANTHROPIC_API_KEY"
    assert plan.base_url_env == ""
    assert plan.routed is True

    result = _apply(plan, "minimal-secret")

    config = _load_yaml(plan.config_path)
    assert config["env_file"] == ".folio.env"
    assert config["llm"]["profiles"]["default"] == {
        "provider": "anthropic",
        "model": "claude-sonnet-5",
        "api_key_env": "ANTHROPIC_API_KEY",
        "base_url_env": "",
    }
    assert config["llm"]["routing"]["default"]["primary"] == "default"
    assert plan.env_path.read_text(encoding="utf-8") == (
        "ANTHROPIC_API_KEY=minimal-secret\n"
    )
    assert plan.gitignore_path.read_text(encoding="utf-8") == "/.folio.env\n"
    assert stat.S_IMODE(plan.env_path.stat().st_mode) == 0o600
    assert result.changed_paths == (
        plan.gitignore_path,
        plan.config_path,
        plan.env_path,
    )
    assert "minimal-secret" not in repr(plan)
    assert "minimal-secret" not in repr(result)
    assert "minimal-secret" not in plan.config_path.read_text(encoding="utf-8")


def test_model_validation_uses_repr_safe_request_before_writes(tmp_path):
    endpoint = "https://gateway.example.test/v1"
    secret = "validation-secret"
    plan = _prepare(
        tmp_path,
        provider="openai",
        model="configured-model",
        base_url=endpoint,
    )
    captured = []

    def validate(request):
        captured.append(request)
        assert not request.api_key_env.startswith("validation-")
        return SimpleNamespace(outcome="available")

    result = apply_setup(plan, secret, model_validator=validate)

    assert result.network_check_skipped is False
    assert captured[0].api_key == secret
    assert captured[0].base_url == endpoint
    assert secret not in repr(captured[0])
    assert endpoint not in repr(captured[0])
    env_text = plan.env_path.read_text(encoding="utf-8")
    assert "OPENAI_API_KEY=validation-secret\n" in env_text
    assert "OPENAI_BASE_URL=https://gateway.example.test/v1\n" in env_text


def test_default_model_policy_resolver_is_loaded_lazily(tmp_path, monkeypatch):
    from folio.llm import model_policy

    calls = []

    def resolve(provider):
        calls.append(provider)
        return "policy-selected-model"

    monkeypatch.setattr(model_policy, "default_model_for_provider", resolve)
    plan = prepare_setup(tmp_path / "folio.yaml", provider="google")

    assert calls == ["google"]
    assert plan.model == "policy-selected-model"


def test_default_model_policy_loader_failure_is_redacted(tmp_path, monkeypatch):
    sensitive = "policy-loader-sensitive"

    def fail():
        raise RuntimeError(sensitive)

    monkeypatch.setattr(setup_service, "_load_default_model_resolver", fail)

    with pytest.raises(SetupValidationError) as exc_info:
        prepare_setup(tmp_path / "folio.yaml")

    assert sensitive not in str(exc_info.value)
    assert "model policy is unavailable" in str(exc_info.value)
    assert list(tmp_path.iterdir()) == []


def test_default_setup_model_validator_uses_one_request_contract(
    tmp_path, monkeypatch
):
    import folio.preflight as preflight

    secret = "lazy-validator-secret"
    captured = []

    def validate(request):
        captured.append(request)
        return SimpleNamespace(outcome="available")

    monkeypatch.setattr(preflight, "validate_setup_model", validate)
    plan = _prepare(tmp_path, provider="google", model="configured-google-model")
    result = apply_setup(plan, secret)

    assert len(captured) == 1
    assert captured[0].profile_name == "default"
    assert captured[0].provider == "google"
    assert captured[0].model == "configured-google-model"
    assert captured[0].api_key == secret
    assert secret not in repr(captured[0])
    assert result.network_check_skipped is False


def test_model_validation_result_exception_is_redacted(tmp_path):
    secret = "validator-result-secret"
    plan = _prepare(tmp_path)

    class RaisingResult:
        @property
        def outcome(self):
            raise RuntimeError(secret)

    with pytest.raises(SetupValidationError) as exc_info:
        apply_setup(plan, secret, model_validator=lambda _request: RaisingResult())

    assert secret not in str(exc_info.value)
    assert "could not be validated" in str(exc_info.value)
    assert not plan.gitignore_path.exists()
    assert not plan.config_path.exists()
    assert not plan.env_path.exists()


def test_unavailable_or_raising_model_validation_changes_nothing(tmp_path):
    plan = _prepare(tmp_path)

    with pytest.raises(SetupValidationError, match="not available"):
        apply_setup(plan, "never-written", model_validator=lambda _request: "unavailable")
    assert not plan.gitignore_path.exists()
    assert not plan.config_path.exists()
    assert not plan.env_path.exists()

    def raises(_request):
        raise RuntimeError("provider echoed never-written")

    with pytest.raises(SetupValidationError) as exc_info:
        apply_setup(plan, "never-written", model_validator=raises)
    assert "never-written" not in str(exc_info.value)
    assert not plan.gitignore_path.exists()


@pytest.mark.parametrize(
    "secret",
    ["", *(f"bad{marker}key" for marker in _INVALID_ENV_VALUE_MARKERS)],
    ids=[
        "empty",
        "nul",
        *(f"record-terminator-U+{ord(marker):04X}" for marker in _RECORD_TERMINATORS),
    ],
)
def test_invalid_secret_is_rejected_without_writes(tmp_path, secret):
    plan = _prepare(tmp_path)
    with pytest.raises(SetupValidationError) as exc_info:
        _apply(plan, secret)
    if secret:
        assert secret not in str(exc_info.value)
    assert not plan.gitignore_path.exists()
    assert not plan.config_path.exists()
    assert not plan.env_path.exists()


@pytest.mark.parametrize(
    "marker",
    _INVALID_ENV_VALUE_MARKERS,
    ids=[
        "nul",
        *(f"record-terminator-U+{ord(marker):04X}" for marker in _RECORD_TERMINATORS),
    ],
)
def test_env_upsert_rejects_every_reader_boundary_and_nul(marker):
    with pytest.raises(SetupValidationError, match="environment value is invalid"):
        setup_service._upsert_env_values(
            "ANTHROPIC_API_KEY=old\n",
            {"ANTHROPIC_API_KEY": f"new{marker}tail"},
        )


@pytest.mark.parametrize(
    "url",
    [
        "",
        "gateway.example.test",
        "ftp://gateway.example.test",
        "https://user@gateway.example.test",
        "https://gateway.example.test/path?secret=x",
        "https://gateway.example.test/path#fragment",
        "https://gateway.example.test:99999",
        "https://gateway.example.test\npublic.example.test",
        "https://gateway.example.test\x85public.example.test",
        "https://gateway.example.test\u2028public.example.test",
    ],
)
def test_invalid_gateway_is_rejected_during_prepare(tmp_path, url):
    with pytest.raises(SetupValidationError) as exc_info:
        _prepare(tmp_path, base_url=url)
    if url:
        assert url not in str(exc_info.value)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("config_name", [".folio.env", ".gitignore"])
def test_config_and_security_destinations_must_be_distinct(tmp_path, config_name):
    with pytest.raises(SetupSecurityError, match="distinct"):
        prepare_setup(
            tmp_path / config_name,
            default_model_resolver=_default_model,
        )

    assert list(tmp_path.iterdir()) == []


def test_omitted_profile_uses_default_route_primary(tmp_path):
    _write_yaml(
        tmp_path / "folio.yaml",
        {
            "llm": {
                "profiles": {
                    "prod": {"provider": "openai", "model": "prod-model"},
                    "default": {"provider": "anthropic", "model": "other-model"},
                },
                "routing": {"default": {"primary": "prod"}},
            }
        },
    )
    plan = _prepare(tmp_path)
    assert plan.profile_name == "prod"
    assert plan.provider == "openai"
    assert plan.model == "prod-model"


def test_omitted_profile_uses_existing_default_then_new_default(tmp_path):
    config_path = tmp_path / "folio.yaml"
    _write_yaml(
        config_path,
        {"llm": {"profiles": {"default": {"model": "kept-model"}}}},
    )
    assert _prepare(tmp_path).model == "kept-model"

    _write_yaml(
        config_path,
        {"llm": {"profiles": {"prod": {"model": "prod-model"}}}},
    )
    plan = _prepare(tmp_path)
    assert plan.profile_name == "default"
    _apply(plan)
    config = _load_yaml(config_path)
    assert set(config["llm"]["profiles"]) == {"prod", "default"}
    assert config["llm"]["routing"]["default"]["primary"] == "default"


def test_invalid_route_reference_is_not_silently_repaired(tmp_path):
    _write_yaml(
        tmp_path / "folio.yaml",
        {
            "llm": {
                "profiles": {"prod": {"model": "prod-model"}},
                "routing": {"default": {"primary": "missing"}},
            }
        },
    )
    before = (tmp_path / "folio.yaml").read_bytes()
    with pytest.raises(SetupValidationError, match="missing profile"):
        _prepare(tmp_path)
    assert (tmp_path / "folio.yaml").read_bytes() == before


@pytest.mark.parametrize(
    "fallbacks, message",
    [
        (["prod"], "self-referencing"),
        (["backup", "backup"], "duplicate"),
    ],
)
def test_invalid_route_fallback_structure_is_not_silently_repaired(
    tmp_path, fallbacks, message
):
    config_path = tmp_path / "folio.yaml"
    _write_yaml(
        config_path,
        {
            "llm": {
                "profiles": {
                    "prod": {"provider": "anthropic", "model": "model"},
                    "backup": {"provider": "openai", "model": "backup"},
                },
                "routing": {
                    "default": {"primary": "prod", "fallbacks": fallbacks}
                },
            }
        },
    )
    before = config_path.read_bytes()

    with pytest.raises(SetupValidationError, match=message):
        _prepare(tmp_path)

    assert config_path.read_bytes() == before


@pytest.mark.parametrize(
    "field, value, message",
    [
        ("model", 42, "model ID"),
        ("api_key_env", 42, "API-key environment"),
    ],
)
def test_invalid_selected_profile_fields_are_not_silently_repaired(
    tmp_path, field, value, message
):
    config_path = tmp_path / "folio.yaml"
    profile = {"provider": "anthropic", "model": "model"}
    profile[field] = value
    _write_yaml(
        config_path,
        {
            "llm": {
                "profiles": {"default": profile},
                "routing": {"default": {"primary": "default"}},
            }
        },
    )
    before = config_path.read_bytes()

    with pytest.raises(SetupValidationError, match=message):
        _prepare(tmp_path)

    assert config_path.read_bytes() == before


def test_existing_profile_merge_preserves_unrelated_state(tmp_path):
    config_path = tmp_path / "folio.yaml"
    _write_yaml(
        config_path,
        {
            "library_root": "custom-library",
            "custom": {"keep": [1, 2]},
            "llm": {
                "unrelated": "keep",
                "profiles": {
                    "prod": {
                        "provider": "anthropic",
                        "model": "explicit-model",
                        "api_key_env": "CUSTOM_KEY",
                        "base_url_env": "CUSTOM_GATEWAY",
                        "custom_profile_field": 7,
                    },
                    "backup": {"provider": "openai", "model": "backup-model"},
                },
                "routing": {
                    "default": {"primary": "prod", "fallbacks": ["backup"]},
                    "convert": {"primary": "backup"},
                },
            },
        },
    )
    (tmp_path / ".folio.env").write_text(
        "UNRELATED=a=b#c\nCUSTOM_KEY=old\n"
        "CUSTOM_GATEWAY=http://gateway.internal/v1\n",
        encoding="utf-8",
    )

    plan = _prepare(tmp_path)
    assert plan.api_key_env == "CUSTOM_KEY"
    assert plan.base_url_env == "CUSTOM_GATEWAY"
    _apply(plan, "new-key")

    config = _load_yaml(config_path)
    assert config["library_root"] == "custom-library"
    assert config["custom"] == {"keep": [1, 2]}
    assert config["llm"]["unrelated"] == "keep"
    assert config["llm"]["profiles"]["prod"]["custom_profile_field"] == 7
    assert config["llm"]["routing"]["convert"]["primary"] == "backup"
    env_text = (tmp_path / ".folio.env").read_text(encoding="utf-8")
    assert "UNRELATED=a=b#c\n" in env_text
    assert "CUSTOM_KEY=new-key\n" in env_text
    assert "CUSTOM_GATEWAY=http://gateway.internal/v1\n" in env_text


def test_provider_change_resets_policy_fields_but_preserves_old_env(tmp_path):
    _write_yaml(
        tmp_path / "folio.yaml",
        {
            "llm": {
                "profiles": {
                    "prod": {
                        "provider": "anthropic",
                        "model": "old-model",
                        "api_key_env": "OLD_KEY",
                        "base_url_env": "OLD_GATEWAY",
                    }
                },
                "routing": {"default": {"primary": "prod"}},
            }
        },
    )
    (tmp_path / ".folio.env").write_text(
        "OLD_KEY=keep-old\nOLD_GATEWAY=http://old.internal\n", encoding="utf-8"
    )

    plan = _prepare(tmp_path, provider="openai")
    assert plan.model == "gpt-5.6-terra"
    assert plan.api_key_env == "OPENAI_API_KEY"
    assert plan.base_url_env == ""
    _apply(plan, "new-openai")

    profile = _load_yaml(tmp_path / "folio.yaml")["llm"]["profiles"]["prod"]
    assert profile["provider"] == "openai"
    assert profile["model"] == "gpt-5.6-terra"
    assert profile["api_key_env"] == "OPENAI_API_KEY"
    assert profile["base_url_env"] == ""
    env_text = (tmp_path / ".folio.env").read_text(encoding="utf-8")
    assert "OLD_KEY=keep-old\n" in env_text
    assert "OLD_GATEWAY=http://old.internal\n" in env_text
    assert "OPENAI_API_KEY=new-openai\n" in env_text


def test_explicit_new_profile_does_not_reroute_existing_default(tmp_path):
    _write_yaml(
        tmp_path / "folio.yaml",
        {
            "llm": {
                "profiles": {"prod": {"model": "prod-model"}},
                "routing": {"default": {"primary": "prod"}},
            }
        },
    )
    plan = _prepare(tmp_path, profile="new_google", provider="google")
    assert plan.routed is False
    result = _apply(plan, "google-key")
    config = _load_yaml(tmp_path / "folio.yaml")
    assert config["llm"]["routing"]["default"]["primary"] == "prod"
    assert config["llm"]["profiles"]["new_google"]["model"] == "gemini-3.5-flash"
    assert result.routed is False


def test_existing_gateway_value_is_used_for_validation(tmp_path):
    endpoint = "http://gateway.internal/v1"
    _write_yaml(
        tmp_path / "folio.yaml",
        {
            "llm": {
                "profiles": {
                    "default": {
                        "provider": "anthropic",
                        "model": "model",
                        "base_url_env": "CUSTOM_GATEWAY",
                    }
                }
            }
        },
    )
    (tmp_path / ".folio.env").write_text(
        f"CUSTOM_GATEWAY={endpoint}\n", encoding="utf-8"
    )
    plan = _prepare(tmp_path)
    assert endpoint not in repr(plan)

    captured = []
    apply_setup(
        plan,
        "key",
        model_validator=lambda request: captured.append(request) or "available",
    )
    assert captured[0].base_url == endpoint


def test_existing_process_only_gateway_cohort_is_migrated(
    tmp_path, monkeypatch
):
    endpoint = "http://process-gateway.internal/v1"
    _write_yaml(
        tmp_path / "folio.yaml",
        {
            "llm": {
                "profiles": {
                    "default": {
                        "provider": "anthropic",
                        "model": "model",
                        "api_key_env": "CUSTOM_KEY",
                        "base_url_env": "CUSTOM_GATEWAY",
                    }
                }
            }
        },
    )
    monkeypatch.setenv("CUSTOM_KEY", "existing-process-key")
    monkeypatch.setenv("CUSTOM_GATEWAY", endpoint)

    plan = _prepare(tmp_path)
    assert plan.base_url == endpoint
    assert endpoint not in repr(plan)
    _apply(plan, "replacement-key")

    env_text = (tmp_path / ".folio.env").read_text(encoding="utf-8")
    assert "CUSTOM_KEY=replacement-key\n" in env_text
    assert f"CUSTOM_GATEWAY={endpoint}\n" in env_text


def test_api_key_and_gateway_environment_names_must_be_distinct(tmp_path):
    config_path = tmp_path / "folio.yaml"
    _write_yaml(
        config_path,
        {
            "llm": {
                "profiles": {
                    "default": {
                        "provider": "anthropic",
                        "model": "model",
                        "api_key_env": "SHARED_VALUE",
                        "base_url_env": "SHARED_VALUE",
                    }
                },
                "routing": {"default": {"primary": "default"}},
            }
        },
    )
    before = config_path.read_bytes()

    with pytest.raises(SetupValidationError, match="must be distinct"):
        _prepare(tmp_path)

    assert config_path.read_bytes() == before
    assert not (tmp_path / ".gitignore").exists()
    assert not (tmp_path / ".folio.env").exists()


def test_apply_revalidates_environment_name_separation(tmp_path):
    from dataclasses import replace

    plan = _prepare(tmp_path)
    unsafe = replace(
        plan,
        base_url_env=plan.api_key_env,
        base_url="https://gateway.example.test/v1",
    )

    with pytest.raises(SetupValidationError, match="must be distinct"):
        _apply(unsafe, "not-written")

    assert not plan.gitignore_path.exists()
    assert not plan.config_path.exists()
    assert not plan.env_path.exists()


def test_literal_env_writer_round_trip_and_duplicate_refusal(tmp_path):
    secret = "  key#\"'\\segment=tail  "
    plan = _prepare(tmp_path)
    _apply(plan, secret)
    line = plan.env_path.read_text(encoding="utf-8").splitlines()[0]
    name, loaded = line.split("=", 1)
    assert name == "ANTHROPIC_API_KEY"
    assert loaded == secret

    config = FolioConfig.load(plan.config_path)
    profile = config.llm.profiles[plan.profile_name]
    credentials = config.resolve_profile_credentials(profile, environ={})
    assert credentials.api_key == secret

    duplicate_dir = tmp_path / "duplicate"
    duplicate_dir.mkdir()
    (duplicate_dir / ".folio.env").write_text(
        "ANTHROPIC_API_KEY=one\nANTHROPIC_API_KEY=two\n", encoding="utf-8"
    )
    duplicate_plan = _prepare(duplicate_dir)
    with pytest.raises(SetupValidationError, match="more than once"):
        _apply(duplicate_plan, "three")
    assert not duplicate_plan.gitignore_path.exists()
    assert not duplicate_plan.config_path.exists()


@pytest.mark.parametrize(
    "terminator",
    ["\r\n", *_RECORD_TERMINATORS],
    ids=[
        "CRLF",
        *(f"U+{ord(terminator):04X}" for terminator in _RECORD_TERMINATORS),
    ],
)
def test_env_upsert_preserves_every_existing_record_terminator(terminator):
    content = f"ANTHROPIC_API_KEY=old{terminator}UNRELATED=preserved\n"

    updated = setup_service._upsert_env_values(
        content,
        {"ANTHROPIC_API_KEY": "new"},
    )

    assert updated == (
        f"ANTHROPIC_API_KEY=new{terminator}UNRELATED=preserved\n"
    )


@pytest.mark.parametrize("terminator", ["\x85", "\u2028"])
def test_setup_repairs_legacy_extended_terminator_and_duplicate_tail(
    tmp_path, terminator
):
    env_path = tmp_path / ".folio.env"
    env_path.write_text(
        "ANTHROPIC_API_KEY=old"
        f"{terminator}LEFTOVER"
        f"{terminator}ANTHROPIC_API_KEY=stale\n"
        "UNRELATED=preserved\n",
        encoding="utf-8",
    )
    plan = _prepare(tmp_path)

    _apply(plan, "new")

    assert env_path.read_text(encoding="utf-8") == (
        "ANTHROPIC_API_KEY=new"
        f"{terminator}LEFTOVER"
        f"{terminator}UNRELATED=preserved\n"
    )
    assert setup_service._lookup_env_value(
        env_path.read_text(encoding="utf-8"),
        "ANTHROPIC_API_KEY",
    ) == "new"


def test_setup_still_refuses_duplicates_after_a_normal_record_boundary(tmp_path):
    env_path = tmp_path / ".folio.env"
    env_path.write_text(
        "ANTHROPIC_API_KEY=one\u2028LEFTOVER\n"
        "ANTHROPIC_API_KEY=two\n",
        encoding="utf-8",
    )
    plan = _prepare(tmp_path)

    with pytest.raises(SetupValidationError, match="more than once"):
        _apply(plan, "new")

    assert env_path.read_text(encoding="utf-8") == (
        "ANTHROPIC_API_KEY=one\u2028LEFTOVER\n"
        "ANTHROPIC_API_KEY=two\n"
    )


@pytest.mark.parametrize(
    "record",
    [
        "ANTHROPIC_API_KEY\n",
        " export ANTHROPIC_API_KEY=value\n",
        " ANTHROPIC_API_KEY=value\n",
    ],
)
def test_malformed_selected_env_record_is_refused_without_writes(tmp_path, record):
    env_path = tmp_path / ".folio.env"
    env_path.write_text(record, encoding="utf-8")
    plan = _prepare(tmp_path)

    with pytest.raises(SetupValidationError, match="record is malformed"):
        _apply(plan, "not-written")

    assert env_path.read_text(encoding="utf-8") == record
    assert not plan.gitignore_path.exists()
    assert not plan.config_path.exists()


@pytest.mark.parametrize("destination", ["folio.yaml", ".folio.env", ".gitignore"])
def test_symlink_destination_is_refused(tmp_path, destination):
    target = tmp_path / f"{destination}.target"
    (tmp_path / destination).symlink_to(target)
    with pytest.raises(SetupSecurityError, match="symlink"):
        _prepare(tmp_path)
    assert not target.exists()


@pytest.mark.parametrize("destination", ["folio.yaml", ".folio.env", ".gitignore"])
def test_nonregular_destination_is_refused(tmp_path, destination):
    (tmp_path / destination).mkdir()
    with pytest.raises(SetupSecurityError, match="regular file"):
        _prepare(tmp_path)


@pytest.mark.parametrize("intent_to_add", [False, True])
def test_git_index_entry_is_refused_before_any_publication(tmp_path, intent_to_add):
    _init_git(tmp_path)
    env_path = tmp_path / ".folio.env"
    env_path.write_text("placeholder\n", encoding="utf-8")
    if intent_to_add:
        _git(tmp_path, "add", "-N", "-f", ".folio.env")
    else:
        _git(tmp_path, "add", "-f", ".folio.env")

    with pytest.raises(SetupSecurityError, match="tracked or intent-to-add"):
        _prepare(tmp_path)

    assert not (tmp_path / "folio.yaml").exists()
    assert not (tmp_path / ".gitignore").exists()
    assert _git(tmp_path, "ls-files", "--error-unmatch", ".folio.env").returncode == 0


def test_git_detection_failure_fails_closed_before_publication(tmp_path, monkeypatch):
    def unavailable(*_args, **_kwargs):
        raise OSError("git unavailable")

    monkeypatch.setattr(setup_service.subprocess, "run", unavailable)

    with pytest.raises(SetupSecurityError, match="could not be determined"):
        _prepare(tmp_path)

    assert list(tmp_path.iterdir()) == []


def test_late_gitignore_negation_is_repaired_and_idempotent(tmp_path):
    _init_git(tmp_path)
    gitignore = tmp_path / ".gitignore"
    gitignore.write_text(".folio.env\n!/.folio.env\n", encoding="utf-8")

    plan = _prepare(tmp_path)
    _apply(plan, "ignored-secret")

    lines = gitignore.read_text(encoding="utf-8").splitlines()
    assert lines[-1] == "/.folio.env"
    assert _git(tmp_path, "check-ignore", "-q", ".folio.env", check=False).returncode == 0

    second_plan = _prepare(tmp_path)
    second = _apply(second_plan, "ignored-secret")
    assert gitignore.read_text(encoding="utf-8").splitlines().count("/.folio.env") == 1
    assert second.changed_paths == ()


def test_effective_ignore_failure_stops_before_config_or_secret(tmp_path, monkeypatch):
    plan = _prepare(tmp_path)

    def fail_ignore(_directory, _env_path):
        raise SetupSecurityError("ignore check failed")

    monkeypatch.setattr(setup_service, "_verify_effective_ignore", fail_ignore)
    with pytest.raises(SetupPublicationError) as exc_info:
        _apply(plan, "not-published")

    assert exc_info.value.changed_paths == (plan.gitignore_path,)
    assert plan.gitignore_path.exists()
    assert "not-published" not in plan.gitignore_path.read_text(encoding="utf-8")
    assert not plan.config_path.exists()
    assert not plan.env_path.exists()


def test_failed_secret_replace_preserves_previous_env_and_cleans_temp(
    tmp_path, monkeypatch
):
    env_path = tmp_path / ".folio.env"
    env_path.write_text("KEEP=old\n", encoding="utf-8")
    plan = _prepare(tmp_path)
    real_replace = setup_service.os.replace

    def fail_env_replace(source, destination):
        if Path(destination) == plan.env_path:
            raise OSError("sentinel replace failure")
        return real_replace(source, destination)

    monkeypatch.setattr(setup_service.os, "replace", fail_env_replace)
    with pytest.raises(SetupPublicationError) as exc_info:
        _apply(plan, "never-on-disk")

    assert exc_info.value.changed_paths == (plan.gitignore_path, plan.config_path)
    assert "never-on-disk" not in str(exc_info.value)
    assert env_path.read_text(encoding="utf-8") == "KEEP=old\n"
    assert list(tmp_path.glob(".*.tmp")) == []


def test_existing_env_is_atomically_rewritten_to_mode_0600(tmp_path):
    env_path = tmp_path / ".folio.env"
    env_path.write_text("ANTHROPIC_API_KEY=same\n", encoding="utf-8")
    env_path.chmod(0o644)
    plan = _prepare(tmp_path)
    result = _apply(plan, "same")
    assert env_path in result.changed_paths
    assert stat.S_IMODE(env_path.stat().st_mode) == 0o600


def test_prepared_input_change_aborts_without_publication(tmp_path):
    plan = _prepare(tmp_path)
    plan.gitignore_path.write_text("external-change\n", encoding="utf-8")
    with pytest.raises(SetupStateError, match="changed"):
        _apply(plan, "not-written")
    assert plan.gitignore_path.read_text(encoding="utf-8") == "external-change\n"
    assert not plan.config_path.exists()
    assert not plan.env_path.exists()


def test_publication_order_is_gitignore_config_env(tmp_path, monkeypatch):
    plan = _prepare(tmp_path)
    observed = []
    real_publish = setup_service._publish_path

    def record(path, content, *, mode):
        observed.append(path)
        return real_publish(path, content, mode=mode)

    monkeypatch.setattr(setup_service, "_publish_path", record)
    _apply(plan)
    assert observed == [plan.gitignore_path, plan.config_path, plan.env_path]
