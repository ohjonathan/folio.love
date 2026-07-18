"""LLM provider adapters.

Each adapter encapsulates provider-specific SDK logic behind the
AnalysisProvider protocol.
"""

from __future__ import annotations

import base64
from itertools import islice
import os
import re
from typing import Any
from urllib.parse import urlparse

from .model_policy import model_policy_warnings, rank_model_suggestions
from .types import (
    AnalysisProvider,
    ErrorDisposition,
    ImagePart,
    ProviderConfigurationError,
    ProviderInput,
    ProviderOutput,
    ProviderPreflightResult,
    ProviderRuntimeSettings,
    ResolvedCredentials,
    TokenUsage,
    validate_gateway_url,
)

_PREFLIGHT_TIMEOUT_SECONDS = 5.0
_PREFLIGHT_RECORD_LIMIT = 20
_SAFE_MODEL_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,255}$")

_DEFAULT_API_KEY_ENV = {
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "google": "GEMINI_API_KEY",
}


# Anthropic rejects non-default sampling parameters for these dated public
# model IDs. Keep this exact so private gateways and future IDs retain their
# configured request semantics until the policy is deliberately refreshed.
_ANTHROPIC_MODELS_WITHOUT_TEMPERATURE = frozenset(
    {
        "claude-sonnet-5",
        "claude-opus-4-7",
        "claude-opus-4-8",
        "claude-fable-5",
        "claude-mythos-5",
    }
)


def _parse_retry_after(headers) -> float | None:
    """Extract Retry-After seconds from response headers."""
    if headers is None:
        return None
    val = None
    if hasattr(headers, "get"):
        val = headers.get("retry-after") or headers.get("Retry-After")
    if val is None:
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None


def _anthropic_rejects_temperature(model: str) -> bool:
    """Return whether a dated public Claude ID rejects temperature."""

    return model in _ANTHROPIC_MODELS_WITHOUT_TEMPERATURE


def _anthropic_visible_text(content: Any) -> str:
    """Join visible text blocks without exposing thinking/refusal content."""

    try:
        blocks = iter(content)
    except TypeError:
        return ""
    visible: list[str] = []
    for block in blocks:
        if isinstance(block, dict):
            block_type = block.get("type")
            block_text = block.get("text")
        else:
            block_type = getattr(block, "type", None)
            block_text = getattr(block, "text", None)
        if block_type == "text" and isinstance(block_text, str):
            visible.append(block_text)
    return "".join(visible)


def _resolve_base_url(base_url_env: str) -> str | None:
    """Resolve an explicit custom gateway URL, failing closed when configured."""

    if not base_url_env:
        return None
    value = os.environ.get(base_url_env)
    if not isinstance(value, str) or value == "":
        raise ProviderConfigurationError(
            "missing_base_url",
            environment_variable=base_url_env,
        )
    return validate_gateway_url(value, environment_variable=base_url_env)


def _format_preflight_error(exc: Exception) -> str:
    """Render a compact warning reason for model preflight failures."""
    message = str(exc).strip()
    return _truncate_message(message or type(exc).__name__)


def _truncate_message(message: str, max_chars: int = 200) -> str:
    """Clamp long warning text to keep logs readable."""
    text = message.strip()
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 3].rstrip() + "..."


def _uses_custom_openai_base_url(client: Any) -> bool:
    """Detect whether an OpenAI client targets a non-default base URL."""
    base_url = getattr(client, "base_url", None)
    if base_url is None:
        return False
    text = str(base_url).strip()
    if not text:
        return False
    parsed = urlparse(text)
    hostname = parsed.hostname
    if not hostname:
        return False
    return hostname != "api.openai.com"


def _openai_lookup_client(client: Any, timeout_seconds: float) -> Any | None:
    """Build a per-request timeout-scoped OpenAI client when supported."""
    with_options = getattr(client, "with_options", None)
    if not callable(with_options):
        return None
    try:
        configured = with_options(timeout=timeout_seconds)
    except Exception:
        # Client/gateway setup failures become a fixed inconclusive result;
        # raw SDK exceptions never enter the structured preflight record.
        return None
    return configured if configured is not None else None


