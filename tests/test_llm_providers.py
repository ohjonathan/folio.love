"""Tests for LLM provider abstraction layer."""

import os
import json
import sys
import tempfile
import logging
from enum import Enum
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from folio.llm import get_provider, list_providers
from folio.llm.types import (
    AnalysisProvider,
    ErrorDisposition,
    ImagePart,
    ProviderInput,
    ProviderOutput,
    ProviderConfigurationError,
    ProviderPreflightResult,
    ProviderRuntimeSettings,
    ResolvedCredentials,
    ResolvedLLMProfile,
    ResolvedLLMRoute,
    StageLLMMetadata,
    TokenUsage,
    validate_gateway_url,
)
from folio.llm.providers import (
    AnthropicAnalysisProvider,
    GoogleAnalysisProvider,
    OpenAIAnalysisProvider,
    _anthropic_rejects_temperature,
    _anthropic_visible_text,
    _format_preflight_error,
    _resolve_base_url,
    _uses_custom_openai_base_url,
)
from tests.llm_mocks import (
    make_anthropic_response, make_openai_response, make_google_response,
    make_pass1_json,
)


def _make_unique_png(index: int) -> bytes:
    """Create unique PNG-like bytes."""
    return (
        b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01'
        b'\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00'
        + bytes([index]) * 16
        + b'\x00\x00\x00\x00IEND\xaeB\x60\x82'
    )


class TestRegistry:
    """Test provider registry."""

    def test_get_anthropic(self):
        provider = get_provider("anthropic")
        assert provider.provider_name == "anthropic"
        assert isinstance(provider, AnthropicAnalysisProvider)

    def test_get_unknown_raises(self):
        with pytest.raises(ValueError, match="Unknown LLM provider 'bogus'"):
            get_provider("bogus")

    def test_list_providers(self):
        providers = list_providers()
        assert "anthropic" in providers
        assert isinstance(providers, list)

    def test_provider_satisfies_protocol(self):
        provider = get_provider("anthropic")
        assert isinstance(provider, AnalysisProvider)


