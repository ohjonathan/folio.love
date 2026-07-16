"""Contract types for the LLM provider abstraction.

All providers must conform to the AnalysisProvider protocol.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Optional, Protocol, runtime_checkable
from urllib.parse import urlsplit

from .model_policy import ModelPolicyWarning


# ---------------------------------------------------------------------------
# Image and token types
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ImagePart:
    """A single image payload for a provider request."""

    image_data: bytes
    role: str  # "global", "tile_q1", "tile_q2", "tile_q3", "tile_q4", "region"
    media_type: str  # "image/png", "image/jpeg"
    detail: str | None = None  # "auto", "high", or None


@dataclass(frozen=True)
class TokenUsage:
    """Normalized token usage from a provider response."""

    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0


# ---------------------------------------------------------------------------
# Error classification
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ErrorDisposition:
    """How the orchestrator should handle a provider error.

    Replaces the former enum with a structured dataclass that can carry
    Retry-After information from provider responses.
    """

    kind: Literal["transient", "permanent"]
    retry_after_seconds: float | None = None

    def __post_init__(self):
        if self.kind not in ("transient", "permanent"):
            raise ValueError(
                f"ErrorDisposition.kind must be 'transient' or 'permanent', "
                f"got {self.kind!r}"
            )

    @classmethod
    def transient(cls, retry_after: float | None = None) -> ErrorDisposition:
        """Convenience: create a transient disposition."""
        return cls(kind="transient", retry_after_seconds=retry_after)

    @classmethod
    def permanent(cls) -> ErrorDisposition:
        """Convenience: create a permanent disposition."""
        return cls(kind="permanent")


# ---------------------------------------------------------------------------
# Provider input / output
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ProviderInput:
    """Input payload for a single LLM analysis call.

    Provider adapters receive pre-encoded image bytes via `images`.
    They format provider-native requests but do not decide which
    images to send or resize them.
    """

    prompt: str
    system_prompt: str | None = None
    images: tuple[ImagePart, ...] = ()
    max_tokens: int = 4096
    temperature: float = 0.0
    require_store_false: bool = False
    timeout_seconds: float | None = None


@dataclass(frozen=True)
class ProviderOutput:
    """Normalized output from a provider call."""

    raw_text: str
    truncated: bool = False
    provider_name: str = ""
    model_name: str = ""
    usage: TokenUsage = field(default_factory=TokenUsage)


# ---------------------------------------------------------------------------
# Provider runtime settings
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ProviderRuntimeSettings:
    """Per-provider rate-limit and retry configuration."""

    rate_limit_rpm: int = 50
    rate_limit_tpm: int | None = None
    max_attempts: int = 3
    base_delay_seconds: float = 1.0
    max_delay_seconds: float = 60.0
    allowed_endpoints: tuple[str, ...] = ()
    excluded_endpoints: tuple[str, ...] = ()
    require_store_false: bool = False
    # Initial output-token budget for interaction-ingest analysis calls.
    # Truncated responses may be retried at a larger budget, up to the
    # interaction-analysis ceiling of 32768 tokens.
    interaction_max_tokens: int = 8192


# ---------------------------------------------------------------------------
# Resolved credentials and provider preflight
# ---------------------------------------------------------------------------


ProviderConfigurationCode = Literal[
    "missing_api_key",
    "missing_base_url",
    "invalid_base_url",
]


class ProviderConfigurationError(ValueError):
    """A sanitized provider-configuration failure.

    The exception deliberately stores only a stable code and, when useful, an
    environment-variable name.  Secret values and gateway URLs are never
    retained in the exception or its representation.
    """

    _MESSAGES = {
        "missing_api_key": "API key is missing or blank",
        "missing_base_url": "configured gateway value is missing or blank",
        "invalid_base_url": "configured gateway URL is invalid",
    }

    def __init__(
        self,
        code: ProviderConfigurationCode,
        *,
        environment_variable: str = "",
    ) -> None:
        if code not in self._MESSAGES:
            raise ValueError(f"Unknown provider configuration error code: {code!r}")
        self.code = code
        self.environment_variable = environment_variable
        variable = f" ({environment_variable})" if environment_variable else ""
        super().__init__(f"{self._MESSAGES[code]}{variable}")

    def __repr__(self) -> str:
        return (
            f"ProviderConfigurationError(code={self.code!r}, "
            f"environment_variable={self.environment_variable!r})"
        )


def validate_gateway_url(
    value: str,
    *,
    environment_variable: str = "",
) -> str:
    """Validate a configured HTTP(S) gateway without normalizing its value."""

    def invalid() -> ProviderConfigurationError:
        return ProviderConfigurationError(
            "invalid_base_url",
            environment_variable=environment_variable,
        )

    if not isinstance(value, str) or not value:
        raise ProviderConfigurationError(
            "missing_base_url",
            environment_variable=environment_variable,
        )
    if any(ord(char) < 32 or ord(char) == 127 or char.isspace() for char in value):
        raise invalid()
    if "\\" in value:
        raise invalid()
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except (TypeError, ValueError):
        raise invalid() from None
    if parsed.scheme.lower() not in {"http", "https"}:
        raise invalid()
    if not parsed.netloc or not parsed.hostname:
        raise invalid()
    if parsed.username is not None or parsed.password is not None:
        raise invalid()
    if parsed.query or parsed.fragment:
        raise invalid()
    if port is not None and not 1 <= port <= 65535:
        raise invalid()
    return value


@dataclass(frozen=True)
class ResolvedCredentials:
    """One indivisible process- or env-file credential cohort."""

    source: Literal["process", "env_file"]
    api_key_env: str
    api_key: str = field(repr=False)
    base_url_env: str = ""
    base_url: str | None = field(default=None, repr=False)

    def __post_init__(self) -> None:
        if self.source not in ("process", "env_file"):
            raise ValueError(
                "ResolvedCredentials.source must be 'process' or 'env_file'"
            )
        if not isinstance(self.api_key_env, str):
            raise ValueError("ResolvedCredentials.api_key_env must be a string")
        if not isinstance(self.api_key, str):
            raise ValueError("ResolvedCredentials.api_key must be a string")
        if not isinstance(self.base_url_env, str):
            raise ValueError("ResolvedCredentials.base_url_env must be a string")
        if self.base_url is not None and not isinstance(self.base_url, str):
            raise ValueError("ResolvedCredentials.base_url must be a string or None")


@dataclass(frozen=True)
class ProviderPreflightResult:
    """Sanitized, bounded result of a provider model lookup."""

    provider: str
    outcome: Literal["available", "unavailable", "inconclusive"]
    reason_code: str
    configured_model: str
    probe_method: str
    call_count: int = 0
    record_count: int = 0
    suggestions: tuple[str, ...] = ()
    policy_warnings: tuple[ModelPolicyWarning, ...] = ()
    message: str = ""

    def __post_init__(self) -> None:
        if self.outcome not in ("available", "unavailable", "inconclusive"):
            raise ValueError(f"Invalid provider preflight outcome: {self.outcome!r}")
        if (
            isinstance(self.call_count, bool)
            or not isinstance(self.call_count, int)
            or not 0 <= self.call_count <= 2
        ):
            raise ValueError("Provider preflight call_count must be from 0 through 2")
        if (
            isinstance(self.record_count, bool)
            or not isinstance(self.record_count, int)
            or not 0 <= self.record_count <= 20
        ):
            raise ValueError(
                "Provider preflight record_count must be from 0 through 20"
            )
        if len(self.suggestions) > 3:
            raise ValueError("Provider preflight suggestions are capped at three")
        if any(not isinstance(item, str) for item in self.suggestions):
            raise ValueError("Provider preflight suggestions must be strings")

    def __bool__(self) -> bool:
        """Keep legacy warning checks useful while callers migrate to outcome."""

        return self.outcome != "available"

    def __str__(self) -> str:
        return self.message or self.reason_code


@dataclass(frozen=True)
class ExecutionProfile:
    """A fully resolved provider + model + settings bundle for runtime use."""

    provider: str
    model: str
    api_key_env: str
    settings: ProviderRuntimeSettings = field(
        default_factory=ProviderRuntimeSettings
    )


# ---------------------------------------------------------------------------
# Provider protocol
# ---------------------------------------------------------------------------


@runtime_checkable
class AnalysisProvider(Protocol):
    """Protocol that every LLM provider adapter must satisfy."""

    provider_name: str
    endpoint_name: str  # "messages", "chat_completions", "generate_content"

    def create_client(
        self,
        api_key_env: str = "",
        base_url_env: str = "",
        *,
        credentials: ResolvedCredentials | None = None,
    ) -> Any:
        """Return a provider-native SDK client instance.

        Args:
            api_key_env: Environment variable name for the API key.
                If empty, the provider uses its default env var.
            base_url_env: Optional environment variable name for a custom
                gateway base URL. If non-empty, a missing or invalid value
                fails closed.
            credentials: Optional already-resolved process/env-file cohort.
                When supplied, adapters do not read environment variables.

        Called once per pass. SDK auto-retry MUST be disabled;
        Folio manages its own retry/fallback policy.
        """
        ...

    def preflight(
        self,
        client: Any,
        model: str,
        settings: ProviderRuntimeSettings | None = None,
    ) -> ProviderPreflightResult:
        """Run a bounded, content-free model availability lookup.

        Returns:
            A sanitized structured result. Implementations do not raise for
            ordinary provider/API lookup failure.
        """
        ...

    def analyze(
        self,
        client: Any,
        model: str,
        inp: ProviderInput,
    ) -> ProviderOutput:
        """Run a single analysis call and return normalized output."""
        ...

    def classify_error(self, exc: Exception) -> ErrorDisposition:
        """Classify an exception as transient or permanent."""
        ...


# Reusable orchestration aliases for resolved fallback specs and live clients.
ProviderClient = tuple["AnalysisProvider", Any]
FallbackProfileSpec = tuple[str, str, str, str]
FallbackProviderClient = tuple["AnalysisProvider", Any, str, str]


# ---------------------------------------------------------------------------
# Orchestration types (used by config, converter, analysis)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ResolvedLLMProfile:
    """A fully resolved profile ready for use."""

    name: str
    provider: str
    model: str
    api_key_env: str


@dataclass(frozen=True)
class ResolvedLLMRoute:
    """A fully resolved route with primary profile and optional fallbacks."""

    primary: ResolvedLLMProfile
    fallbacks: list[ResolvedLLMProfile] = field(default_factory=list)


@dataclass
class StageLLMMetadata:
    """Metadata collected from a single analysis stage (pass)."""

    provider: str = ""
    model: str = ""
    slide_count: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    fallback_activated: bool = False
    fallback_provider: Optional[str] = None
    fallback_model: Optional[str] = None
    # PR 2: token tracking for future _extraction_metadata
    usage_total: TokenUsage = field(default_factory=TokenUsage)
    per_slide_usage: dict[int, TokenUsage] = field(default_factory=dict)
    # Per-slide provider tracking for mixed-provider provenance
    per_slide_providers: dict[int, tuple[str, str]] = field(default_factory=dict)
