"""Contract tests for command-scoped readiness preflight."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from folio.config import FolioConfig, LLMConfig, LLMProfile, LLMRoute
from folio.llm.types import (
    ProviderConfigurationError,
    ProviderPreflightResult,
    ResolvedCredentials,
)
from folio.preflight import (
    CHECK_IDS,
    PreflightReport,
    run_preflight,
    validate_setup_model,
)


ALL_CAPABILITIES = {
    "pptx": True,
    "pdf": True,
    "docx": True,
    "poppler": True,
}


class FakeProvider:
    def __init__(self, provider: str, outcomes: dict[str, str] | None = None):
        self.provider_name = provider
        self.endpoint_name = "messages"
        self.outcomes = outcomes or {}
        self.created: list[dict[str, Any]] = []
        self.probed: list[str] = []

    def create_client(self, **kwargs: Any) -> object:
        self.created.append(kwargs)
        return object()

    def preflight(self, client: object, model: str, settings: Any = None) -> ProviderPreflightResult:
        del client, settings
        self.probed.append(model)
        outcome = self.outcomes.get(model, "available")
        reason = {
            "available": "ok",
            "unavailable": "model_unavailable",
            "inconclusive": "model_lookup_inconclusive",
        }[outcome]
        return ProviderPreflightResult(
            provider=self.provider_name,
            outcome=outcome,  # type: ignore[arg-type]
            reason_code=reason,
            configured_model=model,
            probe_method="retrieve+list",
            call_count=2,
            record_count=3,
            suggestions=("suggested-model",) if outcome != "available" else (),
            message="sanitized",
        )


def _config(*, fallback: bool = False, model: str = "primary-model") -> FolioConfig:
    profiles = {
        "primary": LLMProfile(
            name="primary",
            provider="anthropic",
            model=model,
            api_key_env="PRIMARY_KEY",
        )
    }
    fallbacks: list[str] = []
    if fallback:
        profiles["backup"] = LLMProfile(
            name="backup",
            provider="openai",
            model="backup-model",
            api_key_env="BACKUP_KEY",
        )
        fallbacks.append("backup")
    return FolioConfig(
        llm=LLMConfig(
            profiles=profiles,
            routing={"default": LLMRoute(primary="primary", fallbacks=fallbacks)},
        )
    )


def _credentials(
    config: FolioConfig,
    profile: LLMProfile,
    env_values: object,
) -> ResolvedCredentials:
    del config, env_values
    return ResolvedCredentials(
        source="process",
        api_key_env=profile.api_key_env,
        api_key=f"secret-{profile.name}",
        base_url_env=profile.base_url_env,
    )


def _write_source(tmp_path: Path, suffix: str, name: str = "source") -> Path:
    source = tmp_path / f"{name}{suffix}"
    source.write_bytes(b"non-empty")
    return source


def _run(
    sources: list[Path] | None,
    config: FolioConfig,
    providers: dict[str, FakeProvider],
    **kwargs: Any,
) -> PreflightReport:
    return run_preflight(
        sources,
        config,
        renderer=True,
        capabilities=ALL_CAPABILITIES,
        credential_resolver=kwargs.pop("credential_resolver", _credentials),
        provider_resolver=lambda name: providers[name],
        **kwargs,
    )


def _by_id(report: PreflightReport, check_id: str):
    return next(check for check in report.checks if check.id == check_id)


def test_report_has_exact_stable_envelope_and_redacts_live_state(tmp_path: Path):
    provider = FakeProvider("anthropic")
    report = _run([_write_source(tmp_path, ".txt")], _config(), {"anthropic": provider})

    assert report.ready is True
    assert report.llm_mode == "run"
    assert tuple(check.id for check in report.checks) == CHECK_IDS
    payload = report.to_dict()
    assert list(payload) == [
        "schema_version",
        "ready",
        "degraded",
        "llm_mode",
        "checks",
    ]
    assert payload["schema_version"] == "1.0"
    assert payload["degraded"] is False
    assert len(payload["checks"]) == 12
    for check in payload["checks"]:
        assert list(check) == [
            "id", "status", "code", "message", "remediations", "suggestions"
        ]
        assert isinstance(check["remediations"], list)
        assert isinstance(check["suggestions"], list)
        for remediation in check["remediations"]:
            assert list(remediation) == ["code", "message"]
    rendered = repr(report)
    assert "secret-primary" not in rendered
    assert "prepared_route" not in rendered
    assert "secret-primary" not in repr(report.prepared_route)
    assert "prepared_route" not in payload


def test_report_and_checks_are_immutable(tmp_path: Path):
    report = _run(
        [_write_source(tmp_path, ".txt")],
        _config(),
        {"anthropic": FakeProvider("anthropic")},
    )
    with pytest.raises(FrozenInstanceError):
        report.ready = False  # type: ignore[misc]
    with pytest.raises(FrozenInstanceError):
        report.checks[0].status = "warn"  # type: ignore[misc]


@pytest.mark.parametrize(
    ("suffix", "pass_ids", "skip_ids", "llm_mode"),
    [
        (".pptx", {"extract.pptx", "dependency.poppler", "renderer.office"}, {"extract.pdf", "extract.docx"}, "run"),
        (".ppt", {"extract.pdf", "dependency.poppler", "renderer.office"}, {"extract.pptx", "extract.docx"}, "run"),
        (".pdf", {"extract.pdf", "dependency.poppler"}, {"extract.pptx", "extract.docx", "renderer.office"}, "run"),
        (".docx", {"extract.docx"}, {"extract.pptx", "extract.pdf", "dependency.poppler", "renderer.office"}, "skip"),
        (".txt", set(), {"extract.pptx", "extract.pdf", "extract.docx", "dependency.poppler", "renderer.office"}, "run"),
        (".eml", set(), {"extract.pptx", "extract.pdf", "extract.docx", "dependency.poppler", "renderer.office"}, "skip"),
    ],
)
def test_source_matrix(
    tmp_path: Path,
    suffix: str,
    pass_ids: set[str],
    skip_ids: set[str],
    llm_mode: str,
):
    provider = FakeProvider("anthropic")
    report = _run([_write_source(tmp_path, suffix)], _config(), {"anthropic": provider})

    assert report.llm_mode == llm_mode
    assert {_by_id(report, item).status for item in pass_ids} <= {"pass"}
    assert {_by_id(report, item).status for item in skip_ids} <= {"skip"}
    assert len(provider.probed) == (1 if llm_mode == "run" else 0)


def test_transcript_does_not_invoke_irrelevant_local_inspectors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    def unexpected_inspection():
        raise AssertionError("irrelevant capability inspector was called")

    monkeypatch.setattr("folio.preflight.inspect_renderer", lambda *_: unexpected_inspection())
    capabilities = {
        "pptx": unexpected_inspection,
        "pdf": unexpected_inspection,
        "docx": unexpected_inspection,
        "poppler": unexpected_inspection,
    }
    provider = FakeProvider("anthropic")

    report = run_preflight(
        [_write_source(tmp_path, ".txt")],
        _config(),
        capabilities=capabilities,
        credential_resolver=_credentials,
        provider_resolver=lambda _name: provider,
    )

    assert report.ready is True
    assert report.llm_mode == "run"
    assert report.degraded is False
    assert all(
        _by_id(report, check_id).status == "skip"
        for check_id in (
            "extract.pptx",
            "extract.pdf",
            "extract.docx",
            "dependency.poppler",
            "renderer.office",
        )
    )


def test_not_applicable_remains_ready_in_strict_mode(tmp_path: Path):
    provider = FakeProvider("anthropic")
    report = _run(
        [_write_source(tmp_path, ".docx")],
        _config(),
        {"anthropic": provider},
        require_llm=True,
    )
    assert report.ready is True
    assert report.llm_mode == "skip"
    assert report.degraded is False
    assert _by_id(report, "llm.model").code == "not_applicable"
    assert provider.probed == []


@pytest.mark.parametrize(
    ("kind", "expected_code"),
    [("missing", "source_missing"), ("empty", "source_empty"), ("unsupported", "source_unsupported")],
)
def test_source_rejection_is_fatal_and_never_constructs_provider(
    tmp_path: Path,
    kind: str,
    expected_code: str,
):
    if kind == "missing":
        source = tmp_path / "missing.txt"
    elif kind == "empty":
        source = tmp_path / "empty.txt"
        source.touch()
    else:
        source = _write_source(tmp_path, ".xyz")
    provider = FakeProvider("anthropic")
    report = _run([source], _config(), {"anthropic": provider})
    assert report.ready is False
    assert report.llm_mode == "fail"
    assert _by_id(report, "source.selection").code == expected_code
    assert provider.created == []
    assert provider.probed == []


def test_local_dependency_failure_is_fatal_before_provider(tmp_path: Path):
    provider = FakeProvider("anthropic")
    report = run_preflight(
        [_write_source(tmp_path, ".pptx")],
        _config(),
        renderer=True,
        capabilities={**ALL_CAPABILITIES, "pptx": False},
        credential_resolver=_credentials,
        provider_resolver=lambda name: provider,
    )
    assert report.ready is False
    assert report.llm_mode == "fail"
    assert _by_id(report, "extract.pptx").code == "dependency_missing"
    assert provider.created == []


def test_config_error_preserves_shape_and_suppresses_provider(tmp_path: Path):
    provider = FakeProvider("anthropic")
    report = run_preflight(
        [_write_source(tmp_path, ".txt")],
        _config(),
        config_error=ValueError("secret-ish raw YAML error"),
        renderer=True,
        capabilities=ALL_CAPABILITIES,
        provider_resolver=lambda name: provider,
    )
    assert report.ready is False
    assert report.llm_mode == "fail"
    assert _by_id(report, "config.structure").code == "config_invalid"
    assert len(report.to_dict()["checks"]) == 12
    assert "secret-ish" not in str(report.to_dict())
    assert provider.created == []


@pytest.mark.parametrize(("strict", "mode", "ready", "status"), [(False, "skip", True, "warn"), (True, "fail", False, "fail")])
def test_missing_primary_credentials_map_to_optional_or_strict(
    tmp_path: Path,
    strict: bool,
    mode: str,
    ready: bool,
    status: str,
):
    provider = FakeProvider("anthropic")

    def missing(config: FolioConfig, profile: LLMProfile, env: object):
        del config, profile, env
        raise ProviderConfigurationError("missing_api_key", environment_variable="PRIMARY_KEY")

    report = _run(
        [_write_source(tmp_path, ".txt")],
        _config(),
        {"anthropic": provider},
        require_llm=strict,
        credential_resolver=missing,
    )
    assert (report.llm_mode, report.ready) == (mode, ready)
    assert report.degraded is (not strict)
    check = _by_id(report, "llm.credentials")
    assert (check.code, check.status) == ("credential_missing", status)
    assert report.prepared_route is None
    assert provider.created == []


def test_model_unavailable_rejects_parse_and_preserves_suggestions(tmp_path: Path):
    provider = FakeProvider("anthropic", {"primary-model": "unavailable"})
    report = _run([_write_source(tmp_path, ".txt")], _config(), {"anthropic": provider})
    check = _by_id(report, "llm.model")
    assert report.llm_mode == "skip"
    assert report.ready is True
    assert report.degraded is True
    assert (check.status, check.code) == ("warn", "model_unavailable")
    assert check.suggestions == ("suggested-model",)
    assert report.prepared_route is None


def test_invalid_explicit_gateway_fails_closed(tmp_path: Path):
    config = _config()
    config.llm.profiles["primary"].base_url_env = "PRIMARY_BASE_URL"
    provider = FakeProvider("anthropic")

    def invalid(config: FolioConfig, profile: LLMProfile, env: object):
        del config, profile, env
        raise ProviderConfigurationError("invalid_base_url", environment_variable="PRIMARY_BASE_URL")

    report = _run(
        [_write_source(tmp_path, ".txt")],
        config,
        {"anthropic": provider},
        credential_resolver=invalid,
    )
    assert report.llm_mode == "skip"
    check = _by_id(report, "llm.gateway")
    assert check.code == "gateway_invalid"
    assert "PRIMARY_BASE_URL" in check.message
    assert "base_url_env" in check.message
    assert "same credential cohort" in check.remediations[0].message
    assert "remove base_url_env" in check.remediations[0].message
    assert "public endpoint" in check.remediations[0].message
    assert provider.created == []


@pytest.mark.parametrize(
    ("strict", "mode", "ready", "status"),
    [
        (False, "skip", True, "warn"),
        (True, "fail", False, "fail"),
    ],
)
def test_v1_5_copied_gateway_config_requires_value_when_present(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    strict: bool,
    mode: str,
    ready: bool,
    status: str,
):
    config_path = tmp_path / "folio.yaml"
    config_path.write_text(
        """llm:
  profiles:
    default_anthropic:
      provider: anthropic
      model: claude-sonnet-4-6
      api_key_env: PRIMARY_KEY
      base_url_env: PRIMARY_BASE_URL
  routing:
    default:
      primary: default_anthropic
