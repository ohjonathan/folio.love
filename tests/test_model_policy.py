"""Contract tests for the dated Folio model policy."""

import pytest

from folio.llm.model_policy import (
    DEFAULT_MODELS,
    MODEL_POLICY_VERSION,
    classify_model,
    default_model_for_provider,
    model_policy_warnings,
    rank_model_suggestions,
)


def test_policy_version_and_provider_defaults_are_pinned():
    assert MODEL_POLICY_VERSION == "2026-07-15.1"
    assert dict(DEFAULT_MODELS) == {
        "anthropic": "claude-sonnet-4-6",
        "openai": "gpt-5.6-terra",
        "google": "gemini-3.5-flash",
    }


@pytest.mark.parametrize("provider", ["anthropic", "openai", "google"])
def test_default_model_for_provider(provider):
    assert default_model_for_provider(provider) == DEFAULT_MODELS[provider]


def test_unknown_provider_default_is_rejected():
    with pytest.raises(ValueError, match="Unknown LLM provider"):
        default_model_for_provider("bogus")


@pytest.mark.parametrize(
    ("provider", "model"),
    [
        ("anthropic", "claude-sonnet-4-6"),
        ("anthropic", "claude-opus-4-6"),
        ("openai", "gpt-5.6-terra"),
        ("google", "gemini-3.5-flash"),
    ],
)
def test_pinned_models_are_stable(provider, model):
    assert classify_model(provider, model) == "stable"


def test_google_latest_is_dynamic_only_when_explicitly_configured():
    model = "gemini-3.5-flash-latest"
    assert classify_model("google", model) == "dynamic_alias"
    assert (
        classify_model("google", model, explicitly_configured=False)
        == "stable"
    )


def test_explicit_unknown_is_preserved_as_unknown():
    configured = "gpt-private-enterprise-snapshot"
    assert classify_model("openai", configured) == "explicit_unknown"
    assert configured == "gpt-private-enterprise-snapshot"


def test_retirement_warning_is_advisory_and_exact():
    configured = "claude-sonnet-4-20250514"
    warnings = model_policy_warnings("anthropic", configured)
    assert configured == "claude-sonnet-4-20250514"
    assert len(warnings) == 1
    assert warnings[0].code == "model_retired"
    assert warnings[0].suggested_model == "claude-sonnet-4-6"
    assert "20250514" not in warnings[0].message


def test_suggestions_are_deterministic_unique_and_capped_at_three():
    available = [
        "claude-opus-4-6",
        "claude-sonnet-4-6",
        "claude-haiku-4-5",
        "claude-sonnet-4-6",
        "claude-zeta-4-6",
    ]
    first = rank_model_suggestions(
        "anthropic", "claude-sonnet-4-20250514", available
    )
    second = rank_model_suggestions(
        "anthropic", "claude-sonnet-4-20250514", reversed(available)
    )
    assert first == second
    assert first[0] == "claude-sonnet-4-6"
    assert len(first) == 3
    assert len(set(first)) == len(first)


def test_suggestions_never_include_configured_id_or_exceed_hard_cap():
    suggestions = rank_model_suggestions(
        "google",
        "gemini-custom",
        ["gemini-custom", "a", "b", "c", "d"],
        limit=99,
    )
    assert "gemini-custom" not in suggestions
    assert len(suggestions) == 3


def test_negative_suggestion_limit_is_rejected():
    with pytest.raises(ValueError, match="non-negative"):
        rank_model_suggestions("openai", "gpt-x", [], limit=-1)
