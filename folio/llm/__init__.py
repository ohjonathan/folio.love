"""LLM provider abstraction layer.

Exposes contract types, a registry for provider lookup, and a shared
runtime for rate-limited, retried provider calls.
"""

from .types import (
    AnalysisProvider,
    ErrorDisposition,
    ExecutionProfile,
    ImagePart,
    ProviderConfigurationError,
    ProviderInput,
    ProviderOutput,
    ProviderPreflightResult,
    ProviderRuntimeSettings,
    ResolvedCredentials,
    ResolvedLLMProfile,
    ResolvedLLMRoute,
    StageLLMMetadata,
    TokenUsage,
    validate_gateway_url,
)
from .model_policy import (
    DEFAULT_MODELS,
    MODEL_POLICY_VERSION,
    ModelPolicyWarning,
    classify_model,
    default_model_for_provider,
    model_policy_warnings,
    rank_model_suggestions,
)
from .registry import get_provider, list_providers
from .runtime import RateLimiter, execute_with_retry

__all__ = [
    "AnalysisProvider",
    "ErrorDisposition",
    "ExecutionProfile",
    "ImagePart",
    "DEFAULT_MODELS",
    "MODEL_POLICY_VERSION",
    "ModelPolicyWarning",
    "ProviderConfigurationError",
    "ProviderInput",
    "ProviderOutput",
    "ProviderPreflightResult",
    "ProviderRuntimeSettings",
    "RateLimiter",
    "ResolvedCredentials",
    "ResolvedLLMProfile",
    "ResolvedLLMRoute",
    "StageLLMMetadata",
    "TokenUsage",
    "classify_model",
    "default_model_for_provider",
    "execute_with_retry",
    "get_provider",
    "list_providers",
    "model_policy_warnings",
    "rank_model_suggestions",
    "validate_gateway_url",
]