class TestAnthropicProvider:
    """Test AnthropicAnalysisProvider."""

    @patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"})
    def test_create_client(self):
        provider = AnthropicAnalysisProvider()
        with patch("anthropic.Anthropic") as mock_cls:
            client = provider.create_client()
            mock_cls.assert_called_once_with(api_key="test-key", max_retries=0)

    def test_create_client_no_key_raises(self):
        provider = AnthropicAnalysisProvider()
        with patch.dict(os.environ, {}, clear=True):
            os.environ.pop("ANTHROPIC_API_KEY", None)
            with pytest.raises(ValueError, match="ANTHROPIC_API_KEY"):
                provider.create_client()

    @patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"})
    def test_analyze_returns_provider_output(self):
        provider = AnthropicAnalysisProvider()
        mock_client = MagicMock()
        mock_client.messages.create.return_value = make_anthropic_response(
            make_pass1_json()
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            img = Path(tmpdir) / "test.png"
            img.write_bytes(_make_unique_png(1))

            inp = ProviderInput(prompt="Analyze this", images=(ImagePart(image_data=img.read_bytes(), role="global", media_type="image/png"),), max_tokens=2048)
            output = provider.analyze(mock_client, "test-model", inp)

        assert isinstance(output, ProviderOutput)
        assert output.provider_name == "anthropic"
        assert output.model_name == "test-model"
        assert not output.truncated
        data = json.loads(output.raw_text)
        assert data["slide_type"] == "data"

    @patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"})
    def test_analyze_detects_truncation(self):
        provider = AnthropicAnalysisProvider()
        mock_client = MagicMock()
        mock_response = make_anthropic_response("partial", stop_reason="max_tokens")
        mock_client.messages.create.return_value = mock_response

        with tempfile.TemporaryDirectory() as tmpdir:
            img = Path(tmpdir) / "test.png"
            img.write_bytes(_make_unique_png(2))

            inp = ProviderInput(prompt="Analyze", images=(ImagePart(image_data=img.read_bytes(), role="global", media_type="image/png"),), max_tokens=2048)
            output = provider.analyze(mock_client, "test-model", inp)

        assert output.truncated is True

    @patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"})
    def test_analyze_multiple_images(self):
        """Multi-image support: provider embeds all images in request."""
        provider = AnthropicAnalysisProvider()
        mock_client = MagicMock()
        response_text = json.dumps({"slide_type": "data", "framework": "none",
                                     "evidence": [{"claim": "c", "quote": "q"}],
                                     "visual_description": "v", "key_data": "k",
                                     "main_insight": "i"})
        mock_response = make_anthropic_response(response_text)
        mock_client.messages.create.return_value = mock_response

        with tempfile.TemporaryDirectory() as tmpdir:
            imgs = []
            for i in range(3):
                img_path = Path(tmpdir) / f"test_{i}.png"
                img_path.write_bytes(_make_unique_png(100 + i))
                imgs.append(ImagePart(image_data=img_path.read_bytes(), role="global", media_type="image/png"))

            inp = ProviderInput(prompt="Analyze these", images=tuple(imgs), max_tokens=2048)
            output = provider.analyze(mock_client, "test-model", inp)

        assert isinstance(output, ProviderOutput)
        # Verify all 3 images were included in the API call
        call_args = mock_client.messages.create.call_args
        content_parts = call_args.kwargs.get("messages", [{}])[0].get("content", [])
        image_parts = [p for p in content_parts if p.get("type") == "image"]
        assert len(image_parts) == 3, f"Expected 3 images, got {len(image_parts)}"

    @patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"})
    def test_analyze_threads_system_prompt_separately(self):
        provider = AnthropicAnalysisProvider()
        mock_client = MagicMock()
        mock_client.messages.create.return_value = make_anthropic_response(make_pass1_json())

        inp = ProviderInput(prompt="User payload", system_prompt="System guidance", images=(), max_tokens=256)
        provider.analyze(mock_client, "test-model", inp)

        call_kwargs = mock_client.messages.create.call_args.kwargs
        assert call_kwargs["system"] == "System guidance"
        assert call_kwargs["messages"][0]["content"][-1]["text"] == "User payload"

    def test_analyze_ignores_thinking_and_joins_visible_text_blocks(self):
        provider = AnthropicAnalysisProvider()
        mock_client = MagicMock()
        response = make_anthropic_response("unused")
        response.content = [
            SimpleNamespace(type="thinking", thinking="must not be exposed"),
            SimpleNamespace(type="text", text='{"slide_type":'),
            {"type": "text", "text": '"data"}'},
            SimpleNamespace(type="redacted_thinking", data="redacted"),
        ]
        mock_client.messages.create.return_value = response

        output = provider.analyze(
            mock_client,
            "claude-sonnet-5",
            ProviderInput(prompt="Analyze", images=(), max_tokens=256),
        )

        assert output.raw_text == '{"slide_type":"data"}'
        assert "must not be exposed" not in output.raw_text

    def test_visible_text_extraction_without_text_blocks_is_empty(self):
        content = [
            SimpleNamespace(type="thinking", thinking="private"),
            {"type": "refusal", "refusal": "no"},
        ]

        assert _anthropic_visible_text(content) == ""

    @pytest.mark.parametrize(
        "model",
        [
            "claude-sonnet-5",
            "claude-opus-4-7",
            "claude-opus-4-8",
            "claude-fable-5",
            "claude-mythos-5",
        ],
    )
    def test_current_models_omit_temperature(self, model):
        """Current Anthropic models reject non-default sampling parameters."""
        provider = AnthropicAnalysisProvider()
        mock_client = MagicMock()
        mock_client.messages.create.return_value = make_anthropic_response(
            make_pass1_json()
        )

        inp = ProviderInput(prompt="Analyze", images=(), max_tokens=256, temperature=0.0)
        provider.analyze(mock_client, model, inp)

        assert "temperature" not in mock_client.messages.create.call_args.kwargs

    def test_older_model_preserves_temperature(self):
        """Older and private-compatible routes retain the existing request shape."""
        provider = AnthropicAnalysisProvider()
        mock_client = MagicMock()
        mock_client.messages.create.return_value = make_anthropic_response(
            make_pass1_json()
        )

        inp = ProviderInput(prompt="Analyze", images=(), max_tokens=256, temperature=0.25)
        provider.analyze(mock_client, "claude-sonnet-4-6", inp)

        assert mock_client.messages.create.call_args.kwargs["temperature"] == 0.25

    @pytest.mark.parametrize(
        ("model", "expected"),
        [
            ("claude-sonnet-5", True),
            ("claude-fable-5", True),
            ("claude-mythos-5", True),
            ("claude-opus-4-8", True),
            ("claude-opus-4-7", True),
            ("claude-sonnet-4-6", False),
            ("claude-sonnet-4-20250514", False),
            ("claude-opus-4-7-20260701", False),
            ("claude-private-5", False),
            ("enterprise-claude-5", False),
            ("claude-private-latest", False),
        ],
    )
    def test_temperature_compatibility_classification(self, model, expected):
        assert _anthropic_rejects_temperature(model) is expected

    def test_classify_error_rate_limit(self):
        provider = AnthropicAnalysisProvider()
        try:
            import anthropic
            exc = anthropic.RateLimitError(
                message="Rate limited",
                response=MagicMock(status_code=429),
                body=None,
            )
            assert provider.classify_error(exc).kind == "transient"
        except ImportError:
            pytest.skip("anthropic not installed")

    def test_classify_error_auth(self):
        provider = AnthropicAnalysisProvider()
        try:
            import anthropic
            exc = anthropic.AuthenticationError(
                message="Unauthorized",
                response=MagicMock(status_code=401),
                body=None,
            )
            assert provider.classify_error(exc).kind == "permanent"
        except ImportError:
            pytest.skip("anthropic not installed")

    def test_classify_error_generic(self):
        provider = AnthropicAnalysisProvider()
        assert provider.classify_error(RuntimeError("boom")).kind == "permanent"

    def test_classify_error_timeout(self):
        """B1: APITimeoutError must be transient."""
        provider = AnthropicAnalysisProvider()
        try:
            import anthropic
            exc = anthropic.APITimeoutError(request=MagicMock())
            assert provider.classify_error(exc).kind == "transient"
        except ImportError:
            pytest.skip("anthropic not installed")

    def test_classify_error_permission_denied(self):
        """B1: PermissionDeniedError must be permanent."""
        provider = AnthropicAnalysisProvider()
        try:
            import anthropic
            exc = anthropic.PermissionDeniedError(
                message="Forbidden",
                response=MagicMock(status_code=403),
                body=None,
            )
            assert provider.classify_error(exc).kind == "permanent"
        except ImportError:
            pytest.skip("anthropic not installed")


class TestContractTypes:
    """Test data types freeze correctly."""

    def test_provider_input_frozen(self):
        inp = ProviderInput(prompt="Test", images=())
        with pytest.raises(AttributeError):
            inp.prompt = "New"  # type: ignore

    def test_provider_output_frozen(self):
        out = ProviderOutput(raw_text="test", truncated=False)
        with pytest.raises(AttributeError):
            out.raw_text = "changed"  # type: ignore

    def test_resolved_profile_frozen(self):
        profile = ResolvedLLMProfile(
            name="default", provider="anthropic",
            model="claude-sonnet-4-20250514", api_key_env="ANTHROPIC_API_KEY",
        )
        with pytest.raises(AttributeError):
            profile.name = "other"  # type: ignore

    def test_stage_metadata_mutable(self):
        meta = StageLLMMetadata()
        meta.provider = "anthropic"
        meta.model = "test"
        assert meta.provider == "anthropic"

    def test_resolved_route(self):
        primary = ResolvedLLMProfile(
            name="default", provider="anthropic",
            model="claude-sonnet-4-20250514", api_key_env="ANTHROPIC_API_KEY",
        )
        fallback = ResolvedLLMProfile(
            name="fallback", provider="openai",
            model="gpt-4o", api_key_env="OPENAI_API_KEY",
        )
        route = ResolvedLLMRoute(primary=primary, fallbacks=[fallback])
        assert route.primary.provider == "anthropic"
        assert len(route.fallbacks) == 1
        assert route.fallbacks[0].provider == "openai"


class TestProviderRegistration:
    """Test that all providers are registered and accessible."""

    def test_openai_registered(self):
        provider = get_provider("openai")
        assert provider.provider_name == "openai"

    def test_google_registered(self):
        provider = get_provider("google")
        assert provider.provider_name == "google"

    def test_list_includes_all(self):
        providers = list_providers()
        assert "anthropic" in providers
        assert "openai" in providers
        assert "google" in providers


class TestBYOCredentialWiring:
    """Test BYO api_key_env support across all adapters."""

    @patch.dict(os.environ, {"MY_CUSTOM_KEY": "custom-test-key"})
    def test_anthropic_custom_env_var(self):
        provider = get_provider("anthropic")
        with patch("anthropic.Anthropic") as mock_cls:
            provider.create_client(api_key_env="MY_CUSTOM_KEY")
            mock_cls.assert_called_once_with(api_key="custom-test-key", max_retries=0)

    @patch.dict(os.environ, {
        "MY_CUSTOM_KEY": "custom-test-key",
        "ANTHROPIC_BASE_URL": "https://gateway.example/anthropic",
    })
    def test_anthropic_base_url_env(self):
        provider = get_provider("anthropic")
        with patch("anthropic.Anthropic") as mock_cls:
            provider.create_client(
                api_key_env="MY_CUSTOM_KEY",
                base_url_env="ANTHROPIC_BASE_URL",
            )
            mock_cls.assert_called_once_with(
                api_key="custom-test-key",
                base_url="https://gateway.example/anthropic",
                max_retries=0,
            )

    @patch.dict(os.environ, {"OPENAI_API_KEY": "openai-test-key"})
    def test_openai_base_url_env_missing_fails_closed(self):
        provider = get_provider("openai")
        openai_module = MagicMock()
        openai_ctor = MagicMock()
        openai_module.OpenAI = openai_ctor
        with patch.dict(sys.modules, {"openai": openai_module}):
            with pytest.raises(ProviderConfigurationError) as captured:
                provider.create_client(base_url_env="OPENAI_BASE_URL")
        assert captured.value.code == "missing_base_url"
        openai_ctor.assert_not_called()

    @patch.dict(os.environ, {
        "OPENAI_API_KEY": "openai-test-key",
        "OPENAI_BASE_URL": "https://gateway.example/openai/v1",
    })
    def test_openai_base_url_env(self):
        provider = get_provider("openai")
        openai_module = MagicMock()
        openai_ctor = MagicMock()
        openai_module.OpenAI = openai_ctor
        with patch.dict(sys.modules, {"openai": openai_module}):
            provider.create_client(base_url_env="OPENAI_BASE_URL")
        openai_ctor.assert_called_once_with(
            api_key="openai-test-key",
            base_url="https://gateway.example/openai/v1",
            max_retries=0,
        )

    @patch.dict(os.environ, {
        "GEMINI_API_KEY": "gemini-test-key",
        "GEMINI_BASE_URL": "https://gateway.example/google",
    })
    def test_google_base_url_env(self):
        provider = get_provider("google")
        google_module = MagicMock()
        genai_module = MagicMock()
        google_module.genai = genai_module
        with patch.dict(sys.modules, {"google": google_module, "google.genai": genai_module}):
            provider.create_client(base_url_env="GEMINI_BASE_URL")
        genai_module.Client.assert_called_once_with(
            api_key="gemini-test-key",
            http_options={"base_url": "https://gateway.example/google"},
        )

    @pytest.mark.parametrize(
        ("provider_name", "module_names"),
        [
            ("anthropic", {"anthropic": MagicMock()}),
            ("openai", {"openai": MagicMock()}),
            (
                "google",
                {"google": MagicMock(), "google.genai": MagicMock()},
            ),
        ],
    )
    def test_resolved_credentials_do_not_read_or_mix_process_environment(
        self, provider_name, module_names
    ):
        if provider_name == "anthropic":
            constructor = module_names["anthropic"].Anthropic
        elif provider_name == "openai":
            constructor = module_names["openai"].OpenAI
        else:
            module_names["google"].genai = module_names["google.genai"]
            constructor = module_names["google.genai"].Client
        credentials = ResolvedCredentials(
            source="env_file",
            api_key_env="PROFILE_KEY",
            api_key="file-key",
            base_url_env="PROFILE_GATEWAY",
            base_url="https://file-gateway.example/v1",
        )
        with patch.dict(
            os.environ,
            {
                "PROFILE_KEY": "process-key",
                "PROFILE_GATEWAY": "https://process-gateway.example/v1",
            },
            clear=True,
        ):
            with patch.dict(sys.modules, module_names):
                get_provider(provider_name).create_client(credentials=credentials)
        kwargs = constructor.call_args.kwargs
        assert kwargs["api_key"] == "file-key"
        if provider_name == "google":
            assert kwargs["http_options"]["base_url"] == "https://file-gateway.example/v1"
        else:
            assert kwargs["base_url"] == "https://file-gateway.example/v1"

    def test_resolved_gateway_is_revalidated_before_sdk_construction(self):
        provider = get_provider("openai")
        credentials = ResolvedCredentials(
            source="env_file",
            api_key_env="OPENAI_KEY",
            api_key="key",
            base_url_env="OPENAI_GATEWAY",
            base_url="https://user:password@gateway.example/path?secret=yes",
        )
        openai_module = MagicMock()
        with patch.dict(sys.modules, {"openai": openai_module}):
            with pytest.raises(ProviderConfigurationError) as captured:
                provider.create_client(credentials=credentials)
        assert captured.value.code == "invalid_base_url"
        openai_module.OpenAI.assert_not_called()

    def test_anthropic_custom_env_var_missing_raises(self):
        provider = get_provider("anthropic")
        with patch.dict(os.environ, {}, clear=True):
            os.environ.pop("NONEXISTENT_KEY", None)
            with pytest.raises(ValueError, match="NONEXISTENT_KEY"):
                provider.create_client(api_key_env="NONEXISTENT_KEY")

    def test_google_default_env_var_is_gemini(self):
        """Verify Google adapter defaults to GEMINI_API_KEY, not GOOGLE_API_KEY."""
        provider = get_provider("google")
        with patch.dict(os.environ, {}, clear=True):
            os.environ.pop("GEMINI_API_KEY", None)
            try:
                provider.create_client()
            except ImportError:
                pytest.skip("google-genai not installed")
            except ValueError as e:
                assert "GEMINI_API_KEY" in str(e)


class TestBaseUrlResolution:
    """Test environment-driven gateway URL resolution."""

    def test_empty_base_url_env_name_returns_none(self):
        assert _resolve_base_url("") is None

    def test_missing_env_fails_closed(self):
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ProviderConfigurationError) as captured:
                _resolve_base_url("OPENAI_BASE_URL")
        assert captured.value.code == "missing_base_url"

    def test_whitespace_env_is_invalid(self):
        with patch.dict(os.environ, {"OPENAI_BASE_URL": "   "}, clear=True):
            with pytest.raises(ProviderConfigurationError) as captured:
                _resolve_base_url("OPENAI_BASE_URL")
        assert captured.value.code == "invalid_base_url"

    def test_does_not_normalize_whitespace(self):
        with patch.dict(os.environ, {"OPENAI_BASE_URL": "  https://gateway.example.com/v1  "}, clear=True):
            with pytest.raises(ProviderConfigurationError) as captured:
                _resolve_base_url("OPENAI_BASE_URL")
        assert captured.value.code == "invalid_base_url"

    def test_invalid_url_is_sanitized_and_never_logged(self, caplog):
        unsafe = "https://user:secret@gateway.example/path?token=value"
        with caplog.at_level(logging.WARNING):
            with patch.dict(os.environ, {"OPENAI_BASE_URL": unsafe}, clear=True):
                with pytest.raises(ProviderConfigurationError) as captured:
                    _resolve_base_url("OPENAI_BASE_URL")
        assert captured.value.code == "invalid_base_url"
        assert unsafe not in str(captured.value)
        assert unsafe not in repr(captured.value)
        assert unsafe not in caplog.text

    @pytest.mark.parametrize(
        "value",
        [
            "http://gateway.internal:8080/v1",
            "https://gateway.example/v1",
            "https://[::1]:8443/v1",
        ],
    )
    def test_valid_internal_and_https_gateways(self, value):
        assert validate_gateway_url(value, environment_variable="GATEWAY") == value

    @pytest.mark.parametrize(
        "value",
        [
            "gateway.example/v1",
            "ftp://gateway.example/v1",
            "https:///missing-host",
            "https://gateway.example:99999/v1",
            "https://user:password@gateway.example/v1",
            "https://gateway.example/v1?token=secret",
            "https://gateway.example/v1#fragment",
            "https://gateway.example/has space",
            "https://gateway.example/has\\backslash",
            "https://gateway.example/\x00control",
        ],
    )
    def test_unsafe_gateways_fail_closed_without_value_disclosure(self, value):
        with pytest.raises(ProviderConfigurationError) as captured:
            validate_gateway_url(value, environment_variable="GATEWAY")
        assert captured.value.code == "invalid_base_url"
        assert value not in str(captured.value)
        assert value not in repr(captured.value)