def _resolve_client_credentials(
    provider: str,
    api_key_env: str,
    base_url_env: str,
    credentials: ResolvedCredentials | None,
) -> ResolvedCredentials:
    """Resolve legacy process credentials or validate a frozen cohort."""

    if credentials is not None:
        if not credentials.api_key:
            raise ProviderConfigurationError(
                "missing_api_key",
                environment_variable=credentials.api_key_env,
            )
        if credentials.base_url_env and credentials.base_url is None:
            raise ProviderConfigurationError(
                "missing_base_url",
                environment_variable=credentials.base_url_env,
            )
        base_url = credentials.base_url
        if base_url is not None:
            base_url = validate_gateway_url(
                base_url,
                environment_variable=credentials.base_url_env,
            )
        return ResolvedCredentials(
            source=credentials.source,
            api_key_env=credentials.api_key_env,
            api_key=credentials.api_key,
            base_url_env=credentials.base_url_env,
            base_url=base_url,
        )

    env_var = api_key_env or _DEFAULT_API_KEY_ENV[provider]
    api_key = os.environ.get(env_var)
    if not isinstance(api_key, str) or api_key == "":
        raise ProviderConfigurationError(
            "missing_api_key",
            environment_variable=env_var,
        )
    return ResolvedCredentials(
        source="process",
        api_key_env=env_var,
        api_key=api_key,
        base_url_env=base_url_env,
        base_url=_resolve_base_url(base_url_env),
    )


def _model_id(record: Any, provider: str) -> str | None:
    """Extract a provider model ID from one sanitized list record."""

    if isinstance(record, str):
        value = record
    elif isinstance(record, dict):
        value = record.get("id") or record.get("name") or record.get("model")
    else:
        value = (
            getattr(record, "id", None)
            or getattr(record, "name", None)
            or getattr(record, "model", None)
        )
    if not isinstance(value, str) or not value:
        return None
    if provider == "google" and value.startswith("models/"):
        value = value[len("models/") :]
    # Provider model IDs are the only response-derived values eligible for
    # suggestions.  Constrain them to a compact identifier grammar so a
    # malicious or malformed list payload cannot inject arbitrary response
    # text into human or JSON diagnostics.
    if not _SAFE_MODEL_ID_RE.fullmatch(value):
        return None
    return value


def _bounded_model_ids(response: Any, provider: str) -> tuple[tuple[str, ...], int]:
    """Read at most the first 20 records from one list response/page."""

    if isinstance(response, dict):
        records = response.get("data") or response.get("models") or ()
    else:
        data = getattr(response, "data", None)
        if data is not None:
            records = data
        elif provider == "google" and getattr(response, "page", None) is not None:
            # google-genai's Pager iterator transparently retrieves subsequent
            # pages. Reading its current page directly preserves the one-list,
            # one-page preflight bound.
            records = response.page
        elif provider == "google" and not isinstance(response, (list, tuple)):
            # An unknown Google iterable may also paginate on iteration. Treat
            # its contents as inconclusive rather than triggering hidden I/O.
            records = ()
        else:
            records = response
    try:
        first_page = tuple(islice(iter(records), _PREFLIGHT_RECORD_LIMIT))
    except TypeError:
        first_page = ()
    model_ids: list[str] = []
    for record in first_page:
        value = _model_id(record, provider)
        if value is not None:
            model_ids.append(value)
    return tuple(model_ids), len(first_page)


def _is_definitive_model_not_found(exc: Exception) -> bool:
    """Recognize only an explicit HTTP 404 without inspecting response text."""

    candidates = (
        getattr(exc, "status_code", None),
        getattr(exc, "status", None),
        getattr(getattr(exc, "response", None), "status_code", None),
        getattr(getattr(exc, "response", None), "status", None),
    )
    return any(value == 404 for value in candidates)


def _preflight_result(
    provider: str,
    model: str,
    *,
    outcome: str,
    probe_method: str,
    call_count: int,
    model_ids: tuple[str, ...] = (),
    record_count: int | None = None,
) -> ProviderPreflightResult:
    """Build one sanitized result without retaining provider exception data."""

    if outcome == "available":
        reason_code = "ok"
        message = "Configured model is available."
        suggestions: tuple[str, ...] = ()
    elif outcome == "unavailable":
        reason_code = "model_unavailable"
        message = "Configured model is unavailable."
        suggestions = rank_model_suggestions(provider, model, model_ids)
    else:
        reason_code = "model_lookup_inconclusive"
        message = "Configured model lookup was inconclusive."
        suggestions = rank_model_suggestions(provider, model, model_ids)
    return ProviderPreflightResult(
        provider=provider,
        outcome=outcome,  # type: ignore[arg-type]
        reason_code=reason_code,
        configured_model=model,
        probe_method=probe_method,
        call_count=call_count,
        record_count=(
            min(record_count, _PREFLIGHT_RECORD_LIMIT)
            if record_count is not None
            else min(len(model_ids), _PREFLIGHT_RECORD_LIMIT)
        ),
        suggestions=suggestions,
        policy_warnings=model_policy_warnings(provider, model),
        message=message,
    )


