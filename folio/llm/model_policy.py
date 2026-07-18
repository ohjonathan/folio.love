"""Central, dated policy for provider model identifiers.

The policy is intentionally advisory.  Explicitly configured model IDs are
classified and warned about, but never rewritten or silently substituted.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Iterable, Literal, Mapping


MODEL_POLICY_VERSION = "2026-07-16.2"

DEFAULT_MODELS: Mapping[str, str] = MappingProxyType(
    {
        "anthropic": "claude-sonnet-5",
        "openai": "gpt-5.6-terra",
        "google": "gemini-3.5-flash",
    }
)

ModelSemanticClass = Literal["stable", "dynamic_alias", "explicit_unknown"]
ModelLifecycleState = Literal["deprecated", "retired"]


@dataclass(frozen=True)
class ModelPolicyWarning:
    """A safe, advisory warning about a configured model ID."""

    code: str
    message: str
    suggested_model: str | None = None


@dataclass(frozen=True)
class _ModelLifecycle:
    """Dated lifecycle metadata for an exact provider model ID."""

    state: ModelLifecycleState
    migration_target: str
    retirement_date: str


_MODEL_LIFECYCLES: Mapping[tuple[str, str], _ModelLifecycle] = MappingProxyType(
    {
        ("anthropic", "claude-sonnet-4-20250514"): _ModelLifecycle(
            state="retired",
            # Anthropic's retirement table points first to Sonnet 4.6.  The
            # current Folio policy collapses that chain through Anthropic's
            # documented drop-in Sonnet 5 upgrade so new configuration does
            # not target the previous generation.
            migration_target="claude-sonnet-5",
            retirement_date="2026-06-15",
        ),
        ("anthropic", "claude-opus-4-20250514"): _ModelLifecycle(
            state="retired",
            migration_target="claude-opus-4-8",
            retirement_date="2026-06-15",
        ),
        ("anthropic", "claude-opus-4-1-20250805"): _ModelLifecycle(
            state="deprecated",
            migration_target="claude-opus-4-8",
            retirement_date="2026-08-05",
        ),
    }
)

_KNOWN_STABLE_MODELS: Mapping[str, frozenset[str]] = MappingProxyType(
    {
        "anthropic": frozenset(
            {
                "claude-sonnet-5",
                "claude-sonnet-4-6",
                "claude-opus-4-6",
                "claude-opus-4-7",
                "claude-opus-4-8",
                "claude-fable-5",
                "claude-mythos-5",
            }
        ),
        "openai": frozenset({"gpt-5.6-terra"}),
        "google": frozenset({"gemini-3.5-flash"}),
    }
)


def default_model_for_provider(provider: str) -> str:
    """Return the current setup/default model for a supported provider."""

    try:
        return DEFAULT_MODELS[provider]
    except KeyError as exc:
        supported = ", ".join(sorted(DEFAULT_MODELS))
        raise ValueError(
            f"Unknown LLM provider {provider!r}. Supported: {supported}"
        ) from exc


def classify_model(
    provider: str,
    model: str,
    *,
    explicitly_configured: bool = True,
) -> ModelSemanticClass:
    """Classify a configured ID without resolving or changing it.

    Google IDs ending exactly in ``-latest`` are dynamic only when supplied by
    the user. Anthropic's dateless Sonnet 5 and curated 4.x IDs are pinned
    release identifiers, not aliases. IDs not represented in this dated policy
    remain explicit and usable, but are classified as ``explicit_unknown``.
    """

    if provider not in DEFAULT_MODELS:
        return "explicit_unknown"
    if (provider, model) in _MODEL_LIFECYCLES:
        return "explicit_unknown"
    if explicitly_configured and provider == "google" and model.endswith("-latest"):
        return "dynamic_alias"
    if model in _KNOWN_STABLE_MODELS[provider]:
        return "stable"
    if not explicitly_configured:
        return "stable"
    return "explicit_unknown"


def model_policy_warnings(
    provider: str,
    model: str,
) -> tuple[ModelPolicyWarning, ...]:
    """Return safe advisory warnings for an exact configured model ID."""

    lifecycle = _MODEL_LIFECYCLES.get((provider, model))
    if lifecycle is None:
        return ()
    if lifecycle.state == "retired":
        message = (
            "The configured model is retired; review the suggested pinned "
            "migration target before changing configuration."
        )
    else:
        message = (
            "The configured model is deprecated and is scheduled to retire on "
            f"{lifecycle.retirement_date}; review the suggested pinned migration target "
            "before changing configuration."
        )
    return (
        ModelPolicyWarning(
            code=f"model_{lifecycle.state}",
            message=message,
            suggested_model=lifecycle.migration_target,
        ),
    )


def rank_model_suggestions(
    provider: str,
    configured_model: str,
    available_ids: Iterable[str],
    *,
    limit: int = 3,
) -> tuple[str, ...]:
    """Rank at most ``limit`` advisory IDs deterministically.

    The caller supplies IDs returned by the same provider, so this function
    never mixes providers. Ranking favors the known lifecycle migration target,
    then the dated provider default, then IDs sharing the longest prefix with
    the configured ID.  Suggestions never mutate the configured value.
    """

    if limit < 0:
        raise ValueError("limit must be non-negative")
    limit = min(limit, 3)
    candidates = {
        candidate
        for candidate in available_ids
        if isinstance(candidate, str)
        and candidate
        and candidate != configured_model
        and (provider, candidate) not in _MODEL_LIFECYCLES
    }
    lifecycle = _MODEL_LIFECYCLES.get((provider, configured_model))
    migration_target = lifecycle.migration_target if lifecycle is not None else None
    default = DEFAULT_MODELS.get(provider)

    def common_prefix_length(left: str, right: str) -> int:
        length = 0
        for a, b in zip(left, right):
            if a != b:
                break
            length += 1
        return length

    def sort_key(candidate: str) -> tuple[int, int, int, int, str]:
        semantic = classify_model(provider, candidate)
        return (
            0 if candidate == migration_target else 1,
            0 if candidate == default else 1,
            0 if semantic == "stable" else 1,
            -common_prefix_length(configured_model, candidate),
            candidate,
        )

    return tuple(sorted(candidates, key=sort_key)[:limit])


__all__ = [
    "DEFAULT_MODELS",
    "MODEL_POLICY_VERSION",
    "ModelPolicyWarning",
    "ModelSemanticClass",
    "classify_model",
    "default_model_for_provider",
    "model_policy_warnings",
    "rank_model_suggestions",
]