"""
    )
    monkeypatch.setenv("PRIMARY_KEY", "fixed-test-sentinel")
    monkeypatch.delenv("PRIMARY_BASE_URL", raising=False)
    provider_resolutions: list[str] = []

    def unexpected_provider(name: str):
        provider_resolutions.append(name)
        raise AssertionError("provider construction must not follow gateway rejection")

    report = run_preflight(
        [_write_source(tmp_path, ".txt")],
        FolioConfig.load(config_path),
        require_llm=strict,
        renderer=True,
        capabilities=ALL_CAPABILITIES,
        provider_resolver=unexpected_provider,
    )

    assert (report.llm_mode, report.ready) == (mode, ready)
    check = _by_id(report, "llm.gateway")
    assert (check.status, check.code) == (status, "gateway_missing")
    assert "PRIMARY_BASE_URL" in check.message
    assert "remove base_url_env" in check.remediations[0].message
    assert provider_resolutions == []
    assert report.prepared_route is None


def test_unavailable_fallback_is_removed_without_blocking_primary(tmp_path: Path):
    providers = {
        "anthropic": FakeProvider("anthropic"),
        "openai": FakeProvider("openai", {"backup-model": "unavailable"}),
    }
    report = _run([_write_source(tmp_path, ".txt")], _config(fallback=True), providers)
    assert report.llm_mode == "run"
    assert report.prepared_route is not None
    assert report.prepared_route.primary.name == "primary"
    assert report.prepared_route.fallbacks == ()
    assert _by_id(report, "llm.fallbacks").code == "fallback_disabled"
    assert providers["anthropic"].probed == ["primary-model"]
    assert providers["openai"].probed == ["backup-model"]


def test_six_file_batch_probes_each_profile_once(tmp_path: Path):
    providers = {"anthropic": FakeProvider("anthropic"), "openai": FakeProvider("openai")}
    sources = [_write_source(tmp_path, ".txt", f"source-{index}") for index in range(6)]
    report = _run(sources, _config(fallback=True), providers)
    assert report.llm_mode == "run"
    assert providers["anthropic"].probed == ["primary-model"]
    assert providers["openai"].probed == ["backup-model"]


def test_no_source_doctor_checks_installation_workflows(tmp_path: Path):
    del tmp_path
    provider = FakeProvider("anthropic")
    report = _run(None, _config(), {"anthropic": provider})
    assert report.llm_mode == "run"
    assert _by_id(report, "source.selection").status == "pass"
    for check_id in ("extract.pptx", "extract.pdf", "dependency.poppler", "renderer.office"):
        assert _by_id(report, check_id).status == "pass"
    assert _by_id(report, "extract.docx").status == "skip"


def test_dynamic_alias_is_advisory_and_never_substituted(tmp_path: Path):
    model = "gemini-something-latest"
    config = _config(model=model)
    config.llm.profiles["primary"].provider = "google"
    provider = FakeProvider("google")
    report = _run([_write_source(tmp_path, ".txt")], config, {"google": provider})
    assert report.llm_mode == "run"
    assert report.prepared_route is not None
    assert report.prepared_route.primary.model == model
    assert report.prepared_route.primary.semantic_class == "dynamic_alias"
    assert _by_id(report, "model.policy").code == "dynamic_alias"


def test_deprecated_model_warning_is_advisory_and_never_substituted(tmp_path: Path):
    model = "claude-opus-4-1-20250805"
    config = _config(model=model)
    provider = FakeProvider("anthropic")
    report = _run([_write_source(tmp_path, ".txt")], config, {"anthropic": provider})
    assert report.llm_mode == "run"
    assert report.prepared_route is not None
    assert report.prepared_route.primary.model == model
    assert report.prepared_route.primary.semantic_class == "explicit_unknown"
    check = _by_id(report, "model.policy")
    assert check.status == "warn"
    assert check.code == "model_deprecated"
    assert check.suggestions == ("claude-opus-4-8",)


def test_validate_setup_model_uses_only_profile_provider_boundary():
    provider = FakeProvider("anthropic")
    request = SimpleNamespace(
        profile_name="new",
        provider="anthropic",
        model="setup-model",
        api_key_env="ANTHROPIC_API_KEY",
        base_url_env="",
        api_key="setup-secret",
        base_url=None,
    )
    result = validate_setup_model(request, provider_resolver=lambda name: provider)
    assert result.outcome == "available"
    assert provider.probed == ["setup-model"]
    assert "setup-secret" not in repr(result)
    assert "setup-secret" not in repr(provider.created[0]["credentials"])


def test_validate_setup_model_rejects_gateway_before_provider():
    provider = FakeProvider("openai")
    request = SimpleNamespace(
        profile_name="new",
        provider="openai",
        model="setup-model",
        api_key_env="OPENAI_API_KEY",
        base_url_env="OPENAI_BASE_URL",
        api_key="setup-secret",
        base_url="https://user:password@example.com",
    )
    result = validate_setup_model(request, provider_resolver=lambda name: provider)
    assert (result.outcome, result.reason_code) == ("unavailable", "gateway_invalid")
    assert provider.created == []