def _run_model_lookup(
    provider: str,
    model: str,
    *,
    retrieve: Any,
    list_models: Any,
    retrieve_label: str = "retrieve",
) -> ProviderPreflightResult:
    """Run at most one retrieve/get and one bounded list request."""

    call_count = 0
    methods: list[str] = []
    definitive_not_found = False
    if callable(retrieve):
        methods.append(retrieve_label)
        call_count += 1
        try:
            retrieve()
        except Exception as exc:
            # A bounded list can confirm presence, but absence from a prefix is
            # conclusive only when the exact lookup returned an explicit 404.
            definitive_not_found = _is_definitive_model_not_found(exc)
        else:
            return _preflight_result(
                provider,
                model,
                outcome="available",
                probe_method=retrieve_label,
                call_count=call_count,
            )

    if callable(list_models):
        methods.append("list")
        call_count += 1
        try:
            model_ids, record_count = _bounded_model_ids(list_models(), provider)
        except Exception:
            return _preflight_result(
                provider,
                model,
                outcome=(
                    "unavailable" if definitive_not_found else "inconclusive"
                ),
                probe_method="+".join(methods),
                call_count=call_count,
            )
        outcome = (
            "available"
            if model in model_ids
            else ("unavailable" if definitive_not_found else "inconclusive")
        )
        return _preflight_result(
            provider,
            model,
            outcome=outcome,
            probe_method="+".join(methods),
            call_count=call_count,
            model_ids=model_ids,
            record_count=record_count,
        )

    return _preflight_result(
        provider,
        model,
        outcome="unavailable" if definitive_not_found else "inconclusive",
        probe_method="+".join(methods) or "unsupported",
        call_count=call_count,
    )


