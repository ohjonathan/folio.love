"""Tests for config loading, especially null YAML section handling."""

import tempfile
from pathlib import Path

import pytest

from folio.config import (
    ENV_RECORD_TERMINATORS,
    FolioConfig,
    load_selected_env_file,
)
from folio.llm.types import ProviderConfigurationError


class TestNullYAMLSections:
    """Test that null YAML sections don't crash config loading."""

    def test_llm_null(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write("llm:\n")
            f.flush()
            config = FolioConfig.load(Path(f.name))
        assert config.llm.provider == "anthropic"
        assert config.llm.model == "claude-sonnet-5"

    def test_conversion_null(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write("conversion:\n")
            f.flush()
            config = FolioConfig.load(Path(f.name))
        assert config.conversion.image_dpi == 150
        assert config.conversion.default_passes == 1

    def test_both_null(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write("llm:\nconversion:\n")
            f.flush()
            config = FolioConfig.load(Path(f.name))
        assert config.llm.provider == "anthropic"
        assert config.conversion.image_dpi == 150

    def test_empty_file(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write("")
            f.flush()
            config = FolioConfig.load(Path(f.name))
        assert config.llm.provider == "anthropic"

    def test_valid_config_still_works(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write("llm:\n  model: claude-haiku-4-5-20251001\nconversion:\n  image_dpi: 300\n")
            f.flush()
            config = FolioConfig.load(Path(f.name))
        assert config.llm.model == "claude-haiku-4-5-20251001"
        assert config.conversion.image_dpi == 300


class TestPptxRendererConfig:
    """Test pptx_renderer config validation."""

    def test_default_is_auto(self):
        config = FolioConfig()
        assert config.conversion.pptx_renderer == "auto"

    def test_valid_values(self):
        for value in ("auto", "libreoffice", "powerpoint"):
            with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
                f.write(f"conversion:\n  pptx_renderer: {value}\n")
                f.flush()
                config = FolioConfig.load(Path(f.name))
            assert config.conversion.pptx_renderer == value

    def test_invalid_value_raises(self):
        from folio.config import ConversionConfig
        with pytest.raises(ValueError, match="pptx_renderer"):
            FolioConfig(conversion=ConversionConfig(pptx_renderer="invalid"))


class TestLLMProfiles:
    """Test LLM profile configuration and resolution."""

    def test_default_profile_resolution(self):
        config = FolioConfig()
        profile = config.llm.resolve_profile()
        assert profile.name == "default"
        assert profile.provider == "anthropic"
        assert profile.model == "claude-sonnet-5"

    def test_override_profile_resolution(self):
        from folio.config import LLMProfile, LLMConfig, LLMRoute
        llm = LLMConfig(
            profiles={
                "default": LLMProfile(name="default"),
                "fast": LLMProfile(name="fast", provider="openai", model="gpt-4o-mini"),
            },
            routing={"default": LLMRoute(primary="default")},
        )
        profile = llm.resolve_profile("fast")
        assert profile.provider == "openai"
        assert profile.model == "gpt-4o-mini"

    def test_unknown_profile_raises(self):
        config = FolioConfig()
        with pytest.raises(ValueError, match="Unknown LLM profile 'bogus'"):
            config.llm.resolve_profile("bogus")

    def test_legacy_config_creates_synthetic_profile(self):
        """Legacy config creates default_<provider> per spec §3.4."""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write("llm:\n  provider: anthropic\n  model: claude-haiku-4-5-20251001\n")
            f.flush()
            config = FolioConfig.load(Path(f.name))
        profile = config.llm.resolve_profile()
        assert profile.name == "default_anthropic"
        assert profile.provider == "anthropic"
        assert profile.model == "claude-haiku-4-5-20251001"
        # Legacy also creates routing
        assert "convert" in config.llm.routing
        assert config.llm.routing["convert"].primary == "default_anthropic"

    def test_profile_based_config_with_routing(self):
        """Profile + routing config per spec §3.1."""
        yaml_content = """\
llm:
  profiles:
    claude:
      provider: anthropic
      model: claude-sonnet-4-20250514
    openai:
      provider: openai
      model: gpt-4o
  routing:
    default:
      primary: claude
    convert:
      primary: claude
      fallbacks: [openai]
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write(yaml_content)
            f.flush()
            config = FolioConfig.load(Path(f.name))
        assert "claude" in config.llm.profiles
        assert "openai" in config.llm.profiles

        claude = config.llm.resolve_profile("claude")
        assert claude.provider == "anthropic"

        openai = config.llm.resolve_profile("openai")
        assert openai.provider == "openai"
        assert openai.model == "gpt-4o"

        # Route resolution
        profile = config.llm.resolve_profile(task="convert")
        assert profile.name == "claude"

        # Fallbacks
        fallbacks = config.llm.get_fallbacks(task="convert")
        assert len(fallbacks) == 1
        assert fallbacks[0].name == "openai"

    def test_cli_override_disables_fallback(self):
        from folio.config import LLMProfile, LLMConfig, LLMRoute
        llm = LLMConfig(
            profiles={
                "prod": LLMProfile(name="prod"),
                "backup": LLMProfile(name="backup", provider="openai"),
            },
            routing={"convert": LLMRoute(primary="prod", fallbacks=["backup"])},
        )
        # Without override: fallbacks are returned
        assert len(llm.get_fallbacks(task="convert")) == 1
        # With override: fallback disabled
        assert llm.get_fallbacks(override="prod", task="convert") == []

    def test_undefined_route_falls_back_to_default(self):
        from folio.config import LLMProfile, LLMConfig, LLMRoute
        llm = LLMConfig(
            profiles={
                "main": LLMProfile(name="main"),
            },
            routing={"default": LLMRoute(primary="main")},
        )
        # "convert" route not defined → falls back to default
        profile = llm.resolve_profile(task="convert")
        assert profile.name == "main"

    def test_ingest_route_resolution(self):
        from folio.config import LLMProfile, LLMConfig, LLMRoute
        llm = LLMConfig(
            profiles={
                "default": LLMProfile(name="default"),
                "ingest_main": LLMProfile(name="ingest_main", provider="openai"),
            },
            routing={
                "default": LLMRoute(primary="default"),
                "ingest": LLMRoute(primary="ingest_main"),
            },
        )
        profile = llm.resolve_profile(task="ingest")
        assert profile.name == "ingest_main"
        assert profile.provider == "openai"

    def test_ingest_route_falls_back_to_default(self):
        from folio.config import LLMProfile, LLMConfig, LLMRoute
        llm = LLMConfig(
            profiles={"main": LLMProfile(name="main")},
            routing={"default": LLMRoute(primary="main")},
        )
        profile = llm.resolve_profile(task="ingest")
        assert profile.name == "main"

    def test_ingest_fallbacks_follow_default_when_missing(self):
        from folio.config import LLMProfile, LLMConfig, LLMRoute
        llm = LLMConfig(
            profiles={
                "main": LLMProfile(name="main"),
                "backup": LLMProfile(name="backup", provider="google"),
            },
            routing={
                "default": LLMRoute(primary="main", fallbacks=["backup"]),
            },
        )
        fallbacks = llm.get_fallbacks(task="ingest")
        assert [p.name for p in fallbacks] == ["backup"]

    def test_api_key_env_auto_generated(self):
        from folio.config import LLMProfile
        p = LLMProfile(name="test", provider="openai")
        assert p.api_key_env == "OPENAI_API_KEY"

        p2 = LLMProfile(name="test", provider="google")
        assert p2.api_key_env == "GEMINI_API_KEY"  # Not GOOGLE_API_KEY

        p3 = LLMProfile(name="test", provider="anthropic")
        assert p3.api_key_env == "ANTHROPIC_API_KEY"

    def test_api_key_env_explicit(self):
        from folio.config import LLMProfile
        p = LLMProfile(name="test", provider="openai", api_key_env="MY_CUSTOM_KEY")
        assert p.api_key_env == "MY_CUSTOM_KEY"

    def test_base_url_env_defaults_empty(self):
        from folio.config import LLMProfile
        p = LLMProfile(name="test", provider="openai")
        assert p.base_url_env == ""

    def test_base_url_env_explicit(self):
        from folio.config import LLMProfile
        p = LLMProfile(
            name="test",
            provider="openai",
            base_url_env="OPENAI_BASE_URL",
        )
        assert p.base_url_env == "OPENAI_BASE_URL"

    def test_profile_config_loads_base_url_env(self):
        yaml_content = """\
llm:
  profiles:
    gateway_openai:
      provider: openai
      model: gpt-4o
      api_key_env: OPENAI_API_KEY
      base_url_env: OPENAI_BASE_URL
  routing:
    default:
      primary: gateway_openai
"""
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write(yaml_content)
            f.flush()
            config = FolioConfig.load(Path(f.name))

        profile = config.llm.resolve_profile()
        assert profile.name == "gateway_openai"
        assert profile.base_url_env == "OPENAI_BASE_URL"

    def test_cli_llm_profile_option_accepted(self):
        from click.testing import CliRunner
        from folio.cli import cli

        runner = CliRunner()
        with tempfile.NamedTemporaryFile(suffix=".pptx", delete=False) as f:
            f.write(b"fake")
            f.flush()
            result = runner.invoke(cli, ["convert", f.name, "--llm-profile", "default"])
            # Should NOT fail with "No such option"
            assert "No such option" not in (result.output or "")

    def test_batch_llm_profile_option_accepted(self):
        from click.testing import CliRunner
        from folio.cli import cli

        runner = CliRunner()
        with tempfile.TemporaryDirectory() as tmpdir:
            result = runner.invoke(cli, ["batch", tmpdir, "--llm-profile", "default"])
            assert "No such option" not in (result.output or "")


class TestLLMConfigValidation:
    """Test LLM config validation per spec §3.2."""

    def test_unsupported_provider_rejects(self):
        from folio.config import LLMProfile, LLMConfig, LLMRoute
        with pytest.raises(ValueError, match="unsupported provider 'bogus'"):
            FolioConfig(
                llm=LLMConfig(
                    profiles={"bad": LLMProfile(name="bad", provider="bogus")},
                    routing={"default": LLMRoute(primary="bad")},
                )
            )

    def test_missing_routing_default_rejects(self):
        from folio.config import LLMProfile, LLMConfig, LLMRoute
        with pytest.raises(ValueError, match="routing.default"):
            FolioConfig(
                llm=LLMConfig(
                    profiles={"main": LLMProfile(name="main")},
                    routing={"convert": LLMRoute(primary="main")},
                )
            )

    def test_dangling_route_target_rejects(self):
        from folio.config import LLMProfile, LLMConfig, LLMRoute
        with pytest.raises(ValueError, match="missing profile 'nonexistent'"):
            FolioConfig(
                llm=LLMConfig(
                    profiles={"main": LLMProfile(name="main")},
                    routing={"default": LLMRoute(primary="nonexistent")},
                )
            )

    def test_dangling_fallback_rejects(self):
        from folio.config import LLMProfile, LLMConfig, LLMRoute
        with pytest.raises(ValueError, match="fallback references missing profile 'ghost'"):
            FolioConfig(
                llm=LLMConfig(
                    profiles={"main": LLMProfile(name="main")},
                    routing={"default": LLMRoute(primary="main", fallbacks=["ghost"])},
                )
            )

    def test_valid_config_passes_validation(self):
        from folio.config import LLMProfile, LLMConfig, LLMRoute
        # Should not raise
        config = FolioConfig(
            llm=LLMConfig(
                profiles={
                    "main": LLMProfile(name="main", provider="anthropic"),
                    "backup": LLMProfile(name="backup", provider="google"),
                },
                routing={
                    "default": LLMRoute(primary="main"),
                    "convert": LLMRoute(primary="main", fallbacks=["backup"]),
                },
            )
        )
        assert "main" in config.llm.profiles

    def test_invalid_profile_name_rejects(self):
        """S1: Profile names must match ^[a-z][a-z0-9_]*$."""
        from folio.config import LLMProfile, LLMConfig, LLMRoute
        with pytest.raises(ValueError, match="does not match required pattern"):
            FolioConfig(
                llm=LLMConfig(
                    profiles={"My-Profile": LLMProfile(name="My-Profile")},
                    routing={"default": LLMRoute(primary="My-Profile")},
                )
            )

    def test_numeric_start_profile_name_rejects(self):
        from folio.config import LLMProfile, LLMConfig, LLMRoute
        with pytest.raises(ValueError, match="does not match required pattern"):
            FolioConfig(
                llm=LLMConfig(
                    profiles={"123bad": LLMProfile(name="123bad")},
                    routing={"default": LLMRoute(primary="123bad")},
                )
            )

    def test_fallback_self_reference_rejects(self):
        """M8: Fallback must not reference same profile as primary."""
        from folio.config import LLMProfile, LLMConfig, LLMRoute
        with pytest.raises(ValueError, match="self-referencing fallback"):
            FolioConfig(
                llm=LLMConfig(
                    profiles={"main": LLMProfile(name="main")},
                    routing={"default": LLMRoute(primary="main", fallbacks=["main"])},
                )
            )

    def test_duplicate_fallback_rejects(self):
        """M8: Duplicate fallback entries must be rejected."""
        from folio.config import LLMProfile, LLMConfig, LLMRoute
        with pytest.raises(ValueError, match="duplicate fallback"):
            FolioConfig(
                llm=LLMConfig(
                    profiles={
                        "main": LLMProfile(name="main", provider="anthropic"),
                        "backup": LLMProfile(name="backup", provider="openai"),
                    },
                    routing={
                        "default": LLMRoute(
                            primary="main",
                            fallbacks=["backup", "backup"],
                        ),
                    },
                )
            )

    def test_non_string_base_url_env_rejects(self):
        from folio.config import LLMProfile, LLMConfig, LLMRoute
        with pytest.raises(ValueError, match="base_url_env must be a string"):
            FolioConfig(
                llm=LLMConfig(
                    profiles={
                        "main": LLMProfile(
                            name="main",
                            provider="openai",
                            base_url_env=123,  # type: ignore[arg-type]
                        ),
                    },
                    routing={"default": LLMRoute(primary="main")},
                )
            )


class TestReviewConfidenceThreshold:
    """Test review_confidence_threshold config field."""

    def test_default_value(self):
        config = FolioConfig()
        assert config.conversion.review_confidence_threshold == 0.6

    def test_explicit_yaml_load(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write("conversion:\n  review_confidence_threshold: 0.8\n")
            f.flush()
            config = FolioConfig.load(Path(f.name))
        assert config.conversion.review_confidence_threshold == 0.8

    def test_below_zero_raises(self):
        from folio.config import ConversionConfig
        with pytest.raises(ValueError, match="review_confidence_threshold"):
            FolioConfig(conversion=ConversionConfig(review_confidence_threshold=-0.1))

    def test_above_one_raises(self):
        from folio.config import ConversionConfig
        with pytest.raises(ValueError, match="review_confidence_threshold"):
            FolioConfig(conversion=ConversionConfig(review_confidence_threshold=1.1))

    def test_non_numeric_raises(self):
        from folio.config import ConversionConfig
        with pytest.raises(ValueError, match="review_confidence_threshold"):
            FolioConfig(conversion=ConversionConfig(review_confidence_threshold="high"))


class TestDiagramMaxTokensConfig:
    """Test diagram_max_tokens config field."""

    def test_default_value(self):
        config = FolioConfig()
        assert config.conversion.diagram_max_tokens == 16384

    def test_explicit_yaml_load(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write("conversion:\n  diagram_max_tokens: 8192\n")
            f.flush()
            config = FolioConfig.load(Path(f.name))
        assert config.conversion.diagram_max_tokens == 8192

    def test_zero_raises(self):
        from folio.config import ConversionConfig
        with pytest.raises(ValueError, match="diagram_max_tokens"):
            FolioConfig(conversion=ConversionConfig(diagram_max_tokens=0))

    def test_negative_raises(self):
        from folio.config import ConversionConfig
        with pytest.raises(ValueError, match="diagram_max_tokens"):
            FolioConfig(conversion=ConversionConfig(diagram_max_tokens=-100))

    def test_non_int_raises(self):
        from folio.config import ConversionConfig
        with pytest.raises(ValueError, match="diagram_max_tokens"):
            FolioConfig(conversion=ConversionConfig(diagram_max_tokens="auto"))


class TestMaxImagePixelsConfig:
    """Test max_image_pixels config field."""

    def test_default_is_none(self):
        config = FolioConfig()
        assert config.conversion.max_image_pixels is None

    def test_explicit_yaml_load(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write("conversion:\n  max_image_pixels: 89478485\n")
            f.flush()
            config = FolioConfig.load(Path(f.name))
        assert config.conversion.max_image_pixels == 89478485

    def test_none_is_valid(self):
        from folio.config import ConversionConfig
        # Should not raise
        config = FolioConfig(conversion=ConversionConfig(max_image_pixels=None))
        assert config.conversion.max_image_pixels is None

    def test_zero_raises(self):
        from folio.config import ConversionConfig
        with pytest.raises(ValueError, match="max_image_pixels"):
            FolioConfig(conversion=ConversionConfig(max_image_pixels=0))

    def test_negative_raises(self):
        from folio.config import ConversionConfig
        with pytest.raises(ValueError, match="max_image_pixels"):
            FolioConfig(conversion=ConversionConfig(max_image_pixels=-1))


# ── P3: Large-document warning config ──────────────────────────────────

class TestLargeDocumentWarnPages:
    """P3: Config field for large_document_warn_pages."""

    def test_default_is_50(self):
        config = FolioConfig()
        assert config.conversion.large_document_warn_pages == 50

    def test_yaml_loading(self, tmp_path):
        yaml_path = tmp_path / "folio.yaml"
        yaml_path.write_text(
            "conversion:\n"
            "  large_document_warn_pages: 100\n"
            "llm:\n"
            "  profiles:\n"
            "    default:\n"
            "      provider: anthropic\n"
            "      model: claude-sonnet-4-20250514\n"
            "  routing:\n"
            "    default:\n"
            "      primary: default\n"
        )
        config = FolioConfig.load(yaml_path)
        assert config.conversion.large_document_warn_pages == 100

    def test_zero_raises(self):
        from folio.config import ConversionConfig
        with pytest.raises(ValueError, match="large_document_warn_pages"):
            FolioConfig(conversion=ConversionConfig(large_document_warn_pages=0))

    def test_negative_raises(self):
        from folio.config import ConversionConfig
        with pytest.raises(ValueError, match="large_document_warn_pages"):
            FolioConfig(conversion=ConversionConfig(large_document_warn_pages=-1))


class TestV15ConfigCompatibility:
    def test_representative_v1_5_folio_yaml_loads_unchanged(self, tmp_path):
        """The profile/routing/provider shape shipped in v1.5 remains loadable."""
        path = tmp_path / "folio.yaml"
        path.write_text(
            """library_root: ./library

sources:
  - name: client_engagement
    path: ./path/to/engagement/documents
    target_prefix: Client Name
  - name: validation_corpus
    path: ./tests/validation/corpus
    target_prefix: ''

llm:
  profiles:
    anthropic_sonnet:
      provider: anthropic
      model: claude-sonnet-4-20250514
      api_key_env: ANTHROPIC_API_KEY
      base_url_env: ANTHROPIC_BASE_URL
    openai_gpt4o:
      provider: openai
      model: gpt-4o
      api_key_env: OPENAI_API_KEY
      base_url_env: OPENAI_BASE_URL
    google_gemini:
      provider: google
      model: gemini-2.5-pro
      api_key_env: GEMINI_API_KEY
      base_url_env: GEMINI_BASE_URL
  routing:
    default:
      primary: anthropic_sonnet
      fallbacks: [openai_gpt4o]
    convert:
      primary: anthropic_sonnet
      fallbacks: [openai_gpt4o, google_gemini]
    enrich:
      primary: anthropic_sonnet
      fallbacks: [openai_gpt4o]

providers:
  anthropic:
    interaction_max_tokens: 16384

conversion:
  image_dpi: 150
  image_format: png
  default_passes: 1
  density_threshold: 2.0
  pptx_renderer: powerpoint
  libreoffice_timeout: 120
""",
            encoding="utf-8",
        )

        config = FolioConfig.load(path)

        assert config.library_root == Path("library")
        assert [source.name for source in config.sources] == [
            "client_engagement",
            "validation_corpus",
        ]
        assert config.llm.resolve_profile(task="convert").name == "anthropic_sonnet"
        assert [
            profile.name for profile in config.llm.get_fallbacks(task="convert")
        ] == ["openai_gpt4o", "google_gemini"]
        assert config.llm.profiles["anthropic_sonnet"].base_url_env == (
            "ANTHROPIC_BASE_URL"
        )
        assert config.providers["anthropic"].interaction_max_tokens == 16384
        assert config.conversion.pptx_renderer == "powerpoint"
        assert config.conversion.libreoffice_timeout == 120


class TestV16ModelDefaults:
    def test_missing_profile_model_is_provider_aware(self, tmp_path):
        path = tmp_path / "folio.yaml"
        path.write_text(
            "llm:\n"
            "  profiles:\n"
            "    primary:\n"
            "      provider: openai\n"
            "    backup:\n"
            "      provider: google\n"
            "  routing:\n"
            "    default:\n"
            "      primary: primary\n",
            encoding="utf-8",
        )
        config = FolioConfig.load(path)
        assert config.llm.profiles["primary"].model == "gpt-5.6-terra"
        assert config.llm.profiles["backup"].model == "gemini-3.5-flash"

    def test_explicit_model_is_preserved_byte_for_byte(self, tmp_path):
        path = tmp_path / "folio.yaml"
        path.write_text(
            "llm:\n"
            "  profiles:\n"
            "    primary:\n"
            "      provider: google\n"
            "      model: '  gemini-private-latest  '\n"
            "  routing:\n"
            "    default:\n"
            "      primary: primary\n",
            encoding="utf-8",
        )
        config = FolioConfig.load(path)
        assert config.llm.profiles["primary"].model == "  gemini-private-latest  "

    @pytest.mark.parametrize(
        ("field", "value", "message"),
        [
            ("model", 0, "model must be a non-empty string"),
            ("api_key_env", None, "api_key_env must be a string"),
        ],
    )
    def test_falsey_non_string_profile_values_are_not_silently_defaulted(
        self, field, value, message
    ):
        from folio.config import LLMConfig, LLMProfile, LLMRoute

        kwargs = {field: value}
        profile = LLMProfile(name="primary", provider="openai", **kwargs)
        with pytest.raises(ValueError, match=message):
            FolioConfig(
                llm=LLMConfig(
                    profiles={"primary": profile},
                    routing={"default": LLMRoute(primary="primary")},
                )
            )


class TestV16ConfigStructure:
    @pytest.mark.parametrize(
        ("content", "message"),
        [
            ("- not\n- a\n- mapping\n", "root must be a mapping"),
            ("llm: [not-a-mapping]\n", "llm must be a mapping"),
            ("conversion: [not-a-mapping]\n", "conversion must be a mapping"),
            ("providers: [not-a-mapping]\n", "providers must be a mapping"),
        ],
    )
    def test_structurally_invalid_sections_fail_with_safe_value_errors(
        self, tmp_path, content, message
    ):
        path = tmp_path / "folio.yaml"
        path.write_text(content, encoding="utf-8")
        with pytest.raises(ValueError, match=message):
            FolioConfig.load(path)


class TestEnvFileConfiguration:
    def test_records_raw_value_and_actual_config_location(self, tmp_path):
        config_path = tmp_path / "nested" / "folio.yaml"
        config_path.parent.mkdir()
        config_path.write_text("env_file: secrets/.folio.env\n", encoding="utf-8")
        config = FolioConfig.load(config_path)
        assert config.env_file == "secrets/.folio.env"
        assert config.config_path == config_path.resolve()
        assert config.config_dir == config_path.parent.resolve()
        assert config.resolve_env_file_path() == config_path.parent / "secrets/.folio.env"

    def test_missing_requested_config_still_retains_location(self, tmp_path):
        config_path = tmp_path / "missing" / "folio.yaml"
        config = FolioConfig.load(config_path)
        assert config.config_path == config_path.resolve()
        assert config.config_dir == config_path.parent.resolve()

    def test_empty_env_file_value_is_structurally_invalid(self, tmp_path):
        path = tmp_path / "folio.yaml"
        path.write_text("env_file: ''\n", encoding="utf-8")
        with pytest.raises(ValueError, match="env_file"):
            FolioConfig.load(path)


class TestSelectedEnvFileParser:
    def test_literal_values_and_selected_names_only(self, tmp_path):
        path = tmp_path / ".folio.env"
        path.write_text(
            "  # full-line comment\n"
            "UNRELATED=discard-me\n"
            "BROKEN UNSELECTED RECORD\n"
            "SELECTED_TOKEN=  key#'\\\\=value  \n"
            "SELECTED_GATEWAY=https://gateway.example/internal\n",
            encoding="utf-8",
        )
        values = load_selected_env_file(path, {"SELECTED_TOKEN", "SELECTED_GATEWAY"})
        assert values == {
            "SELECTED_TOKEN": "  key#'\\\\=value  ",
            "SELECTED_GATEWAY": "https://gateway.example/internal",
        }

    def test_duplicate_selected_name_is_rejected(self, tmp_path):
        path = tmp_path / ".folio.env"
        path.write_text("SELECTED_TOKEN=one\nSELECTED_TOKEN=two\n", encoding="utf-8")
        with pytest.raises(ValueError, match="Duplicate selected"):
            load_selected_env_file(path, {"SELECTED_TOKEN"})

    @pytest.mark.parametrize("terminator", ["\x85", "\u2028"])
    def test_extended_terminator_duplicates_remain_conservatively_rejected(
        self, tmp_path, terminator
    ):
        path = tmp_path / ".folio.env"
        path.write_text(
            f"SELECTED_TOKEN=one{terminator}SELECTED_TOKEN=two\n",
            encoding="utf-8",
        )

        with pytest.raises(ValueError, match="Duplicate selected"):
            load_selected_env_file(path, {"SELECTED_TOKEN"})

    def test_record_terminator_definition_matches_splitlines(self):
        assert ENV_RECORD_TERMINATORS == frozenset(
            {
                "\r",
                "\n",
                "\x0b",
                "\x0c",
                "\x1c",
                "\x1d",
                "\x1e",
                "\x85",
                "\u2028",
                "\u2029",
            }
        )
        for terminator in ENV_RECORD_TERMINATORS:
            assert f"first{terminator}second".splitlines() == ["first", "second"]

    @pytest.mark.parametrize(
        "record",
        [
            "SELECTED_TOKEN",
            " SELECTED_TOKEN=value",
            "export SELECTED_TOKEN=value",
            "SELECTED_TOKEN =value",
        ],
    )
    def test_malformed_selected_record_is_rejected(self, tmp_path, record):
        path = tmp_path / ".folio.env"
        path.write_text(record + "\n", encoding="utf-8")
        with pytest.raises(ValueError, match="Malformed selected"):
            load_selected_env_file(path, {"SELECTED_TOKEN"})

    def test_symlink_and_non_regular_paths_are_rejected(self, tmp_path):
        real = tmp_path / "real.env"
        real.write_text("SELECTED_TOKEN=value\n", encoding="utf-8")
        link = tmp_path / "linked.env"
        link.symlink_to(real)
        with pytest.raises(ValueError, match="symlink"):
            load_selected_env_file(link, {"SELECTED_TOKEN"})
        dangling = tmp_path / "dangling.env"
        dangling.symlink_to(tmp_path / "missing.env")
        with pytest.raises(ValueError, match="symlink"):
            load_selected_env_file(dangling, {"SELECTED_TOKEN"})
        with pytest.raises(ValueError, match="regular file"):
            load_selected_env_file(tmp_path, {"SELECTED_TOKEN"})


class TestCredentialCohorts:
    @staticmethod
    def _config(tmp_path):
        config_path = tmp_path / "folio.yaml"
        config_path.write_text(
            "env_file: .folio.env\n"
            "llm:\n"
            "  profiles:\n"
            "    primary:\n"
            "      provider: openai\n"
            "      model: gpt-private\n"
            "      api_key_env: OPENAI_KEY\n"
            "      base_url_env: OPENAI_GATEWAY\n"
            "    backup:\n"
            "      provider: google\n"
            "      model: gemini-private\n"
            "      api_key_env: GEMINI_KEY\n"
            "  routing:\n"
            "    default:\n"
            "      primary: primary\n"
            "      fallbacks: [backup]\n",
            encoding="utf-8",
        )
        return FolioConfig.load(config_path)

    def test_env_file_cohort_resolves_exact_values(self, tmp_path):
        config = self._config(tmp_path)
        (tmp_path / ".folio.env").write_text(
            "OPENAI_KEY=  secret#'\\\\=bytes  \n"
            "OPENAI_GATEWAY=http://gateway.internal/v1\n"
            "UNRELATED=ignored\n",
            encoding="utf-8",
        )
        profile = config.llm.profiles["primary"]
        resolved = config.resolve_profile_credentials(profile, environ={})
        assert resolved.source == "env_file"
        assert resolved.api_key == "  secret#'\\\\=bytes  "
        assert resolved.base_url == "http://gateway.internal/v1"
        assert "secret" not in repr(resolved)
        assert "gateway.internal" not in repr(resolved)

    def test_process_presence_selects_complete_process_cohort(self, tmp_path):
        config = self._config(tmp_path)
        (tmp_path / ".folio.env").write_text(
            "OPENAI_KEY=file-key\n"
            "OPENAI_GATEWAY=https://file-gateway.example\n",
            encoding="utf-8",
        )
        profile = config.llm.profiles["primary"]
        with pytest.raises(ProviderConfigurationError) as captured:
            config.resolve_profile_credentials(
                profile,
                environ={"OPENAI_KEY": "process-key"},
            )
        assert captured.value.code == "missing_base_url"
        assert "file-gateway" not in str(captured.value)

    def test_blank_process_key_does_not_fall_back_to_env_file(self, tmp_path):
        config = self._config(tmp_path)
        (tmp_path / ".folio.env").write_text(
            "OPENAI_KEY=file-key\n"
            "OPENAI_GATEWAY=https://gateway.example\n",
            encoding="utf-8",
        )
        profile = config.llm.profiles["primary"]
        with pytest.raises(ProviderConfigurationError) as captured:
            config.resolve_profile_credentials(
                profile,
                environ={
                    "OPENAI_KEY": "",
                    "OPENAI_GATEWAY": "https://process.example",
                },
            )
        assert captured.value.code == "missing_api_key"

    def test_profiles_choose_independent_sources(self, tmp_path):
        config = self._config(tmp_path)
        (tmp_path / ".folio.env").write_text(
            "OPENAI_KEY=file-key\n"
            "OPENAI_GATEWAY=https://file.example\n"
            "GEMINI_KEY=file-gemini-key\n",
            encoding="utf-8",
        )
        profiles = tuple(config.llm.profiles.values())
        process = {
            "OPENAI_KEY": "process-key",
            "OPENAI_GATEWAY": "https://process.example",
        }
        env_values = config.load_env_file_for_profiles(profiles, environ=process)
        assert "OPENAI_KEY" not in env_values
        assert env_values == {"GEMINI_KEY": "file-gemini-key"}
        primary = config.resolve_profile_credentials(
            config.llm.profiles["primary"],
            environ=process,
            env_values=env_values,
        )
        backup = config.resolve_profile_credentials(
            config.llm.profiles["backup"],
            environ=process,
            env_values=env_values,
        )
        assert primary.source == "process"
        assert backup.source == "env_file"

    def test_invalid_gateway_is_sanitized(self, tmp_path):
        config = self._config(tmp_path)
        unsafe = "https://user:password@gateway.example/path?secret=value"
        (tmp_path / ".folio.env").write_text(
            f"OPENAI_KEY=key\nOPENAI_GATEWAY={unsafe}\n",
            encoding="utf-8",
        )
        with pytest.raises(ProviderConfigurationError) as captured:
            config.resolve_profile_credentials(
                config.llm.profiles["primary"],
                environ={},
            )
        assert captured.value.code == "invalid_base_url"
        assert unsafe not in str(captured.value)
        assert unsafe not in repr(captured.value)


class TestV16EnvironmentNameValidation:
    @pytest.mark.parametrize(
        ("field", "value"),
        [("api_key_env", "BAD-NAME"), ("base_url_env", "9BAD")],
    )
    def test_profile_environment_names_are_validated(self, tmp_path, field, value):
        path = tmp_path / "folio.yaml"
        path.write_text(
            "llm:\n"
            "  profiles:\n"
            "    primary:\n"
            "      provider: openai\n"
            f"      {field}: {value}\n"
            "  routing:\n"
            "    default:\n"
            "      primary: primary\n",
            encoding="utf-8",
        )
        with pytest.raises(ValueError, match=field):
            FolioConfig.load(path)