class TestPreflightWarningFormatting:
    """Test warning formatting helpers for preflight UX."""

    def test_long_messages_are_truncated(self):
        message = "x" * 400
        formatted = _format_preflight_error(RuntimeError(message))
        assert len(formatted) == 200
        assert formatted.endswith("...")


class TestOpenAIBaseUrlDetection:
    """Test OpenAI base URL classification for preflight behavior."""

    def test_default_openai_endpoint_is_not_custom(self):
        client = MagicMock()
        client.base_url = "https://api.openai.com/v1"

        assert _uses_custom_openai_base_url(client) is False

    def test_gateway_endpoint_is_custom(self):
        client = MagicMock()
        client.base_url = "https://gateway.example.com/openai/v1"

        assert _uses_custom_openai_base_url(client) is True

    def test_path_containing_api_openai_com_does_not_mask_gateway(self):
        client = MagicMock()
        client.base_url = "https://gateway.example.com/proxy/api.openai.com/v1"

        assert _uses_custom_openai_base_url(client) is True

    def test_missing_or_invalid_hostname_is_not_custom(self):
        client = MagicMock()
        client.base_url = "not-a-url"

        assert _uses_custom_openai_base_url(client) is False


class TestPass1ValidationHardening:
    """Test that pass-1 normalization rejects malformed payloads."""

    def test_missing_slide_type_returns_pending(self):
        from folio.pipeline.analysis import _normalize_pass1_json
        # Missing slide_type entirely
        result = _normalize_pass1_json({"framework": "none"})
        assert result.slide_type == "pending"

    def test_empty_slide_type_returns_pending(self):
        from folio.pipeline.analysis import _normalize_pass1_json
        result = _normalize_pass1_json({"slide_type": "", "framework": "none"})
        assert result.slide_type == "pending"

    def test_valid_slide_type_accepted(self):
        from folio.pipeline.analysis import _normalize_pass1_json
        result = _normalize_pass1_json({
            "slide_type": "data", "framework": "none",
            "evidence": [{"claim": "Test", "quote": "test", "confidence": "high"}],
        })
        assert result.slide_type == "data"