class AnthropicAnalysisProvider:
    """Anthropic Claude provider adapter."""

    provider_name: str = "anthropic"
    endpoint_name: str = "messages"

    def create_client(
        self,
        api_key_env: str = "",
        base_url_env: str = "",
        *,
        credentials: ResolvedCredentials | None = None,
    ) -> Any:
        """Create an Anthropic client with SDK auto-retry disabled."""
        resolved = _resolve_client_credentials(
            self.provider_name,
            api_key_env,
            base_url_env,
            credentials,
        )
        import anthropic

        kwargs: dict[str, Any] = {
            "api_key": resolved.api_key,
            "max_retries": 0,  # Folio manages retries
        }
        if resolved.base_url is not None:
            kwargs["base_url"] = resolved.base_url

        return anthropic.Anthropic(**kwargs)

    def preflight(
        self,
        client: Any,
        model: str,
        settings: ProviderRuntimeSettings | None = None,
    ) -> ProviderPreflightResult:
        """Probe Anthropic model availability without sending content."""

        del settings  # model lookup is bounded independently of runtime settings
        with_options = getattr(client, "with_options", None)
        if callable(with_options):
            try:
                lookup_client = with_options(timeout=_PREFLIGHT_TIMEOUT_SECONDS)
            except Exception:
                lookup_client = None
        else:
            lookup_client = None
        if lookup_client is None:
            return _preflight_result(
                self.provider_name,
                model,
                outcome="inconclusive",
                probe_method="unsupported",
                call_count=0,
            )
        models_api = getattr(lookup_client, "models", None)
        retrieve_method = getattr(models_api, "retrieve", None)
        list_method = getattr(models_api, "list", None)
        return _run_model_lookup(
            self.provider_name,
            model,
            retrieve=(
                (lambda: retrieve_method(model)) if callable(retrieve_method) else None
            ),
            list_models=(
                (lambda: list_method(limit=_PREFLIGHT_RECORD_LIMIT))
                if callable(list_method)
                else None
            ),
        )

    def analyze(
        self,
        client: Any,
        model: str,
        inp: ProviderInput,
    ) -> ProviderOutput:
        """Run analysis via Anthropic Messages API.

        Formats one user message with one text block and one image block
        per ImagePart. Ignores ImagePart.detail (Anthropic does not expose
        per-image detail tuning).
        """
        content: list[dict] = []

        # Image blocks first
        for image_part in inp.images:
            image_data = base64.b64encode(image_part.image_data).decode("utf-8")
            content.append({
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": image_part.media_type,
                    "data": image_data,
                },
            })

        # Text block
        content.append({
            "type": "text",
            "text": inp.prompt,
        })

        kwargs: dict[str, Any] = {
            "model": model,
            "max_tokens": inp.max_tokens,
            "timeout": inp.timeout_seconds or 120.0,
            "messages": [{"role": "user", "content": content}],
        }
        if not _anthropic_rejects_temperature(model):
            kwargs["temperature"] = inp.temperature
        if inp.system_prompt:
            kwargs["system"] = inp.system_prompt

        response = client.messages.create(**kwargs)

        truncated = getattr(response, "stop_reason", None) == "max_tokens"
        raw_text = _anthropic_visible_text(response.content)

        # Extract token usage
        usage = TokenUsage()
        resp_usage = getattr(response, "usage", None)
        if resp_usage:
            input_tokens = getattr(resp_usage, "input_tokens", 0) or 0
            output_tokens = getattr(resp_usage, "output_tokens", 0) or 0
            usage = TokenUsage(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=input_tokens + output_tokens,
            )

        return ProviderOutput(
            raw_text=raw_text,
            truncated=truncated,
            provider_name=self.provider_name,
            model_name=model,
            usage=usage,
        )

    def classify_error(self, exc: Exception) -> ErrorDisposition:
        """Classify Anthropic exceptions per spec §6.3."""
        try:
            import anthropic
        except ImportError:
            return ErrorDisposition.permanent()

        retry_after = None
        if hasattr(exc, "response") and hasattr(exc.response, "headers"):
            retry_after = _parse_retry_after(exc.response.headers)

        # Transient: retry / fallback eligible
        if isinstance(exc, anthropic.RateLimitError):
            return ErrorDisposition.transient(retry_after)
        if isinstance(exc, anthropic.InternalServerError):
            return ErrorDisposition.transient(retry_after)
        if isinstance(exc, anthropic.APIConnectionError):
            return ErrorDisposition.transient()
        if isinstance(exc, anthropic.APITimeoutError):
            return ErrorDisposition.transient()
        # Permanent: do NOT retry or fall back
        if isinstance(exc, anthropic.AuthenticationError):
            return ErrorDisposition.permanent()
        if isinstance(exc, anthropic.PermissionDeniedError):
            return ErrorDisposition.permanent()
        if isinstance(exc, anthropic.BadRequestError):
            return ErrorDisposition.permanent()
        # Default: treat unknown as permanent
        return ErrorDisposition.permanent()


