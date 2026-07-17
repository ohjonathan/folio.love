"""Command-scoped readiness checks for Folio CLI workflows.

The public JSON contract deliberately contains only sanitized, immutable check
records.  Live provider clients and resolved credential cohorts are retained in
``prepared_route`` for downstream reuse, but are excluded from both ``repr``
and :meth:`PreflightReport.to_dict`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import shutil
from typing import Any, Callable, Iterable, Mapping, Sequence

from .config import FolioConfig, LLMProfile
from .llm.model_policy import classify_model, model_policy_warnings
from .llm.registry import get_provider
from .llm.types import (
    AnalysisProvider,
    ProviderConfigurationError,
    ProviderPreflightResult,
    ProviderRuntimeSettings,
    ResolvedCredentials,
    validate_gateway_url,
)
from .pipeline.normalize import RendererCapability, inspect_renderer
from .pipeline.text import (
    TextExtractionCapability,
    inspect_docx_extraction,
    inspect_pdf_extraction,
    inspect_pptx_extraction,
)


SCHEMA_VERSION = "1.0"
LOCAL_CHECK_IDS = (
    "config.structure",
    "source.selection",
    "extract.pptx",
    "extract.pdf",
    "extract.docx",
    "dependency.poppler",
    "renderer.office",
)
LLM_CHECK_IDS = (
    "llm.credentials",
    "llm.gateway",
    "llm.model",
    "llm.fallbacks",
    "model.policy",
)
CHECK_IDS = (*LOCAL_CHECK_IDS, *LLM_CHECK_IDS)
REASON_CODES = frozenset(
    {
        "ok",
        "not_applicable",
        "config_invalid",
        "source_missing",
        "source_unsupported",
        "source_empty",
        "dependency_missing",
        "renderer_missing",
        "sdk_missing",
        "credential_missing",
        "gateway_missing",
        "gateway_invalid",
        "model_unavailable",
        "model_lookup_inconclusive",
        "fallback_disabled",
        "model_deprecated",
        "model_retired",
        "dynamic_alias",
    }
)

_SUPPORTED_SUFFIXES = frozenset(
    {".pptx", ".ppt", ".pdf", ".docx", ".txt", ".md", ".vtt", ".srt", ".eml"}
)
_TRANSCRIPT_SUFFIXES = frozenset({".txt", ".md", ".vtt", ".srt"})
_LLM_SUFFIXES = frozenset({".pptx", ".ppt", ".pdf", *_TRANSCRIPT_SUFFIXES})


@dataclass(frozen=True)
class PreflightRemediation:
    """One sanitized remediation in a public readiness check."""

    code: str
    message: str

    def to_dict(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message}


@dataclass(frozen=True)
class PreflightCheck:
    """One immutable record in the stable readiness-check array."""

    id: str
    status: str
    code: str
    message: str
    remediations: tuple[PreflightRemediation, ...] = ()
    suggestions: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.id not in CHECK_IDS:
            raise ValueError(f"Unknown preflight check ID: {self.id!r}")
        if self.status not in {"pass", "warn", "fail", "skip"}:
            raise ValueError(f"Invalid preflight status: {self.status!r}")
        if self.code not in REASON_CODES:
            raise ValueError(f"Invalid preflight reason code: {self.code!r}")
        if len(self.suggestions) > 3:
            raise ValueError("Preflight suggestions are capped at three")

    def to_dict(self) -> dict[str, Any]:
        """Return the exact stable public check shape."""

        return {
            "id": self.id,
            "status": self.status,
            "code": self.code,
            "message": self.message,
            "remediations": [item.to_dict() for item in self.remediations],
            "suggestions": list(self.suggestions),
        }


@dataclass(frozen=True)
class PreparedLLMProfile:
    """A profile whose credentials, client, and model were frozen once."""

    name: str
    provider: str
    model: str
    api_key_env: str
    base_url_env: str
    settings: ProviderRuntimeSettings
    semantic_class: str
    adapter: AnalysisProvider = field(repr=False, compare=False)
    client: Any = field(repr=False, compare=False)
    credentials: ResolvedCredentials = field(repr=False, compare=False)
    preflight_result: ProviderPreflightResult

    @property
    def provider_adapter(self) -> AnalysisProvider:
        """Compatibility alias for callers that prefer an explicit name."""

        return self.adapter


@dataclass(frozen=True)
class PreparedLLMRoute:
    """The callable primary and usable fallback subset for one command."""

    primary: PreparedLLMProfile
    fallbacks: tuple[PreparedLLMProfile, ...] = ()

    @property
    def profiles(self) -> tuple[PreparedLLMProfile, ...]:
        return (self.primary, *self.fallbacks)


@dataclass(frozen=True)
class PreflightReport:
    """One immutable command decision and its stable public evidence."""

    ready: bool
    llm_mode: str
    checks: tuple[PreflightCheck, ...]
    schema_version: str = SCHEMA_VERSION
    prepared_route: PreparedLLMRoute | None = field(
        default=None, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError("Preflight schema_version must be '1.0'")
        if self.llm_mode not in {"run", "skip", "fail"}:
            raise ValueError(f"Invalid LLM mode: {self.llm_mode!r}")
        if tuple(check.id for check in self.checks) != CHECK_IDS:
            raise ValueError("Preflight checks must contain all 12 IDs in fixed order")
        if self.llm_mode != "run" and self.prepared_route is not None:
            raise ValueError("Only a run report may expose a prepared route")

    def to_dict(self) -> dict[str, Any]:
        """Serialize the exact 1.0 public envelope, excluding live state."""

        return {
            "schema_version": self.schema_version,
            "ready": self.ready,
            "degraded": self.degraded,
            "llm_mode": self.llm_mode,
            "checks": [check.to_dict() for check in self.checks],
        }

    @property
    def degraded(self) -> bool:
        """Return whether applicable LLM work was explicitly skipped.

        ``skip`` also represents workflows where LLM analysis does not apply,
        so the mode alone is not enough to derive degradation.  Check IDs make
        that distinction stable even if the public check order later changes.
        """

        return self.llm_mode == "skip" and any(
            check.id in LLM_CHECK_IDS and check.code != "not_applicable"
            for check in self.checks
        )


@dataclass(frozen=True)
class _SourceNeeds:
    no_source: bool
    pptx: bool
    pdf: bool
    docx: bool
    poppler: bool
    renderer: bool
    llm: bool


@dataclass(frozen=True)
class _ProfileProbe:
    profile: LLMProfile
    prepared: PreparedLLMProfile | None
    result: ProviderPreflightResult | None
    domain: str | None = None
    reason: str | None = None


ProfileResolver = Callable[
    [FolioConfig, str, str | None], tuple[LLMProfile, Sequence[LLMProfile]]
]
CredentialResolver = Callable[
    [FolioConfig, LLMProfile, Mapping[str, str]], ResolvedCredentials
]
ProviderResolver = Callable[[str], AnalysisProvider]


def _remediation(code: str, message: str) -> tuple[PreflightRemediation, ...]:
    return (PreflightRemediation(code=code, message=message),)


def _check(
    check_id: str,
    status: str,
    code: str,
    message: str,
    *,
    remediations: tuple[PreflightRemediation, ...] = (),
    suggestions: Sequence[str] = (),
) -> PreflightCheck:
    return PreflightCheck(
        id=check_id,
        status=status,
        code=code,
        message=message,
        remediations=remediations,
        suggestions=tuple(suggestions)[:3],
    )


def _skip(check_id: str, message: str) -> PreflightCheck:
    return _check(check_id, "skip", "not_applicable", message)


def _default_profile_resolver(
    config: FolioConfig,
    task: str,
    override: str | None,
) -> tuple[LLMProfile, Sequence[LLMProfile]]:
    primary = config.llm.resolve_profile(override=override, task=task)
    fallbacks = config.llm.get_fallbacks(override=override, task=task)
    return primary, tuple(fallbacks)


def _default_credential_resolver(
    config: FolioConfig,
    profile: LLMProfile,
    env_values: Mapping[str, str],
) -> ResolvedCredentials:
    return config.resolve_profile_credentials(profile, env_values=env_values)


def _source_needs(sources: tuple[Path, ...] | None) -> _SourceNeeds:
    if sources is None:
        # Installation-wide doctor intentionally checks the workflows named in
        # the human output contract, not every supported deterministic format.
        return _SourceNeeds(True, True, True, False, True, True, True)
    suffixes = {source.suffix.lower() for source in sources}
    return _SourceNeeds(
        False,
        ".pptx" in suffixes,
        bool(suffixes & {".ppt", ".pdf"}),
        ".docx" in suffixes,
        bool(suffixes & {".pptx", ".ppt", ".pdf"}),
        bool(suffixes & {".pptx", ".ppt"}),
        bool(suffixes & _LLM_SUFFIXES),
    )


def _source_check(sources: tuple[Path, ...] | None) -> PreflightCheck:
    if sources is None:
        return _check(
            "source.selection",
            "pass",
            "ok",
            "No source selected; installation-wide workflow capabilities are checked.",
            remediations=_remediation(
                "check_source",
                "Run folio doctor SOURCE_OR_DIRECTORY for an exact source-specific decision.",
            ),
        )
    if not sources:
        return _check(
            "source.selection",
            "fail",
            "source_empty",
            "No supported non-empty source files were selected.",
            remediations=_remediation("select_source", "Select at least one supported source file."),
        )
    if any(not source.exists() for source in sources):
        return _check(
            "source.selection",
            "fail",
            "source_missing",
            "A selected source does not exist.",
            remediations=_remediation("check_source_path", "Review the source path and try again."),
        )
    if any(not source.is_file() or source.suffix.lower() not in _SUPPORTED_SUFFIXES for source in sources):
        return _check(
            "source.selection",
            "fail",
            "source_unsupported",
            "A selected source is not a supported file.",
            remediations=_remediation("select_supported_source", "Select a supported Folio source file."),
        )
    try:
        empty = any(source.stat().st_size == 0 for source in sources)
    except OSError:
        empty = True
    if empty:
        return _check(
            "source.selection",
            "fail",
            "source_empty",
            "A selected source is empty or unreadable.",
            remediations=_remediation("replace_empty_source", "Select a readable, non-empty source file."),
        )
    return _check("source.selection", "pass", "ok", "Selected sources are supported and readable.")


def _capability_value(
    capabilities: Mapping[str, Any] | None,
    name: str,
    default: Callable[[], Any],
) -> Any:
    if capabilities is None or name not in capabilities:
        return default()
    value = capabilities[name]
    return value() if callable(value) else value


def _available(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return bool(getattr(value, "available", False))


def _extraction_check(
    check_id: str,
    needed: bool,
    capability: TextExtractionCapability | bool,
    label: str,
) -> PreflightCheck:
    if not needed:
        return _skip(check_id, f"{label} extraction is not required for the selected sources.")
    if _available(capability):
        return _check(check_id, "pass", "ok", f"{label} extraction support is available.")
    return _check(
        check_id,
        "fail",
        "dependency_missing",
        f"{label} extraction support is unavailable.",
        remediations=_remediation(
            "install_dependency",
            f"Install the package support required for {label} extraction.",
        ),
    )


def _local_checks(
    needs: _SourceNeeds,
    config: FolioConfig,
    renderer: RendererCapability | bool | str | None,
    capabilities: Mapping[str, Any] | None,
) -> tuple[PreflightCheck, ...]:
    pptx = (
        _capability_value(capabilities, "pptx", inspect_pptx_extraction)
        if needs.pptx
        else False
    )
    pdf = (
        _capability_value(capabilities, "pdf", inspect_pdf_extraction)
        if needs.pdf
        else False
    )
    docx = (
        _capability_value(capabilities, "docx", inspect_docx_extraction)
        if needs.docx
        else False
    )
    poppler = (
        _capability_value(
            capabilities,
            "poppler",
            lambda: shutil.which("pdftoppm") is not None,
        )
        if needs.poppler
        else False
    )
    if not needs.renderer:
        office: RendererCapability | bool = False
    elif renderer is None:
        office = inspect_renderer(
            config.conversion.pptx_renderer
        )
    elif isinstance(renderer, str):
        office = inspect_renderer(renderer)
    else:
        office = renderer

    checks = [
        _extraction_check("extract.pptx", needs.pptx, pptx, "PPTX"),
        _extraction_check("extract.pdf", needs.pdf, pdf, "PDF"),
        _extraction_check("extract.docx", needs.docx, docx, "DOCX"),
    ]
    if not needs.poppler:
        checks.append(_skip("dependency.poppler", "Poppler is not required for the selected sources."))
    elif _available(poppler):
        checks.append(_check("dependency.poppler", "pass", "ok", "Poppler is available."))
    else:
        checks.append(
            _check(
                "dependency.poppler",
                "fail",
                "dependency_missing",
                "Poppler is unavailable for PDF rendering.",
                remediations=_remediation("install_poppler", "Install Poppler and ensure pdftoppm is on PATH."),
            )
        )
    if not needs.renderer:
        checks.append(_skip("renderer.office", "An Office renderer is not required for the selected sources."))
    elif _available(office):
        checks.append(_check("renderer.office", "pass", "ok", "The selected Office renderer is available."))
    else:
        checks.append(
            _check(
                "renderer.office",
                "fail",
                "renderer_missing",
                "The selected Office renderer is unavailable.",
                remediations=_remediation("install_renderer", "Install or select an available Office renderer."),
            )
        )
    return tuple(checks)


def _failure_result(
    profile: LLMProfile,
    outcome: str,
    reason: str,
) -> ProviderPreflightResult:
    return ProviderPreflightResult(
        provider=profile.provider,
        outcome=outcome,  # type: ignore[arg-type]
        reason_code=reason,
        configured_model=profile.model,
        probe_method="none",
        policy_warnings=model_policy_warnings(profile.provider, profile.model),
        message="The configured model could not be validated.",
    )


def _probe_profile(
    config: FolioConfig,
    profile: LLMProfile,
    env_values: Mapping[str, str],
    credential_resolver: CredentialResolver,
    provider_resolver: ProviderResolver,
) -> _ProfileProbe:
    try:
        credentials = credential_resolver(config, profile, env_values)
    except ProviderConfigurationError as exc:
        if exc.code == "missing_base_url":
            return _ProfileProbe(profile, None, None, "gateway", "gateway_missing")
        if exc.code == "invalid_base_url":
            return _ProfileProbe(profile, None, None, "gateway", "gateway_invalid")
        return _ProfileProbe(profile, None, None, "credentials", "credential_missing")
    except (OSError, ValueError):
        return _ProfileProbe(profile, None, None, "credentials", "credential_missing")

    try:
        adapter = provider_resolver(profile.provider)
        client = adapter.create_client(
            api_key_env=profile.api_key_env,
            base_url_env=profile.base_url_env,
            credentials=credentials,
        )
    except (ImportError, ModuleNotFoundError):
        return _ProfileProbe(profile, None, None, "credentials", "sdk_missing")
    except ProviderConfigurationError as exc:
        if exc.code == "missing_base_url":
            return _ProfileProbe(profile, None, None, "gateway", "gateway_missing")
        if exc.code == "invalid_base_url":
            return _ProfileProbe(profile, None, None, "gateway", "gateway_invalid")
        return _ProfileProbe(profile, None, None, "credentials", "credential_missing")
    except Exception:
        return _ProfileProbe(profile, None, None, "credentials", "credential_missing")

    settings = config.providers.get(profile.provider, ProviderRuntimeSettings())
    try:
        result = adapter.preflight(client, profile.model, settings)
    except Exception:
        result = _failure_result(
            profile,
            "inconclusive",
            "model_lookup_inconclusive",
        )
    if not isinstance(result, ProviderPreflightResult):
        result = _failure_result(
            profile,
            "inconclusive",
            "model_lookup_inconclusive",
        )
    if result.outcome != "available":
        return _ProfileProbe(profile, None, result, "model", result.reason_code)

    prepared = PreparedLLMProfile(
        name=profile.name,
        provider=profile.provider,
        model=profile.model,
        api_key_env=profile.api_key_env,
        base_url_env=profile.base_url_env,
        settings=settings,
        semantic_class=classify_model(profile.provider, profile.model),
        adapter=adapter,
        client=client,
        credentials=credentials,
        preflight_result=result,
    )
    return _ProfileProbe(profile, prepared, result)


def _llm_failure_status(require_llm: bool) -> str:
    return "fail" if require_llm else "warn"


def _primary_checks(
    probe: _ProfileProbe,
    require_llm: bool,
) -> tuple[PreflightCheck, PreflightCheck, PreflightCheck]:
    severity = _llm_failure_status(require_llm)
    if probe.domain == "credentials":
        code = probe.reason or "credential_missing"
        credential = _check(
            "llm.credentials",
            severity,
            code,
            "The selected LLM profile cannot create a provider client.",
            remediations=_remediation("configure_credentials", "Configure a complete API credential cohort for this profile."),
        )
        gateway = _skip("llm.gateway", "Gateway readiness was not checked because credentials are unavailable.")
        model = _skip("llm.model", "Model readiness was not checked because the provider client is unavailable.")
        return credential, gateway, model
    if probe.domain == "gateway":
        credential = _check("llm.credentials", "pass", "ok", "The selected profile API credential is available.")
        code = probe.reason or "gateway_invalid"
        env_name = probe.profile.base_url_env or "<configured gateway variable>"
        gateway_problem = "missing" if code == "gateway_missing" else "invalid"
        gateway = _check(
            "llm.gateway",
            severity,
            code,
            (
                f"Gateway variable {env_name!r}, referenced by base_url_env, is "
                f"{gateway_problem}; no public endpoint fallback is allowed."
            ),
            remediations=_remediation(
                "configure_gateway",
                (
                    f"Set {env_name!r} to a valid gateway URL in the same "
                    "credential cohort, or remove base_url_env from the profile "
                    "to intentionally use the provider public endpoint."
                ),
            ),
        )
        model = _skip("llm.model", "Model readiness was not checked because gateway readiness failed.")
        return credential, gateway, model

    credential = _check("llm.credentials", "pass", "ok", "The selected profile credential cohort is complete.")
    gateway_message = (
        "The explicitly configured gateway is valid."
        if probe.profile.base_url_env
        else "The profile intentionally uses the provider public endpoint."
    )
    gateway = _check("llm.gateway", "pass", "ok", gateway_message)
    if probe.result is None:
        model = _check(
            "llm.model",
            severity,
            "model_lookup_inconclusive",
            "Configured model lookup was inconclusive; LLM analysis will be skipped.",
            remediations=_remediation("review_model", "Review the configured model ID and provider access."),
        )
    elif probe.result.outcome == "available":
        model = _check("llm.model", "pass", "ok", "The configured primary model is available.")
    else:
        code = (
            "model_unavailable"
            if probe.result.outcome == "unavailable"
            else "model_lookup_inconclusive"
        )
        model = _check(
            "llm.model",
            severity,
            code,
            (
                "Configured model is unavailable; LLM analysis will be skipped."
                if code == "model_unavailable"
                else "Configured model lookup was inconclusive; LLM analysis will be skipped."
            ),
            remediations=_remediation("review_model", "Review the configured model ID."),
            suggestions=probe.result.suggestions,
        )
    return credential, gateway, model


def _policy_check(probes: Iterable[_ProfileProbe]) -> PreflightCheck:
    warnings = []
    dynamic = False
    for probe in probes:
        if classify_model(probe.profile.provider, probe.profile.model) == "dynamic_alias":
            dynamic = True
        warnings.extend(model_policy_warnings(probe.profile.provider, probe.profile.model))
    if warnings:
        suggestions = tuple(
            dict.fromkeys(
                warning.suggested_model
                for warning in warnings
                if warning.suggested_model is not None
            )
        )[:3]
        retired = any(warning.code == "model_retired" for warning in warnings)
        code = "model_retired" if retired else "model_deprecated"
        message = (
            "A configured model is retired; no model ID was changed automatically."
            if retired
            else (
                "A configured model is deprecated; no model ID was changed "
                "automatically."
            )
        )
        return _check(
            "model.policy",
            "warn",
            code,
            message,
            remediations=_remediation("review_model_policy", "Review the dated model-policy suggestion before editing configuration."),
            suggestions=suggestions,
        )
    if dynamic:
        return _check(
            "model.policy",
            "warn",
            "dynamic_alias",
            "A configured dynamic alias may change behavior between runs; cross-run cache reuse is disabled.",
            remediations=_remediation("pin_model", "Consider configuring an exact stable model ID."),
        )
    return _check("model.policy", "pass", "ok", "Configured model IDs have no active policy warnings.")


def run_preflight(
    sources: Iterable[Path | str] | None,
    config: FolioConfig | None,
    task: str = "convert",
    llm_profile: str | None = None,
    require_llm: bool = False,
    config_error: Exception | str | None = None,
    renderer: RendererCapability | bool | str | None = None,
    capabilities: Mapping[str, Any] | None = None,
    *,
    profile_resolver: ProfileResolver | None = None,
    credential_resolver: CredentialResolver | None = None,
    provider_resolver: ProviderResolver | None = None,
) -> PreflightReport:
    """Compute one immutable readiness decision before command output exists.

    ``sources=None`` requests installation-wide doctor behavior.  An empty
    iterable is an empty selection and therefore fails without an LLM probe.
    Test and embedding callers may inject the three resolution boundaries; a
    normal CLI run uses the shared config and provider implementations.
    """

    selected = None if sources is None else tuple(Path(item) for item in sources)
    config_issue = config_error is not None or config is None
    resolved_primary: LLMProfile | None = None
    resolved_fallbacks: Sequence[LLMProfile] = ()
    resolver = profile_resolver or _default_profile_resolver
    if not config_issue:
        try:
            resolved_primary, resolved_fallbacks = resolver(
                config, task, llm_profile  # type: ignore[arg-type]
            )
        except (KeyError, TypeError, ValueError):
            config_issue = True

    config_check = (
        _check(
            "config.structure",
            "fail",
            "config_invalid",
            "Configuration structure or LLM routing is invalid.",
            remediations=_remediation("repair_config", "Review folio.yaml and its selected LLM route."),
        )
        if config_issue
        else _check("config.structure", "pass", "ok", "Configuration structure and route references are valid.")
    )
    source_check = _source_check(selected)

    if config is None:
        # Capability defaults are not safe to infer from an invalid or absent
        # conversion configuration.  Preserve the fixed shape and fail closed.
        local = tuple(
            _skip(check_id, "This check was not run because configuration is invalid.")
            for check_id in LOCAL_CHECK_IDS[2:]
        )
    else:
        needs = _source_needs(selected)
        try:
            local = _local_checks(needs, config, renderer, capabilities)
        except (OSError, TypeError, ValueError):
            local = (
                _check("extract.pptx", "fail", "dependency_missing", "PPTX capability inspection failed."),
                _check("extract.pdf", "fail", "dependency_missing", "PDF capability inspection failed."),
                _check("extract.docx", "fail", "dependency_missing", "DOCX capability inspection failed."),
                _check("dependency.poppler", "fail", "dependency_missing", "Poppler capability inspection failed."),
                _check("renderer.office", "fail", "renderer_missing", "Office renderer capability inspection failed."),
            )

    local_failed = config_check.status == "fail" or source_check.status == "fail" or any(
        check.status == "fail" for check in local
    )
    if config is None:
        needs = _source_needs(selected)

    if local_failed:
        llm_checks = tuple(
            _skip(check_id, "LLM readiness was not checked because local readiness failed.")
            for check_id in LLM_CHECK_IDS
        )
        return PreflightReport(
            ready=False,
            llm_mode="fail",
            checks=(config_check, source_check, *local, *llm_checks),
        )

    if not needs.llm:
        llm_checks = tuple(
            _skip(check_id, "LLM analysis is not applicable to the selected sources.")
            for check_id in LLM_CHECK_IDS
        )
        return PreflightReport(
            ready=True,
            llm_mode="skip",
            checks=(config_check, source_check, *local, *llm_checks),
        )

    assert config is not None and resolved_primary is not None
    profiles = (resolved_primary, *resolved_fallbacks)
    credential = credential_resolver or _default_credential_resolver
    provider = provider_resolver or get_provider
    try:
        env_values = config.load_env_file_for_profiles(profiles)
        env_error = False
    except (OSError, ValueError):
        env_values = {}
        env_error = True

    probes: dict[str, _ProfileProbe] = {}
    for profile in profiles:
        if profile.name in probes:
            continue
        if env_error:
            probes[profile.name] = _ProfileProbe(
                profile, None, None, "credentials", "credential_missing"
            )
        else:
            probes[profile.name] = _probe_profile(
                config, profile, env_values, credential, provider
            )

    primary_probe = probes[resolved_primary.name]
    credential_check, gateway_check, model_check = _primary_checks(
        primary_probe, require_llm
    )
    fallback_probes = [probes[profile.name] for profile in resolved_fallbacks]
    usable_fallbacks = tuple(
        probe.prepared for probe in fallback_probes if probe.prepared is not None
    )
    disabled = [probe for probe in fallback_probes if probe.prepared is None]
    if disabled:
        suggestions: list[str] = []
        for probe in disabled:
            if probe.result is not None:
                suggestions.extend(probe.result.suggestions)
        fallback_check = _check(
            "llm.fallbacks",
            "warn",
            "fallback_disabled",
            "One or more unavailable fallback profiles were disabled for this command.",
            remediations=_remediation("review_fallbacks", "Review disabled fallback profile credentials, gateway, SDK, and model access."),
            suggestions=tuple(dict.fromkeys(suggestions))[:3],
        )
    else:
        fallback_check = _check(
            "llm.fallbacks",
            "pass",
            "ok",
            (
                "All configured fallback profiles are available."
                if fallback_probes
                else "No fallback profiles are configured."
            ),
        )
    policy_check = _policy_check(probes.values())

    primary_available = primary_probe.prepared is not None
    llm_mode = "run" if primary_available else ("fail" if require_llm else "skip")
    ready = llm_mode != "fail"
    prepared_route = (
        PreparedLLMRoute(
            primary=primary_probe.prepared,
            fallbacks=usable_fallbacks,  # type: ignore[arg-type]
        )
        if primary_probe.prepared is not None
        else None
    )
    return PreflightReport(
        ready=ready,
        llm_mode=llm_mode,
        checks=(
            config_check,
            source_check,
            *local,
            credential_check,
            gateway_check,
            model_check,
            fallback_check,
            policy_check,
        ),
        prepared_route=prepared_route,
    )


def validate_setup_model(
    request: Any,
    *,
    provider_resolver: ProviderResolver | None = None,
) -> ProviderPreflightResult:
    """Validate one in-memory setup candidate without local/source checks."""

    provider_name = getattr(request, "provider", "")
    model = getattr(request, "model", "")
    api_key_env = getattr(request, "api_key_env", "")
    base_url_env = getattr(request, "base_url_env", "")
    api_key = getattr(request, "api_key", "")
    base_url = getattr(request, "base_url", None)

    def result(outcome: str, reason: str) -> ProviderPreflightResult:
        return ProviderPreflightResult(
            provider=provider_name,
            outcome=outcome,  # type: ignore[arg-type]
            reason_code=reason,
            configured_model=model,
            probe_method="none",
            policy_warnings=model_policy_warnings(provider_name, model),
            message="The setup model could not be validated.",
        )

    if not isinstance(api_key, str) or not api_key:
        return result("unavailable", "credential_missing")
    if base_url_env:
        if not isinstance(base_url, str) or not base_url:
            return result("unavailable", "gateway_missing")
        try:
            validate_gateway_url(base_url, environment_variable=base_url_env)
        except ProviderConfigurationError as exc:
            return result(
                "unavailable",
                "gateway_missing" if exc.code == "missing_base_url" else "gateway_invalid",
            )

    credentials = ResolvedCredentials(
        source="env_file",
        api_key_env=api_key_env,
        api_key=api_key,
        base_url_env=base_url_env,
        base_url=base_url if base_url_env else None,
    )
    try:
        adapter = (provider_resolver or get_provider)(provider_name)
        client = adapter.create_client(
            api_key_env=api_key_env,
            base_url_env=base_url_env,
            credentials=credentials,
        )
    except (ImportError, ModuleNotFoundError):
        return result("unavailable", "sdk_missing")
    except ProviderConfigurationError as exc:
        if exc.code == "missing_base_url":
            return result("unavailable", "gateway_missing")
        if exc.code == "invalid_base_url":
            return result("unavailable", "gateway_invalid")
        return result("unavailable", "credential_missing")
    except Exception:
        return result("inconclusive", "model_lookup_inconclusive")

    try:
        checked = adapter.preflight(client, model, ProviderRuntimeSettings())
    except Exception:
        return result("inconclusive", "model_lookup_inconclusive")
    if not isinstance(checked, ProviderPreflightResult):
        return result("inconclusive", "model_lookup_inconclusive")
    return checked


__all__ = [
    "CHECK_IDS",
    "REASON_CODES",
    "PreflightCheck",
    "PreflightRemediation",
    "PreflightReport",
    "PreparedLLMProfile",
    "PreparedLLMRoute",
    "run_preflight",
    "validate_setup_model",
]