class TestCacheProviderInvalidation:
    """Test that provider changes invalidate cache."""

    def test_provider_change_invalidates_pass1_cache(self, tmp_path):
        from folio.pipeline.analysis import _save_cache, _load_cache
        cache = {"some_hash": {"slide_type": "data"}}
        _save_cache(tmp_path, cache, model="test", provider="anthropic")

        # Same provider: should load
        loaded = _load_cache(tmp_path, model="test", provider="anthropic")
        assert "some_hash" in loaded

        # Different provider: should invalidate
        loaded = _load_cache(tmp_path, model="test", provider="openai")
        assert loaded == {}

    def test_provider_change_invalidates_deep_cache(self, tmp_path):
        from folio.pipeline.analysis import _save_cache_deep, _load_cache_deep
        cache = {"some_hash_deep": {"evidence": []}}
        _save_cache_deep(tmp_path, cache, model="test", provider="anthropic")

        loaded = _load_cache_deep(tmp_path, model="test", provider="anthropic")
        assert "some_hash_deep" in loaded

        loaded = _load_cache_deep(tmp_path, model="test", provider="openai")
        assert loaded == {}


class TestOpenAIAdapter:
    """Test OpenAI adapter request/response normalization."""

    def test_analyze_returns_provider_output(self):
        provider = OpenAIAnalysisProvider()
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = make_openai_response(
            make_pass1_json()
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            img = Path(tmpdir) / "test.png"
            img.write_bytes(_make_unique_png(10))

            inp = ProviderInput(prompt="Analyze", images=(ImagePart(image_data=img.read_bytes(), role="global", media_type="image/png"),), max_tokens=2048)
            output = provider.analyze(mock_client, "gpt-4o", inp)

        assert isinstance(output, ProviderOutput)
        assert output.provider_name == "openai"
        assert output.model_name == "gpt-4o"
        assert not output.truncated
        data = json.loads(output.raw_text)
        assert data["slide_type"] == "data"

    def test_analyze_multiple_images(self):
        """Multi-image support: OpenAI embeds all images in request."""
        provider = OpenAIAnalysisProvider()
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = make_openai_response(
            make_pass1_json()
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            imgs = []
            for i in range(3):
                img_path = Path(tmpdir) / f"test_{i}.png"
                img_path.write_bytes(_make_unique_png(200 + i))
                imgs.append(ImagePart(image_data=img_path.read_bytes(), role="global", media_type="image/png"))

            inp = ProviderInput(prompt="Analyze", images=tuple(imgs), max_tokens=2048)
            output = provider.analyze(mock_client, "gpt-4o", inp)

        assert isinstance(output, ProviderOutput)
        call_args = mock_client.chat.completions.create.call_args
        content_parts = call_args.kwargs.get("messages", [{}])[0].get("content", [])
        image_parts = [p for p in content_parts if p.get("type") == "image_url"]
        assert len(image_parts) == 3, f"Expected 3 images, got {len(image_parts)}"

    def test_analyze_threads_system_prompt_separately(self):
        provider = OpenAIAnalysisProvider()
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = make_openai_response(make_pass1_json())

        inp = ProviderInput(prompt="User payload", system_prompt="System guidance", images=(), max_tokens=256)
        provider.analyze(mock_client, "gpt-4o", inp)

        messages = mock_client.chat.completions.create.call_args.kwargs["messages"]
        assert messages[0] == {"role": "system", "content": "System guidance"}
        assert messages[1]["role"] == "user"
        assert messages[1]["content"][-1]["text"] == "User payload"

    def test_analyze_detects_truncation(self):
        provider = OpenAIAnalysisProvider()
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = make_openai_response(
            "partial", finish_reason="length"
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            img = Path(tmpdir) / "test.png"
            img.write_bytes(_make_unique_png(11))

            inp = ProviderInput(prompt="Analyze", images=(ImagePart(image_data=img.read_bytes(), role="global", media_type="image/png"),), max_tokens=2048)
            output = provider.analyze(mock_client, "gpt-4o", inp)

        assert output.truncated is True

    def test_classify_error_generic(self):
        provider = OpenAIAnalysisProvider()
        assert provider.classify_error(RuntimeError("boom")).kind == "permanent"

    def test_gpt5_uses_max_completion_tokens(self):
        """GPT-5 models must use max_completion_tokens instead of max_tokens."""
        provider = OpenAIAnalysisProvider()
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = make_openai_response(
            make_pass1_json()
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            img = Path(tmpdir) / "test.png"
            img.write_bytes(_make_unique_png(50))

            inp = ProviderInput(prompt="Analyze", images=(ImagePart(image_data=img.read_bytes(), role="global", media_type="image/png"),), max_tokens=4096)
            provider.analyze(mock_client, "gpt-5-turbo", inp)

        call_kwargs = mock_client.chat.completions.create.call_args.kwargs
        assert "max_completion_tokens" in call_kwargs
        assert call_kwargs["max_completion_tokens"] == 4096
        assert "max_tokens" not in call_kwargs

    def test_gpt5_omits_temperature(self):
        """GPT-5 models must not include temperature in the request."""
        provider = OpenAIAnalysisProvider()
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = make_openai_response(
            make_pass1_json()
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            img = Path(tmpdir) / "test.png"
            img.write_bytes(_make_unique_png(51))

            inp = ProviderInput(prompt="Analyze", images=(ImagePart(image_data=img.read_bytes(), role="global", media_type="image/png"),), max_tokens=4096, temperature=0.0)
            provider.analyze(mock_client, "gpt-5", inp)

        call_kwargs = mock_client.chat.completions.create.call_args.kwargs
        assert "temperature" not in call_kwargs

    def test_non_gpt5_preserves_max_tokens_and_temperature(self):
        """Non-GPT-5 models must use max_tokens and temperature as before."""
        provider = OpenAIAnalysisProvider()
        mock_client = MagicMock()
        mock_client.chat.completions.create.return_value = make_openai_response(
            make_pass1_json()
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            img = Path(tmpdir) / "test.png"
            img.write_bytes(_make_unique_png(52))

            inp = ProviderInput(prompt="Analyze", images=(ImagePart(image_data=img.read_bytes(), role="global", media_type="image/png"),), max_tokens=2048, temperature=0.5)
            provider.analyze(mock_client, "gpt-4o", inp)

        call_kwargs = mock_client.chat.completions.create.call_args.kwargs
        assert "max_tokens" in call_kwargs
        assert call_kwargs["max_tokens"] == 2048
        assert "max_completion_tokens" not in call_kwargs
        assert "temperature" in call_kwargs
        assert call_kwargs["temperature"] == 0.5

    def test_classify_error_timeout(self):
        """B2: APITimeoutError must be transient."""
        provider = OpenAIAnalysisProvider()
        try:
            from openai import APITimeoutError
            exc = APITimeoutError(request=MagicMock())
            assert provider.classify_error(exc).kind == "transient"
        except ImportError:
            pytest.skip("openai not installed")

    def test_classify_error_internal_server(self):
        """B2: InternalServerError must be transient."""
        provider = OpenAIAnalysisProvider()
        try:
            from openai import InternalServerError
            exc = InternalServerError(
                message="Internal error",
                response=MagicMock(status_code=500),
                body=None,
            )
            assert provider.classify_error(exc).kind == "transient"
        except ImportError:
            pytest.skip("openai not installed")

    def test_preflight_retrieve_success_returns_structured_available(self):
        provider = OpenAIAnalysisProvider()
        mock_client = MagicMock()
        lookup_client = MagicMock()
        mock_client.with_options.return_value = lookup_client

        result = provider.preflight(mock_client, "gpt-4o")

        assert isinstance(result, ProviderPreflightResult)
        assert result.outcome == "available"
        assert result.reason_code == "ok"
        assert result.configured_model == "gpt-4o"
        assert result.call_count == 1
        assert not result
        mock_client.with_options.assert_called_once_with(timeout=5.0)
        lookup_client.models.retrieve.assert_called_once_with("gpt-4o")
        lookup_client.models.list.assert_not_called()
        mock_client.chat.completions.create.assert_not_called()

    def test_preflight_failed_retrieve_uses_one_bounded_list(self):
        provider = OpenAIAnalysisProvider()
        mock_client = MagicMock()
        lookup_client = MagicMock()
        retrieve_error = RuntimeError("raw secret provider failure")
        retrieve_error.status_code = 404
        lookup_client.models.retrieve.side_effect = retrieve_error
        lookup_client.models.list.return_value = SimpleNamespace(
            data=[SimpleNamespace(id=f"gpt-candidate-{index:02d}") for index in range(25)]
        )
        mock_client.with_options.return_value = lookup_client

        result = provider.preflight(mock_client, "gpt-missing")

        assert result.outcome == "unavailable"
        assert result.reason_code == "model_unavailable"
        assert result.call_count == 2
        assert result.record_count == 20
        assert len(result.suggestions) == 3
        assert "raw secret provider failure" not in str(result)
        assert "raw secret provider failure" not in repr(result)
        lookup_client.models.retrieve.assert_called_once_with("gpt-missing")
        lookup_client.models.list.assert_called_once_with()
        mock_client.chat.completions.create.assert_not_called()

    def test_preflight_nondefinitive_failure_and_bounded_prefix_are_inconclusive(self):
        provider = OpenAIAnalysisProvider()
        mock_client = MagicMock()
        lookup_client = MagicMock()
        lookup_client.models.retrieve.side_effect = RuntimeError("temporary lookup failure")
        lookup_client.models.list.return_value = SimpleNamespace(
            data=[
                *(
                    SimpleNamespace(id=f"gpt-candidate-{index:02d}")
                    for index in range(20)
                ),
                SimpleNamespace(id="gpt-target-at-record-21"),
            ]
        )
        mock_client.with_options.return_value = lookup_client

        result = provider.preflight(mock_client, "gpt-target-at-record-21")

        assert result.outcome == "inconclusive"
        assert result.reason_code == "model_lookup_inconclusive"
        assert result.call_count == 2
        assert result.record_count == 20
        lookup_client.models.retrieve.assert_called_once_with(
            "gpt-target-at-record-21"
        )
        lookup_client.models.list.assert_called_once_with()

    def test_preflight_list_can_confirm_exact_model(self):
        provider = OpenAIAnalysisProvider()
        mock_client = MagicMock()
        lookup_client = MagicMock()
        lookup_client.models.retrieve.side_effect = RuntimeError("retrieve unsupported")
        lookup_client.models.list.return_value = SimpleNamespace(
            data=[SimpleNamespace(id="gpt-private")]
        )
        mock_client.with_options.return_value = lookup_client

        result = provider.preflight(mock_client, "gpt-private")

        assert result.outcome == "available"
        assert result.call_count == 2
        assert result.record_count == 1

    def test_preflight_lookup_failures_are_inconclusive_and_sanitized(self):
        provider = OpenAIAnalysisProvider()
        mock_client = MagicMock()
        lookup_client = MagicMock()
        lookup_client.models.retrieve.side_effect = RuntimeError("secret retrieve body")
        lookup_client.models.list.side_effect = RuntimeError("secret list body")
        mock_client.with_options.return_value = lookup_client

        result = provider.preflight(mock_client, "gpt-private")

        assert result.outcome == "inconclusive"
        assert result.reason_code == "model_lookup_inconclusive"
        assert result.call_count == 2
        assert "secret" not in str(result)
        assert "secret" not in repr(result)
        mock_client.chat.completions.create.assert_not_called()

    def test_preflight_timeout_scoping_failure_is_structured_and_sanitized(self):
        provider = OpenAIAnalysisProvider()
        mock_client = MagicMock()
        mock_client.with_options.side_effect = RuntimeError("secret setup body")

        result = provider.preflight(mock_client, "gpt-private")

        assert result.outcome == "inconclusive"
        assert result.call_count == 0
        assert result.record_count == 0
        assert "secret" not in str(result)
        assert "secret" not in repr(result)

    def test_preflight_filters_untrusted_model_ids_from_suggestions(self):
        provider = OpenAIAnalysisProvider()
        mock_client = MagicMock()
        lookup_client = MagicMock()
        lookup_client.models.retrieve.side_effect = RuntimeError("retrieve failed")
        unsafe_id = "raw secret response\nheader:value"
        lookup_client.models.list.return_value = SimpleNamespace(
            data=[
                SimpleNamespace(id=unsafe_id),
                SimpleNamespace(id="x" * 257),
                SimpleNamespace(id="gpt-safe-candidate"),
            ]
        )
        mock_client.with_options.return_value = lookup_client

        result = provider.preflight(mock_client, "gpt-missing")

        assert result.suggestions == ("gpt-safe-candidate",)
        assert unsafe_id not in str(result)
        assert unsafe_id not in repr(result)


class TestGoogleAdapter:
    """Test Google Gemini adapter request/response normalization."""

    def test_analyze_returns_provider_output(self):
        provider = GoogleAnalysisProvider()
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = make_google_response(
            make_pass1_json()
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            img = Path(tmpdir) / "test.png"
            img.write_bytes(_make_unique_png(20))

            inp = ProviderInput(prompt="Analyze", images=(ImagePart(image_data=img.read_bytes(), role="global", media_type="image/png"),), max_tokens=2048)
            # Google adapter imports google.genai.types internally; mock it
            with patch.dict('sys.modules', {'google': MagicMock(), 'google.genai': MagicMock(), 'google.genai.types': MagicMock()}):
                import google.genai.types as mock_types
                mock_types.Part.from_bytes.return_value = MagicMock()
                mock_types.GenerateContentConfig.return_value = MagicMock()
                output = provider.analyze(mock_client, "gemini-2.5-pro", inp)

        assert isinstance(output, ProviderOutput)
        assert output.provider_name == "google"
        assert output.model_name == "gemini-2.5-pro"
        assert not output.truncated
        data = json.loads(output.raw_text)
        assert data["slide_type"] == "data"

    def test_analyze_detects_truncation(self):
        provider = GoogleAnalysisProvider()
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = make_google_response(
            "partial", finish_reason="MAX_TOKENS"
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            img = Path(tmpdir) / "test.png"
            img.write_bytes(_make_unique_png(21))

            inp = ProviderInput(prompt="Analyze", images=(ImagePart(image_data=img.read_bytes(), role="global", media_type="image/png"),), max_tokens=2048)
            with patch.dict('sys.modules', {'google': MagicMock(), 'google.genai': MagicMock(), 'google.genai.types': MagicMock()}):
                import google.genai.types as mock_types
                mock_types.Part.from_bytes.return_value = MagicMock()
                mock_types.GenerateContentConfig.return_value = MagicMock()
                output = provider.analyze(mock_client, "gemini-2.5-pro", inp)

        assert output.truncated is True

    def test_analyze_detects_real_enum_shaped_truncation(self):
        class FinishReason(Enum):
            MAX_TOKENS = "MAX_TOKENS"

        provider = GoogleAnalysisProvider()
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = make_google_response(
            "partial", finish_reason=FinishReason.MAX_TOKENS
        )
        inp = ProviderInput(prompt="Analyze", images=(), max_tokens=2048)

        with patch.dict(
            "sys.modules",
            {
                "google": MagicMock(),
                "google.genai": MagicMock(),
                "google.genai.types": MagicMock(),
            },
        ):
            import google.genai.types as mock_types

            mock_types.GenerateContentConfig.return_value = MagicMock()
            output = provider.analyze(mock_client, "gemini-2.5-pro", inp)

        assert str(FinishReason.MAX_TOKENS) == "FinishReason.MAX_TOKENS"
        assert output.truncated is True

    def test_analyze_multiple_images(self):
        """Multi-image support: Google embeds all images via Part.from_bytes."""
        provider = GoogleAnalysisProvider()
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = make_google_response(
            make_pass1_json()
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            imgs = []
            for i in range(3):
                img_path = Path(tmpdir) / f"test_{i}.png"
                img_path.write_bytes(_make_unique_png((50 + i) % 256))
                imgs.append(ImagePart(image_data=img_path.read_bytes(), role="global", media_type="image/png"))

            inp = ProviderInput(prompt="Analyze", images=tuple(imgs), max_tokens=2048)
            with patch.dict('sys.modules', {'google': MagicMock(), 'google.genai': MagicMock(), 'google.genai.types': MagicMock()}) as mocked:
                import google.genai.types as mock_types
                mock_types.Part.from_bytes.return_value = MagicMock()
                mock_types.GenerateContentConfig.return_value = MagicMock()
                output = provider.analyze(mock_client, "gemini-2.5-pro", inp)

                assert isinstance(output, ProviderOutput)
                # Verify generate_content was called with contents including image parts
                call_args = mock_client.models.generate_content.call_args
                contents = call_args.kwargs.get("contents", [])
                # Contents should have 3 image parts + 1 text part = 4 total
                assert len(contents) >= 4, f"Expected at least 4 content parts (3 images + prompt), got {len(contents)}"

    def test_analyze_threads_system_prompt_separately(self):
        provider = GoogleAnalysisProvider()
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = make_google_response(make_pass1_json())

        inp = ProviderInput(prompt="User payload", system_prompt="System guidance", images=(), max_tokens=256)
        mock_google = MagicMock()
        mock_genai = MagicMock()
        mock_types = MagicMock()
        mock_genai.types = mock_types
        with patch.dict('sys.modules', {'google': mock_google, 'google.genai': mock_genai, 'google.genai.types': mock_types}):
            mock_types.GenerateContentConfig.return_value = MagicMock()
            provider.analyze(mock_client, "gemini-2.5-pro", inp)

            assert mock_types.GenerateContentConfig.call_args.kwargs["system_instruction"] == "System guidance"

    def test_classify_error_generic(self):
        provider = GoogleAnalysisProvider()
        assert provider.classify_error(RuntimeError("boom")).kind == "permanent"

    def test_classify_error_internal_server(self):
        """B3: InternalServerError must be transient."""
        provider = GoogleAnalysisProvider()
        # Simulate Google's InternalServerError exception
        class InternalServerError(Exception): pass
        assert provider.classify_error(InternalServerError("internal")).kind == "transient"

    def test_classify_error_deadline_exceeded(self):
        """B3: DeadlineExceeded must be transient."""
        provider = GoogleAnalysisProvider()
        class DeadlineExceeded(Exception): pass
        assert provider.classify_error(DeadlineExceeded("timeout")).kind == "transient"

    def test_classify_error_permission_denied(self):
        """B3: PermissionDenied must be permanent."""
        provider = GoogleAnalysisProvider()
        class PermissionDenied(Exception): pass
        assert provider.classify_error(PermissionDenied("forbidden")).kind == "permanent"

    def test_preflight_uses_model_get_when_available(self):
        provider = GoogleAnalysisProvider()
        mock_client = MagicMock()
        mock_client.models.get.return_value = {"name": "gemini-2.5-pro"}

        result = provider.preflight(mock_client, "gemini-2.5-pro")

        assert result.outcome == "available"
        assert result.call_count == 1
        mock_client.models.get.assert_called_once_with(
            model="gemini-2.5-pro",
            config={"http_options": {"timeout": 5000}},
        )
        mock_client.models.list.assert_not_called()
        mock_client.models.generate_content.assert_not_called()

    def test_preflight_failed_get_uses_one_bounded_list_page(self):
        provider = GoogleAnalysisProvider()
        mock_client = MagicMock()
        retrieve_error = RuntimeError("raw gateway response")
        retrieve_error.status_code = 404
        mock_client.models.get.side_effect = retrieve_error
        mock_client.models.list.return_value = [
            SimpleNamespace(name=f"models/gemini-candidate-{index:02d}")
            for index in range(25)
        ]

        result = provider.preflight(mock_client, "gemini-missing")

        assert result.outcome == "unavailable"
        assert result.call_count == 2
        assert result.record_count == 20
        assert len(result.suggestions) == 3
        assert "raw gateway response" not in repr(result)
        mock_client.models.list.assert_called_once_with(
            config={
                "page_size": 20,
                "http_options": {"timeout": 5000},
            }
        )
        mock_client.models.generate_content.assert_not_called()

    def test_preflight_reads_only_current_google_pager_page(self):
        class Pager:
            def __init__(self):
                self.page = [SimpleNamespace(name="models/gemini-first-page")]
                self.iterated = False

            def __iter__(self):
                self.iterated = True
                raise AssertionError("Pager iteration would retrieve another page")

        provider = GoogleAnalysisProvider()
        mock_client = MagicMock()
        mock_client.models.get.side_effect = RuntimeError("temporary lookup failure")
        pager = Pager()
        mock_client.models.list.return_value = pager

        result = provider.preflight(mock_client, "gemini-beyond-first-page")

        assert result.outcome == "inconclusive"
        assert result.call_count == 2
        assert result.record_count == 1
        assert pager.iterated is False
        mock_client.models.list.assert_called_once()

    def test_preflight_without_model_apis_is_inconclusive_without_inference(self):
        provider = GoogleAnalysisProvider()
        generate_content = MagicMock()
        mock_client = SimpleNamespace(
            models=SimpleNamespace(generate_content=generate_content)
        )

        result = provider.preflight(mock_client, "gemini-2.5-pro")

        assert result.outcome == "inconclusive"
        assert result.call_count == 0
        generate_content.assert_not_called()


class TestAnthropicPreflight:
    """Test Anthropic content-free model preflight behavior."""

    def test_preflight_retrieve_success_includes_policy_warning(self):
        provider = AnthropicAnalysisProvider()
        mock_client = MagicMock()
        lookup_client = MagicMock()
        mock_client.with_options.return_value = lookup_client

        result = provider.preflight(
            mock_client,
            "claude-sonnet-4-20250514",
        )

        assert result.outcome == "available"
        assert result.call_count == 1
        assert result.policy_warnings[0].code == "model_retired"
        mock_client.with_options.assert_called_once_with(timeout=5.0)
        lookup_client.models.retrieve.assert_called_once_with(
            "claude-sonnet-4-20250514"
        )
        lookup_client.models.list.assert_not_called()
        mock_client.messages.create.assert_not_called()

    def test_preflight_retrieve_success_preserves_deprecation_warning(self):
        provider = AnthropicAnalysisProvider()
        mock_client = MagicMock()
        lookup_client = MagicMock()
        mock_client.with_options.return_value = lookup_client

        result = provider.preflight(
            mock_client,
            "claude-opus-4-1-20250805",
        )

        assert result.outcome == "available"
        assert result.policy_warnings[0].code == "model_deprecated"
        assert result.policy_warnings[0].suggested_model == "claude-opus-4-8"
        lookup_client.models.retrieve.assert_called_once_with(
            "claude-opus-4-1-20250805"
        )
        lookup_client.models.list.assert_not_called()
        mock_client.messages.create.assert_not_called()

    def test_preflight_failed_retrieve_lists_once_and_sanitizes(self):
        provider = AnthropicAnalysisProvider()
        mock_client = MagicMock()
        lookup_client = MagicMock()
        retrieve_error = RuntimeError("secret body")
        retrieve_error.status_code = 404
        lookup_client.models.retrieve.side_effect = retrieve_error
        lookup_client.models.list.return_value = SimpleNamespace(
            data=[
                SimpleNamespace(id="claude-sonnet-5"),
                SimpleNamespace(id="claude-sonnet-4-6"),
                SimpleNamespace(id="claude-opus-4-6"),
            ]
        )
        mock_client.with_options.return_value = lookup_client

        result = provider.preflight(mock_client, "claude-missing")

        assert result.outcome == "unavailable"
        assert result.call_count == 2
        assert result.record_count == 3
        assert result.suggestions == (
            "claude-sonnet-5",
            "claude-opus-4-6",
            "claude-sonnet-4-6",
        )
        assert "secret body" not in repr(result)
        lookup_client.models.list.assert_called_once_with(limit=20)
        mock_client.messages.create.assert_not_called()

    def test_preflight_suggestions_exclude_retired_and_deprecated_models(self):
        provider = AnthropicAnalysisProvider()
        mock_client = MagicMock()
        lookup_client = MagicMock()
        retrieve_error = RuntimeError("not found")
        retrieve_error.status_code = 404
        lookup_client.models.retrieve.side_effect = retrieve_error
        lookup_client.models.list.return_value = SimpleNamespace(
            data=[
                SimpleNamespace(id="claude-sonnet-4-20250514"),
                SimpleNamespace(id="claude-opus-4-20250514"),
                SimpleNamespace(id="claude-opus-4-1-20250805"),
                SimpleNamespace(id="claude-sonnet-5"),
                SimpleNamespace(id="claude-sonnet-4-6"),
                SimpleNamespace(id="claude-opus-4-8"),
            ]
        )
        mock_client.with_options.return_value = lookup_client

        result = provider.preflight(mock_client, "claude-enterprise-missing")

        assert result.outcome == "unavailable"
        assert result.suggestions == (
            "claude-sonnet-5",
            "claude-opus-4-8",
            "claude-sonnet-4-6",
        )
        assert "claude-sonnet-4-20250514" not in result.suggestions
        assert "claude-opus-4-20250514" not in result.suggestions
        assert "claude-opus-4-1-20250805" not in result.suggestions

    def test_preflight_without_timeout_scoping_is_inconclusive(self):
        provider = AnthropicAnalysisProvider()
        messages_create = MagicMock()
        mock_client = SimpleNamespace(
            messages=SimpleNamespace(create=messages_create)
        )

        result = provider.preflight(mock_client, "claude-sonnet-4-6")

        assert result.outcome == "inconclusive"
        assert result.call_count == 0
        messages_create.assert_not_called()

    def test_preflight_timeout_scoping_failure_is_inconclusive(self):
        provider = AnthropicAnalysisProvider()
        mock_client = MagicMock()
        mock_client.with_options.side_effect = RuntimeError("secret setup body")

        result = provider.preflight(mock_client, "claude-sonnet-4-6")

        assert result.outcome == "inconclusive"
        assert result.call_count == 0
        assert "secret" not in repr(result)


class TestStructuredPreflightBounds:
    @pytest.mark.parametrize(
        ("field", "value", "message"),
        [
            ("call_count", 3, "call_count"),
            ("record_count", 21, "record_count"),
            ("call_count", True, "call_count"),
        ],
    )
    def test_result_rejects_out_of_contract_counts(self, field, value, message):
        kwargs = {
            "provider": "openai",
            "outcome": "inconclusive",
            "reason_code": "model_lookup_inconclusive",
            "configured_model": "gpt-private",
            "probe_method": "unsupported",
            field: value,
        }
        with pytest.raises(ValueError, match=message):
            ProviderPreflightResult(**kwargs)


class TestRuntimeFallbackChain:
    """Test the _analyze_with_fallback function per spec §6.2."""

    def test_primary_success_skips_fallback(self):
        from folio.pipeline.analysis import _analyze_with_fallback
        provider = AnthropicAnalysisProvider()
        mock_client = MagicMock()
        mock_client.messages.create.return_value = make_anthropic_response(
            make_pass1_json()
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            img = Path(tmpdir) / "test.png"
            img.write_bytes(_make_unique_png(30))

            analysis, used_provider, used_model, _ = _analyze_with_fallback(
                provider, mock_client, img, "claude-sonnet-4-20250514", "anthropic",
            )
        assert analysis.slide_type != "pending"
        assert used_provider == "anthropic"

    def test_primary_transient_failure_triggers_fallback(self):
        from folio.pipeline.analysis import _analyze_with_fallback

        # Primary always fails with transient
        primary = MagicMock()
        primary.provider_name = "anthropic"
        primary.analyze.side_effect = RuntimeError("service unavailable")
        primary.classify_error.return_value = ErrorDisposition.transient()
        primary_client = MagicMock()

        # Fallback succeeds
        fallback = MagicMock()
        fallback.provider_name = "openai"
        fallback.analyze.return_value = ProviderOutput(
            raw_text=make_pass1_json(), truncated=False,
            provider_name="openai", model_name="gpt-4o",
        )
        fallback_client = MagicMock()

        with tempfile.TemporaryDirectory() as tmpdir:
            img = Path(tmpdir) / "test.png"
            img.write_bytes(_make_unique_png(31))

            analysis, used_provider, used_model, _ = _analyze_with_fallback(
                primary, primary_client, img, "claude-sonnet",
                "anthropic",
                fallback_chain=[(fallback, fallback_client, "gpt-4o", "openai")],
            )
        assert analysis.slide_type != "pending"
        assert used_provider == "openai"

    def test_all_exhausted_returns_provider_aware_pending(self):
        from folio.pipeline.analysis import _analyze_with_fallback

        # Both primary and fallback fail
        primary = MagicMock()
        primary.provider_name = "anthropic"
        primary.analyze.side_effect = RuntimeError("overloaded")
        primary.classify_error.return_value = ErrorDisposition.transient()
        primary_client = MagicMock()

        fallback = MagicMock()
        fallback.provider_name = "openai"
        fallback.analyze.side_effect = RuntimeError("overloaded")
        fallback.classify_error.return_value = ErrorDisposition.transient()
        fallback_client = MagicMock()

        with tempfile.TemporaryDirectory() as tmpdir:
            img = Path(tmpdir) / "test.png"
            img.write_bytes(_make_unique_png(32))

            analysis, used_provider, _, _ = _analyze_with_fallback(
                primary, primary_client, img, "claude-sonnet",
                "anthropic",
                fallback_chain=[(fallback, fallback_client, "gpt-4o", "openai")],
            )
        assert analysis.slide_type == "pending"
        assert "all configured providers" in analysis.visual_description

    def test_permanent_failure_does_not_trigger_fallback(self):
        from folio.pipeline.analysis import _analyze_with_fallback

        # Primary fails permanently
        primary = MagicMock()
        primary.provider_name = "anthropic"
        primary.analyze.side_effect = RuntimeError("auth failed")
        primary.classify_error.return_value = ErrorDisposition.permanent()
        primary_client = MagicMock()

        # Fallback should NOT be called
        fallback = MagicMock()
        fallback.provider_name = "openai"
        fallback_client = MagicMock()

        with tempfile.TemporaryDirectory() as tmpdir:
            img = Path(tmpdir) / "test.png"
            img.write_bytes(_make_unique_png(33))

            analysis, used_provider, _, _ = _analyze_with_fallback(
                primary, primary_client, img, "claude-sonnet",
                "anthropic",
                fallback_chain=[(fallback, fallback_client, "gpt-4o", "openai")],
            )
        # Permanent error: fallback must NOT be triggered (spec §6.2)
        assert analysis.slide_type == "pending"
        assert used_provider == "anthropic"  # stayed on primary
        assert "rejected the request" in analysis.visual_description
        fallback.analyze.assert_not_called()


# ---------------------------------------------------------------------------
# Finding 5: Test coverage for new risk surfaces
# ---------------------------------------------------------------------------


class TestPerProviderFallbackSettings:
    """Finding 1+5: Verify each fallback gets its own settings and rate limiter."""

    @patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key", "OPENAI_API_KEY": "test-key"})
    def test_fallback_uses_own_provider_settings(self, tmp_path):
        """Fallback OpenAI provider must use OpenAI endpoint allowlist, not Anthropic's."""
        from folio.pipeline.analysis import _analyze_with_fallback
        from folio.llm.types import ProviderRuntimeSettings

        # Primary fails transiently
        primary = MagicMock()
        primary.provider_name = "anthropic"
        primary.endpoint_name = "messages"
        primary.analyze.side_effect = RuntimeError("overloaded")
        primary.classify_error.return_value = ErrorDisposition.transient()
        primary_client = MagicMock()

        # Fallback succeeds
        fallback = MagicMock()
        fallback.provider_name = "openai"
        fallback.endpoint_name = "chat_completions"
        fallback.analyze.return_value = ProviderOutput(
            raw_text=make_pass1_json(), truncated=False,
            provider_name="openai", model_name="gpt-4o",
            usage=TokenUsage(input_tokens=100, output_tokens=50, total_tokens=150),
        )
        fallback_client = MagicMock()

        # Provider-specific settings with different endpoint allowlists
        all_settings = {
            "anthropic": ProviderRuntimeSettings(
                allowed_endpoints=("messages",),
                rate_limit_rpm=50,
            ),
            "openai": ProviderRuntimeSettings(
                allowed_endpoints=("chat_completions",),
                rate_limit_rpm=60,
            ),
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            img = Path(tmpdir) / "test.png"
            img.write_bytes(_make_unique_png(40))

            analysis, used_provider, used_model, usage = _analyze_with_fallback(
                primary, primary_client, img, "claude-sonnet",
                "anthropic",
                fallback_chain=[(fallback, fallback_client, "gpt-4o", "openai")],
                settings=all_settings["anthropic"],
                all_provider_settings=all_settings,
            )

        assert analysis.slide_type != "pending"
        assert used_provider == "openai"
        assert used_model == "gpt-4o"
        # Verify fallback provider's analyze was actually called
        fallback.analyze.assert_called_once()


class TestRequireStoreFalsePropagation:
    """Finding 2+5: Verify require_store_false reaches ProviderInput."""

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"})
    def test_require_store_false_set_on_provider_input(self, tmp_path):
        """When settings.require_store_false=True, ProviderInput must carry the flag."""
        from folio.pipeline.analysis import _analyze_single_slide
        from folio.llm.types import ProviderRuntimeSettings
        from folio.llm.runtime import RateLimiter

        provider = MagicMock()
        provider.provider_name = "openai"
        provider.endpoint_name = "chat_completions"
        provider.analyze.return_value = ProviderOutput(
            raw_text=make_pass1_json(), truncated=False,
            provider_name="openai", model_name="gpt-4o",
            usage=TokenUsage(input_tokens=100, output_tokens=50, total_tokens=150),
        )
        client = MagicMock()

        settings = ProviderRuntimeSettings(
            require_store_false=True,
            allowed_endpoints=("chat_completions",),
        )
        limiter = RateLimiter(rpm_limit=60)

        img = tmp_path / "test.png"
        img.write_bytes(_make_unique_png(41))

        # Patch execute_with_retry to capture the ProviderInput
        captured_inputs = []
        def capture_ewr(prov, cl, mod, inp, sett, lim):
            captured_inputs.append(inp)
            return prov.analyze(cl, mod, inp)

        with patch("folio.pipeline.analysis.execute_with_retry", side_effect=capture_ewr):
            _analyze_single_slide(
                provider, client, img, "gpt-4o",
                settings=settings, limiter=limiter,
            )

        assert len(captured_inputs) == 1
        assert captured_inputs[0].require_store_false is True


class TestTokenTotalAggregation:
    """Finding 3+5: Verify total_tokens is accumulated correctly in StageLLMMetadata."""

    @patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"})
    def test_usage_total_includes_total_tokens(self, tmp_path):
        """stage_meta.usage_total.total_tokens must equal sum of per-slide totals."""
        from folio.pipeline.analysis import analyze_slides
        from folio.pipeline.text import SlideText

        imgs = [tmp_path / f"slide-{i:03d}.png" for i in range(1, 4)]
        for i, img in enumerate(imgs):
            img.write_bytes(_make_unique_png(50 + i))

        # Each call returns 150 total tokens
        mock_client = MagicMock()
        mock_client.messages.create.return_value = make_anthropic_response(
            make_pass1_json()
        )

        with patch("anthropic.Anthropic", return_value=mock_client):
            _, stats, meta = analyze_slides(
                imgs, model="test", cache_dir=tmp_path,
            )

        assert stats.misses == 3
        # Each slide contributes 150 total tokens (100 input + 50 output)
        assert meta.usage_total.total_tokens == 450
        assert meta.usage_total.input_tokens == 300
        assert meta.usage_total.output_tokens == 150