class OpenAIAnalysisProvider:
    """OpenAI GPT provider adapter."""

    provider_name: str = "openai"
    endpoint_name: str = "chat_completions"

    def create_client(
        self,
        api_key_env: str = "",
        base_url_env: str = "",
        *,
        credentials: ResolvedCredentials | None = None,
    ) -> Any:
        """Create an OpenAI client."""
        resolved = _resolve_client_credentials(
            self.provider_name,
            api_key_env,
            base_url_env,
            credentials,
        )
        from openai import OpenAI

        kwargs: dict[str, Any] = {
            "api_key": resolved.api_key,
            "max_retries": 0,
        }
        if resolved.base_url is not None:
            kwargs["base_url"] = resolved.base_url

        return OpenAI(**kwargs)

    def preflight(
        self,
        client: Any,
        model: str,
        settings: ProviderRuntimeSettings | None = None,
    ) -> ProviderPreflightResult:
        """Probe OpenAI model availability with bounded model APIs only."""

        del settings
        lookup_client = _openai_lookup_client(client, _PREFLIGHT_TIMEOUT_SECONDS)
        if lookup_client is None:
            return _preflight_result(
                self.provider_name,
                model,
                outcome="inconclusive",
                probe_method="unsupported",
                call_count=0,
            )
        models_api = getattr(lookup_client, "models", None)
        retrieve_method = getattr(models_api, "retrieve", None)
        list_method = getattr(models_api, "list", None)
        return _run_model_lookup(
            self.provider_name,
            model,
            retrieve=(
                (lambda: retrieve_method(model)) if callable(retrieve_method) else None
            ),
            list_models=(lambda: list_method()) if callable(list_method) else None,
        )

    def analyze(
        self,
        client: Any,
        model: str,
        inp: ProviderInput,
    ) -> ProviderOutput:
        """Run analysis via OpenAI Chat Completions API with vision.

        Builds one user message with one text content part and one
        image_url part per ImagePart. Uses data URI base64 encoding.
        """
        content: list[dict] = []

        # Image parts
        for image_part in inp.images:
            image_data = base64.b64encode(image_part.image_data).decode("utf-8")
            detail = image_part.detail or "auto"
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:{image_part.media_type};base64,{image_data}",
                    "detail": detail,
                },
            })

        # Text part
        content.append({
            "type": "text",
            "text": inp.prompt,
        })

        messages: list[dict[str, Any]] = []
        if inp.system_prompt:
            messages.append({"role": "system", "content": inp.system_prompt})
        messages.append({"role": "user", "content": content})

        kwargs: dict[str, Any] = {
            "model": model,
            "timeout": inp.timeout_seconds or 120.0,
            "messages": messages,
        }
        # GPT-5.x: uses max_completion_tokens, does not accept temperature
        if model.startswith("gpt-5"):
            kwargs["max_completion_tokens"] = inp.max_tokens
        else:
            kwargs["max_tokens"] = inp.max_tokens
            kwargs["temperature"] = inp.temperature
        if inp.require_store_false:
            kwargs["store"] = False

        response = client.chat.completions.create(**kwargs)

        choice = response.choices[0]
        truncated = getattr(choice, "finish_reason", None) == "length"
        raw_text = choice.message.content or ""

        # Extract token usage
        usage = TokenUsage()
        resp_usage = getattr(response, "usage", None)
        if resp_usage:
            input_tokens = getattr(resp_usage, "prompt_tokens", 0) or 0
            output_tokens = getattr(resp_usage, "completion_tokens", 0) or 0
            total_tokens = getattr(resp_usage, "total_tokens", 0) or 0
            usage = TokenUsage(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens or (input_tokens + output_tokens),
            )

        return ProviderOutput(
            raw_text=raw_text,
            truncated=truncated,
            provider_name=self.provider_name,
            model_name=model,
            usage=usage,
        )

    def classify_error(self, exc: Exception) -> ErrorDisposition:
        """Classify OpenAI exceptions per spec §6.3."""
        try:
            from openai import (
                RateLimitError, APIConnectionError, APITimeoutError,
                InternalServerError, AuthenticationError,
                PermissionDeniedError, BadRequestError,
            )
        except ImportError:
            return ErrorDisposition.permanent()

        retry_after = None
        if hasattr(exc, "response") and hasattr(exc.response, "headers"):
            retry_after = _parse_retry_after(exc.response.headers)

        # Transient: retry / fallback eligible
        if isinstance(exc, RateLimitError):
            return ErrorDisposition.transient(retry_after)
        if isinstance(exc, APIConnectionError):
            return ErrorDisposition.transient()
        if isinstance(exc, APITimeoutError):
            return ErrorDisposition.transient()
        if isinstance(exc, InternalServerError):
            return ErrorDisposition.transient(retry_after)
        # Permanent: do NOT retry or fall back
        if isinstance(exc, AuthenticationError):
            return ErrorDisposition.permanent()
        if isinstance(exc, PermissionDeniedError):
            return ErrorDisposition.permanent()
        if isinstance(exc, BadRequestError):
            return ErrorDisposition.permanent()
        # Default: treat unknown as permanent
        return ErrorDisposition.permanent()


class GoogleAnalysisProvider:
    """Google Gemini provider adapter."""

    provider_name: str = "google"
    endpoint_name: str = "generate_content"

    def create_client(
        self,
        api_key_env: str = "",
        base_url_env: str = "",
        *,
        credentials: ResolvedCredentials | None = None,
    ) -> Any:
        """Create a Google GenAI client."""
        resolved = _resolve_client_credentials(
            self.provider_name,
            api_key_env,
            base_url_env,
            credentials,
        )
        from google import genai

        kwargs: dict[str, Any] = {
            "api_key": resolved.api_key,
        }
        if resolved.base_url is not None:
            kwargs["http_options"] = {"base_url": resolved.base_url}

        return genai.Client(**kwargs)

    def preflight(
        self,
        client: Any,
        model: str,
        settings: ProviderRuntimeSettings | None = None,
    ) -> ProviderPreflightResult:
        """Probe Google model availability with one get and one list page."""

        del settings
        models_api = getattr(client, "models", None)
        model_getter = getattr(models_api, "get", None)
        list_method = getattr(models_api, "list", None)
        timeout_ms = int(_PREFLIGHT_TIMEOUT_SECONDS * 1000)
        return _run_model_lookup(
            self.provider_name,
            model,
            retrieve=(lambda: model_getter(
                    model=model,
                    config={"http_options": {"timeout": timeout_ms}},
                )) if callable(model_getter) else None,
            list_models=(lambda: list_method(
                    config={
                        "page_size": _PREFLIGHT_RECORD_LIMIT,
                        "http_options": {"timeout": timeout_ms},
                    }
                )) if callable(list_method) else None,
            retrieve_label="get",
        )

    def analyze(
        self,
        client: Any,
        model: str,
        inp: ProviderInput,
    ) -> ProviderOutput:
        """Run analysis via Google GenAI API.

        Uses one text part and one inline image part per ImagePart.
        When any image has detail="high", sets request-level high media
        resolution on GenerateContentConfig.
        """
        from google.genai import types

        contents = []

        # Image parts
        for image_part in inp.images:
            contents.append(
                types.Part.from_bytes(
                    data=image_part.image_data,
                    mime_type=image_part.media_type,
                )
            )

        # Text part
        contents.append(inp.prompt)

        # Config
        config_kwargs: dict[str, Any] = {
            "max_output_tokens": inp.max_tokens,
            "http_options": {"timeout": int((inp.timeout_seconds or 120.0) * 1000)},
            "temperature": inp.temperature,
        }
        if inp.system_prompt:
            config_kwargs["system_instruction"] = inp.system_prompt

        # High media resolution when any image requests it
        any_high = any(
            img.detail == "high" for img in inp.images
        )
        if any_high:
            # Use SDK enum per Gemini API docs; string fallback for older SDK versions
            try:
                config_kwargs["media_resolution"] = types.MediaResolution.MEDIA_RESOLUTION_HIGH
            except AttributeError:
                config_kwargs["media_resolution"] = "MEDIA_RESOLUTION_HIGH"

        response = client.models.generate_content(
            model=model,
            contents=contents,
            config=types.GenerateContentConfig(**config_kwargs),
        )

        raw_text = response.text or ""
        # Gemini uses finish_reason STOP for normal, MAX_TOKENS for truncated
        truncated = False
        if response.candidates:
            finish = getattr(response.candidates[0], "finish_reason", None)
            finish_name = getattr(finish, "name", None)
            finish_value = getattr(finish, "value", None)
            rendered_finish = finish_name or finish_value or finish
            if rendered_finish:
                normalized_finish = str(rendered_finish).upper().rsplit(".", 1)[-1]
                truncated = normalized_finish == "MAX_TOKENS"

        # Extract token usage
        usage = TokenUsage()
        usage_meta = getattr(response, "usage_metadata", None)
        if usage_meta:
            input_tokens = getattr(usage_meta, "prompt_token_count", 0) or 0
            output_tokens = getattr(usage_meta, "candidates_token_count", 0) or 0
            total_tokens = getattr(usage_meta, "total_token_count", 0) or 0
            usage = TokenUsage(
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                total_tokens=total_tokens or (input_tokens + output_tokens),
            )

        return ProviderOutput(
            raw_text=raw_text,
            truncated=truncated,
            provider_name=self.provider_name,
            model_name=model,
            usage=usage,
        )

    def classify_error(self, exc: Exception) -> ErrorDisposition:
        """Classify Google GenAI exceptions per spec §6.3."""
        exc_name = type(exc).__name__
        # Transient: retry / fallback eligible
        # Google does not consistently expose Retry-After
        if "ResourceExhausted" in exc_name or "429" in str(exc):
            return ErrorDisposition.transient()
        if "ServiceUnavailable" in exc_name:
            return ErrorDisposition.transient()
        if "InternalServerError" in exc_name or "InternalError" in exc_name:
            return ErrorDisposition.transient()
        if "DeadlineExceeded" in exc_name:
            return ErrorDisposition.transient()
        # Permanent
        if "PermissionDenied" in exc_name:
            return ErrorDisposition.permanent()
        return ErrorDisposition.permanent()
