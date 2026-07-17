"""Safe, programmatic LLM setup service.

The CLI integration is intentionally split in two:

1. ``prepare_setup`` validates destinations and Git index state before the CLI
   asks for a secret.
2. The CLI obtains the secret with hidden input and passes it to
   ``apply_setup``.  Model validation and every filesystem write happen there.

This module has no Click dependency and never logs or renders secret values.
"""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
import errno
import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
from typing import Any, Callable, Mapping
from urllib.parse import urlparse

import yaml

from .config import ENV_RECORD_TERMINATORS


_PROFILE_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_ENV_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_SUPPORTED_PROVIDERS = frozenset({"anthropic", "openai", "google"})
_API_KEY_ENVS: Mapping[str, str] = {
    "anthropic": "ANTHROPIC_API_KEY",
    "openai": "OPENAI_API_KEY",
    "google": "GEMINI_API_KEY",
}
_BASE_URL_ENVS: Mapping[str, str] = {
    "anthropic": "ANTHROPIC_BASE_URL",
    "openai": "OPENAI_BASE_URL",
    "google": "GEMINI_BASE_URL",
}
_ABSENT_FINGERPRINT = "absent"

DefaultModelResolver = Callable[[str], str]
ModelValidator = Callable[["SetupModelValidationRequest"], Any]


class SetupError(RuntimeError):
    """Base class for safe setup failures."""


class SetupValidationError(SetupError):
    """Configuration or candidate profile validation failed."""


class SetupSecurityError(SetupError):
    """A destination or Git state is unsafe for secret publication."""


class SetupStateError(SetupError):
    """A prepared input changed before publication."""


class SetupPublicationError(SetupError):
    """Ordered publication failed without exposing secret values."""

    def __init__(self, changed_paths: tuple[Path, ...] = ()) -> None:
        self.changed_paths = changed_paths
        rendered = ", ".join(str(path) for path in changed_paths) or "none"
        super().__init__(
            "Setup could not finish. The following paths changed: "
            f"{rendered}. No secret value is shown. Correct the reported "
            "problem and rerun folio setup llm."
        )


@dataclass(frozen=True)
class SetupModelValidationRequest:
    """Secret-safe request passed to profile-only model validation."""

    profile_name: str
    provider: str
    model: str
    api_key_env: str
    base_url_env: str
    api_key: str = field(repr=False)
    base_url: str | None = field(default=None, repr=False)


@dataclass(frozen=True)
class SetupPlan:
    """Prompt-safe setup plan produced before hidden secret input."""

    config_path: Path
    env_path: Path
    gitignore_path: Path
    profile_name: str
    provider: str
    model: str
    api_key_env: str
    base_url_env: str
    routed: bool
    base_url: str | None = field(default=None, repr=False)
    config_text: str = field(default="", repr=False)
    gitignore_text: str = field(default="", repr=False)
    config_fingerprint: str = field(default=_ABSENT_FINGERPRINT, repr=False)
    env_fingerprint: str = field(default=_ABSENT_FINGERPRINT, repr=False)
    gitignore_fingerprint: str = field(default=_ABSENT_FINGERPRINT, repr=False)


@dataclass(frozen=True)
class SetupResult:
    """Sanitized setup result suitable for CLI output."""

    profile_name: str
    provider: str
    model: str
    config_path: Path
    env_path: Path
    gitignore_path: Path
    changed_paths: tuple[Path, ...]
    routed: bool
    network_check_skipped: bool


@dataclass(frozen=True)
class _AtomicWriteFailure(Exception):
    replaced: bool


def prepare_setup(
    config_path: Path | str = Path("folio.yaml"),
    *,
    profile: str | None = None,
    provider: str | None = None,
    model: str | None = None,
    base_url: str | None = None,
    default_model_resolver: DefaultModelResolver | None = None,
) -> SetupPlan:
    """Prepare setup before the CLI requests a secret.

    This performs destination, Git-index, option, routing, and merge checks but
    writes nothing.  In particular, an indexed or intent-to-add ``.folio.env``
    is rejected here so the CLI can abort before hidden input.
    """

    config_path = Path(config_path).expanduser()
    if not config_path.is_absolute():
        config_path = Path.cwd() / config_path
    config_path = config_path.absolute()
    config_dir = config_path.parent
    if not config_dir.exists() or not config_dir.is_dir():
        raise SetupValidationError("The configuration directory does not exist.")

    env_path = config_dir / ".folio.env"
    gitignore_path = config_dir / ".gitignore"
    destinations = (config_path, env_path, gitignore_path)
    _validate_destinations(destinations)
    _refuse_indexed_env(config_dir, env_path)

    raw = _load_yaml_mapping(config_path)
    selected_name, profiles, routing = _select_profile(raw, profile)
    selected = profiles.get(selected_name)
    existing = selected is not None
    existing_data = deepcopy(selected) if selected is not None else {}

    selected_provider = _select_provider(existing_data, provider)
    provider_changed = bool(
        existing
        and isinstance(existing_data.get("provider"), str)
        and existing_data.get("provider") != selected_provider
    )
    selected_model = _select_model(
        existing_data,
        model,
        selected_provider,
        provider_changed=provider_changed,
        default_model_resolver=default_model_resolver,
    )

    if existing and not provider_changed:
        existing_key_env = existing_data.get("api_key_env")
        if existing_key_env is not None and not isinstance(existing_key_env, str):
            raise SetupValidationError(
                "The existing API-key environment name is invalid."
            )
        api_key_env = (
            existing_key_env
            if isinstance(existing_key_env, str) and existing_key_env
            else _API_KEY_ENVS[selected_provider]
        )
    else:
        api_key_env = _API_KEY_ENVS[selected_provider]
    _validate_env_name(api_key_env, "API-key environment name")

    selected_base_url, base_url_env = _select_base_url(
        existing_data,
        base_url,
        selected_provider,
        profile_exists=existing,
        provider_changed=provider_changed,
    )
    if base_url_env and base_url_env == api_key_env:
        raise SetupValidationError(
            "The API-key and base URL environment names must be distinct."
        )
    if base_url_env and selected_base_url is None:
        process_key = os.environ.get(api_key_env)
        selected_base_url = (
            os.environ.get(base_url_env)
            if isinstance(process_key, str) and process_key
            else _lookup_env_value(_read_text(env_path), base_url_env)
        )
        if not selected_base_url:
            raise SetupValidationError(
                "The configured gateway value is missing from the selected credential cohort."
            )
        _validate_base_url(selected_base_url)

    updated = deepcopy(raw)
    llm = _mapping_child(updated, "llm")
    updated_profiles = _mapping_child(llm, "profiles")
    updated_routing = _mapping_child(llm, "routing")
    profile_data = deepcopy(existing_data)
    profile_data.update(
        {
            "provider": selected_provider,
            "model": selected_model,
            "api_key_env": api_key_env,
            "base_url_env": base_url_env,
        }
    )
    updated_profiles[selected_name] = profile_data
    if "default" not in updated_routing:
        updated_routing["default"] = {"primary": selected_name}
    updated["env_file"] = ".folio.env"

    is_routed = _profile_is_routed(updated_routing, selected_name)
    config_text = yaml.safe_dump(
        updated,
        sort_keys=False,
        allow_unicode=True,
        default_flow_style=False,
    )

    gitignore_current = _read_text(gitignore_path)
    gitignore_text = _ensure_final_env_ignore(gitignore_current)

    return SetupPlan(
        config_path=config_path,
        env_path=env_path,
        gitignore_path=gitignore_path,
        profile_name=selected_name,
        provider=selected_provider,
        model=selected_model,
        api_key_env=api_key_env,
        base_url_env=base_url_env,
        routed=is_routed,
        base_url=selected_base_url,
        config_text=config_text,
        gitignore_text=gitignore_text,
        config_fingerprint=_fingerprint(config_path),
        env_fingerprint=_fingerprint(env_path),
        gitignore_fingerprint=_fingerprint(gitignore_path),
    )


def apply_setup(
    plan: SetupPlan,
    secret: str,
    *,
    skip_network_check: bool = False,
    model_validator: ModelValidator | None = None,
) -> SetupResult:
    """Validate and publish a prepared setup plan atomically per destination."""

    _validate_secret(secret)
    _validate_env_name(plan.api_key_env, "API-key environment name")
    if plan.base_url_env:
        _validate_env_name(plan.base_url_env, "base URL environment name")
    if plan.base_url_env and plan.base_url_env == plan.api_key_env:
        raise SetupValidationError(
            "The API-key and base URL environment names must be distinct."
        )
    destinations = (plan.config_path, plan.env_path, plan.gitignore_path)
    _validate_destinations(destinations)
    _refuse_indexed_env(plan.config_path.parent, plan.env_path)
    _assert_unchanged(plan)

    if not skip_network_check:
        request = SetupModelValidationRequest(
            profile_name=plan.profile_name,
            provider=plan.provider,
            model=plan.model,
            api_key_env=plan.api_key_env,
            base_url_env=plan.base_url_env,
            api_key=secret,
            base_url=plan.base_url,
        )
        try:
            validator = (
                model_validator
                if model_validator is not None
                else _load_default_model_validator()
            )
            validation = validator(request)
            outcome = _validation_outcome(validation)
        except Exception:
            raise SetupValidationError(
                "The configured model could not be validated. No files were changed."
            ) from None
        if outcome != "available":
            raise SetupValidationError(
                "The configured model is not available. No files were changed."
            )

    env_current = _read_text(plan.env_path)
    env_updates = {plan.api_key_env: secret}
    if plan.base_url_env and plan.base_url is not None:
        env_updates[plan.base_url_env] = plan.base_url
    env_text = _upsert_env_values(env_current, env_updates)

    changed: list[Path] = []
    active_path: Path | None = None
    try:
        if _read_text(plan.gitignore_path) != plan.gitignore_text:
            active_path = plan.gitignore_path
            _publish_path(plan.gitignore_path, plan.gitignore_text, mode=None)
            changed.append(plan.gitignore_path)
            active_path = None

        _verify_effective_ignore(plan.config_path.parent, plan.env_path)

        if _read_text(plan.config_path) != plan.config_text:
            active_path = plan.config_path
            _publish_path(plan.config_path, plan.config_text, mode=None)
            changed.append(plan.config_path)
            active_path = None

        env_mode = _file_mode(plan.env_path)
        if env_current != env_text or env_mode != 0o600:
            active_path = plan.env_path
            _publish_path(plan.env_path, env_text, mode=0o600)
            changed.append(plan.env_path)
            active_path = None
    except _AtomicWriteFailure as exc:
        if exc.replaced and active_path is not None and active_path not in changed:
            changed.append(active_path)
        raise SetupPublicationError(tuple(changed)) from None
    except SetupError:
        raise SetupPublicationError(tuple(changed)) from None

    return SetupResult(
        profile_name=plan.profile_name,
        provider=plan.provider,
        model=plan.model,
        config_path=plan.config_path,
        env_path=plan.env_path,
        gitignore_path=plan.gitignore_path,
        changed_paths=tuple(changed),
        routed=plan.routed,
        network_check_skipped=skip_network_check,
    )


def setup_llm(
    secret: str,
    config_path: Path | str = Path("folio.yaml"),
    *,
    profile: str | None = None,
    provider: str | None = None,
    model: str | None = None,
    base_url: str | None = None,
    skip_network_check: bool = False,
    default_model_resolver: DefaultModelResolver | None = None,
    model_validator: ModelValidator | None = None,
) -> SetupResult:
    """Convenience wrapper for non-interactive callers.

    Interactive CLI code should call ``prepare_setup`` before prompting and
    then ``apply_setup`` so unsafe Git index state is detected before input.
    """

    plan = prepare_setup(
        config_path,
        profile=profile,
        provider=provider,
        model=model,
        base_url=base_url,
        default_model_resolver=default_model_resolver,
    )
    return apply_setup(
        plan,
        secret,
        skip_network_check=skip_network_check,
        model_validator=model_validator,
    )


def _select_profile(
    raw: dict[str, Any], explicit: str | None
) -> tuple[str, dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    llm_raw = raw.get("llm")
    if llm_raw is None:
        llm_raw = {}
    if not isinstance(llm_raw, dict):
        raise SetupValidationError("The llm configuration must be a mapping.")

    profiles_raw = llm_raw.get("profiles")
    if profiles_raw is None:
        profiles_raw = {}
    if not isinstance(profiles_raw, dict):
        raise SetupValidationError("LLM profiles must be a mapping.")

    profiles: dict[str, dict[str, Any]] = {}
    for name, value in profiles_raw.items():
        if not isinstance(name, str) or not _PROFILE_NAME_RE.fullmatch(name):
            raise SetupValidationError("An existing LLM profile name is invalid.")
        if not isinstance(value, dict):
            raise SetupValidationError("Each LLM profile must be a mapping.")
        profiles[name] = deepcopy(value)

    routing_raw = llm_raw.get("routing")
    if routing_raw is None:
        routing_raw = {}
    if not isinstance(routing_raw, dict):
        raise SetupValidationError("LLM routing must be a mapping.")

    routing: dict[str, dict[str, Any]] = {}
    for route_name, value in routing_raw.items():
        if not isinstance(route_name, str) or not isinstance(value, dict):
            raise SetupValidationError("Each LLM route must be a named mapping.")
        primary = value.get("primary", "")
        if not isinstance(primary, str):
            raise SetupValidationError("Each LLM route primary must be a string.")
        if primary and primary not in profiles:
            raise SetupValidationError(
                "An LLM route references a missing profile; setup did not modify it."
            )
        fallbacks = value.get("fallbacks", [])
        if fallbacks is None:
            fallbacks = []
        if not isinstance(fallbacks, list) or any(
            not isinstance(item, str) or item not in profiles for item in fallbacks
        ):
            raise SetupValidationError(
                "An LLM route fallback references a missing profile; setup did not modify it."
            )
        if primary and primary in fallbacks:
            raise SetupValidationError(
                "An LLM route contains a self-referencing fallback; setup did not modify it."
            )
        if len(fallbacks) != len(set(fallbacks)):
            raise SetupValidationError(
                "An LLM route contains duplicate fallbacks; setup did not modify it."
            )
        routing[route_name] = deepcopy(value)

    if explicit is not None:
        if not isinstance(explicit, str) or not _PROFILE_NAME_RE.fullmatch(explicit):
            raise SetupValidationError(
                "Profile names must match ^[a-z][a-z0-9_]*$."
            )
        selected = explicit
    else:
        default_route = routing.get("default")
        if default_route and default_route.get("primary"):
            selected = default_route["primary"]
        elif "default" in profiles:
            selected = "default"
        else:
            selected = "default"

    return selected, profiles, routing


def _select_provider(existing: dict[str, Any], requested: str | None) -> str:
    if requested is None:
        candidate = existing.get("provider", "anthropic")
    else:
        candidate = requested
    if not isinstance(candidate, str) or candidate not in _SUPPORTED_PROVIDERS:
        raise SetupValidationError(
            "Provider must be one of: anthropic, google, openai."
        )
    return candidate


def _select_model(
    existing: dict[str, Any],
    requested: str | None,
    provider: str,
    *,
    provider_changed: bool,
    default_model_resolver: DefaultModelResolver | None,
) -> str:
    if requested is not None:
        candidate = requested
    elif not provider_changed and "model" in existing:
        candidate = existing["model"]
    else:
        try:
            resolver = (
                default_model_resolver
                if default_model_resolver is not None
                else _load_default_model_resolver()
            )
            candidate = resolver(provider)
        except Exception:
            raise SetupValidationError("The model policy is unavailable.") from None
    if (
        not isinstance(candidate, str)
        or not candidate
        or any(char in candidate for char in ("\r", "\n", "\x00"))
    ):
        raise SetupValidationError("The configured model ID is invalid.")
    return candidate


def _select_base_url(
    existing_data: dict[str, Any],
    requested: str | None,
    provider: str,
    *,
    profile_exists: bool,
    provider_changed: bool,
) -> tuple[str | None, str]:
    if requested is not None:
        _validate_base_url(requested)
        return requested, _BASE_URL_ENVS[provider]
    if profile_exists and not provider_changed:
        base_env = existing_data.get("base_url_env", "")
        if not isinstance(base_env, str):
            raise SetupValidationError("The existing base URL environment name is invalid.")
        if base_env:
            _validate_env_name(base_env, "base URL environment name")
        return None, base_env
    return None, ""


def _load_default_model_resolver() -> DefaultModelResolver:
    try:
        from .llm.model_policy import default_model_for_provider
    except (ImportError, AttributeError):
        raise SetupValidationError("The model policy is unavailable.") from None
    return default_model_for_provider


def _load_default_model_validator() -> ModelValidator:
    try:
        from .preflight import validate_setup_model
    except (ImportError, AttributeError):
        raise SetupValidationError(
            "Model validation is unavailable. No files were changed."
        ) from None
    return validate_setup_model


def _validation_outcome(value: Any) -> str:
    if value is True:
        return "available"
    if value is False or value is None:
        return "unavailable"
    if isinstance(value, str):
        return value
    outcome = getattr(value, "outcome", None)
    return outcome if isinstance(outcome, str) else "unavailable"


def _validate_secret(secret: str) -> None:
    if not isinstance(secret, str) or not secret:
        raise SetupValidationError("An API key is required. No files were changed.")
    if "\x00" in secret or any(
        terminator in secret for terminator in ENV_RECORD_TERMINATORS
    ):
        raise SetupValidationError(
            "The API key contains an unsupported record separator or control "
            "character. No files were changed."
        )


def _validate_base_url(value: str) -> None:
    if (
        not isinstance(value, str)
        or not value
        or "\x00" in value
        or any(terminator in value for terminator in ENV_RECORD_TERMINATORS)
        or any(ord(char) < 32 or ord(char) == 127 for char in value)
    ):
        raise SetupValidationError("The supplied gateway URL is invalid.")
    parsed = urlparse(value)
    try:
        port = parsed.port
    except ValueError:
        raise SetupValidationError("The supplied gateway URL is invalid.") from None
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or (port is not None and not 1 <= port <= 65535)
    ):
        raise SetupValidationError("The supplied gateway URL is invalid.")


def _validate_env_name(value: str, label: str) -> None:
    if not isinstance(value, str) or not _ENV_NAME_RE.fullmatch(value):
        raise SetupValidationError(f"The {label} is invalid.")


def _mapping_child(parent: dict[str, Any], key: str) -> dict[str, Any]:
    value = parent.get(key)
    if value is None:
        value = {}
        parent[key] = value
    if not isinstance(value, dict):
        raise SetupValidationError(f"The {key} configuration must be a mapping.")
    return value


def _profile_is_routed(routing: dict[str, Any], profile_name: str) -> bool:
    for route in routing.values():
        if not isinstance(route, dict):
            continue
        if route.get("primary") == profile_name:
            return True
        fallbacks = route.get("fallbacks", [])
        if isinstance(fallbacks, list) and profile_name in fallbacks:
            return True
    return False


def _load_yaml_mapping(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        raw = yaml.safe_load(_read_text(path)) or {}
    except (OSError, UnicodeError, yaml.YAMLError):
        raise SetupValidationError(
            "The existing configuration could not be read safely."
        ) from None
    if not isinstance(raw, dict):
        raise SetupValidationError("The existing configuration must be a mapping.")
    return raw


def _read_text(path: Path) -> str:
    if not path.exists():
        return ""
    try:
        with path.open("r", encoding="utf-8", newline="") as handle:
            return handle.read()
    except (OSError, UnicodeError):
        raise SetupValidationError("A setup destination could not be read safely.") from None


def _ensure_final_env_ignore(content: str) -> str:
    meaningful = [
        line.strip()
        for line in content.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    if meaningful and meaningful[-1] == "/.folio.env":
        return content
    prefix = content
    if prefix and not prefix.endswith(("\n", "\r")):
        prefix += "\n"
    return f"{prefix}/.folio.env\n"


def _upsert_env_values(content: str, updates: Mapping[str, str]) -> str:
    for name, value in updates.items():
        _validate_env_name(name, "environment name")
        if (
            not isinstance(value, str)
            or "\x00" in value
            or any(terminator in value for terminator in ENV_RECORD_TERMINATORS)
        ):
            raise SetupValidationError("An environment value is invalid.")

    lines = content.splitlines(keepends=True)
    locations: dict[str, list[int]] = {name: [] for name in updates}
    for index, line in enumerate(lines):
        body, _ending = _split_line_ending(line)
        if not body.strip() or body.lstrip().startswith("#"):
            continue
        if "=" not in body:
            if _line_mentions_selected_name(body, locations):
                raise SetupValidationError(
                    "A selected environment record is malformed."
                )
            continue
        name, _value = body.split("=", 1)
        if name in locations:
            locations[name].append(index)
        elif _line_mentions_selected_name(body, locations):
            raise SetupValidationError(
                "A selected environment record is malformed."
            )

    remove_indices: set[int] = set()
    for name, indices in locations.items():
        if len(indices) > 1:
            if not _is_legacy_embedded_duplicate_tail(lines, indices):
                raise SetupValidationError(
                    "A selected environment name is assigned more than once."
                )
            # Older setup versions admitted the extended splitlines record
            # terminators inside a value.  A second assignment before the
            # next CR/LF boundary is therefore part of that corrupt value's
            # tail, not a separately written record.  The caller's new value
            # is authoritative, so discard only those duplicate tail records.
            remove_indices.update(indices[1:])
        rendered = f"{name}={updates[name]}"
        if indices:
            index = indices[0]
            _body, ending = _split_line_ending(lines[index])
            lines[index] = rendered + ending
        else:
            if lines and not _split_line_ending(lines[-1])[1]:
                lines[-1] += "\n"
            lines.append(rendered + "\n")
    return "".join(
        line for index, line in enumerate(lines) if index not in remove_indices
    )


def _is_legacy_embedded_duplicate_tail(
    lines: list[str],
    indices: list[int],
) -> bool:
    """Identify duplicates embedded in one value by the former writer bug.

    The old validator rejected CR/LF but admitted every other ``splitlines``
    boundary.  Consequently, duplicate selected assignments belong to one
    formerly written value only when every boundary from the first assignment
    through the final duplicate is an extended (non-CR/LF) terminator.  Normal
    duplicate records remain a hard error.
    """

    first, last = indices[0], indices[-1]
    for index in range(first, last):
        _body, ending = _split_line_ending(lines[index])
        if ending not in ENV_RECORD_TERMINATORS or ending in {"\r", "\n"}:
            return False
    return True


def _lookup_env_value(content: str, selected_name: str) -> str | None:
    values: list[str] = []
    for line in content.splitlines(keepends=True):
        body, _ending = _split_line_ending(line)
        if not body.strip() or body.lstrip().startswith("#") or "=" not in body:
            continue
        name, value = body.split("=", 1)
        if name == selected_name:
            values.append(value)
    if len(values) > 1:
        raise SetupValidationError(
            "A selected environment name is assigned more than once."
        )
    return values[0] if values else None


def _line_mentions_selected_name(
    line: str,
    selected_names: Mapping[str, Any] | set[str],
) -> bool:
    """Recognize malformed shell-like records targeting selected names."""

    for name in selected_names:
        pattern = rf"^\s*(?:export\s+)?{re.escape(name)}(?:\s|=|$)"
        if re.match(pattern, line):
            return True
    return False


def _split_line_ending(line: str) -> tuple[str, str]:
    if line.endswith("\r\n"):
        return line[:-2], "\r\n"
    if line and line[-1] in ENV_RECORD_TERMINATORS:
        return line[:-1], line[-1:]
    return line, ""


def _validate_destinations(paths: tuple[Path, ...]) -> None:
    if len(set(paths)) != len(paths):
        raise SetupSecurityError("Setup destinations must be distinct files.")
    for path in paths:
        if path.is_symlink():
            raise SetupSecurityError(
                f"Setup refuses the symlink destination {path.name}."
            )
        if path.exists() and not path.is_file():
            raise SetupSecurityError(
                f"Setup requires the destination {path.name} to be a regular file."
            )


def _is_git_worktree(directory: Path) -> bool:
    try:
        result = subprocess.run(
            ["git", "-C", str(directory), "rev-parse", "--is-inside-work-tree"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            check=False,
        )
    except OSError:
        raise SetupSecurityError(
            "Git worktree safety could not be determined."
        ) from None
    return result.returncode == 0 and result.stdout.strip() == "true"


def _refuse_indexed_env(directory: Path, env_path: Path) -> None:
    if not _is_git_worktree(directory):
        return
    relative = os.path.relpath(env_path, directory)
    try:
        result = subprocess.run(
            [
                "git",
                "-C",
                str(directory),
                "ls-files",
                "--error-unmatch",
                "--",
                relative,
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except OSError:
        raise SetupSecurityError("Git index safety could not be verified.") from None
    if result.returncode == 0:
        raise SetupSecurityError(
            ".folio.env is tracked or intent-to-add. Remove it from Git tracking "
            "before running setup; setup did not untrack or modify it."
        )


def _verify_effective_ignore(directory: Path, env_path: Path) -> None:
    if not _is_git_worktree(directory):
        return
    relative = os.path.relpath(env_path, directory)
    try:
        result = subprocess.run(
            ["git", "-C", str(directory), "check-ignore", "-q", "--", relative],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except OSError:
        raise SetupSecurityError("Git ignore safety could not be verified.") from None
    if result.returncode != 0:
        raise SetupSecurityError(
            "The .folio.env ignore rule is not effective; no secret was written."
        )


def _fingerprint(path: Path) -> str:
    if not path.exists():
        return _ABSENT_FINGERPRINT
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        raise SetupValidationError("A setup destination could not be inspected safely.") from None


def _assert_unchanged(plan: SetupPlan) -> None:
    expected = (
        (plan.config_path, plan.config_fingerprint),
        (plan.env_path, plan.env_fingerprint),
        (plan.gitignore_path, plan.gitignore_fingerprint),
    )
    if any(_fingerprint(path) != fingerprint for path, fingerprint in expected):
        raise SetupStateError(
            "Setup inputs changed after the readiness check. Rerun folio setup llm."
        )


def _file_mode(path: Path) -> int | None:
    if not path.exists():
        return None
    try:
        return stat.S_IMODE(path.stat().st_mode)
    except OSError:
        raise SetupValidationError("A setup destination could not be inspected safely.") from None


def _publish_path(path: Path, content: str, *, mode: int | None) -> None:
    target_mode = mode
    if target_mode is None:
        target_mode = _file_mode(path) or 0o644
    fd = -1
    temp_path: Path | None = None
    replaced = False
    try:
        fd, raw_temp = tempfile.mkstemp(
            prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent)
        )
        temp_path = Path(raw_temp)
        os.fchmod(fd, target_mode)
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            fd = -1
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        _validate_destinations((path,))
        os.replace(temp_path, path)
        replaced = True
        temp_path = None
        if mode == 0o600:
            os.chmod(path, 0o600, follow_symlinks=False)
        _fsync_directory(path.parent)
    except Exception:
        if fd >= 0:
            try:
                os.close(fd)
            except OSError:
                pass
        if temp_path is not None:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass
        raise _AtomicWriteFailure(replaced=replaced) from None


def _fsync_directory(directory: Path) -> None:
    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
    try:
        fd = os.open(directory, flags)
    except OSError as exc:
        if exc.errno in {errno.EINVAL, errno.ENOTSUP, errno.EOPNOTSUPP}:
            return
        raise
    try:
        try:
            os.fsync(fd)
        except OSError as exc:
            if exc.errno not in {errno.EINVAL, errno.ENOTSUP, errno.EOPNOTSUPP}:
                raise
    finally:
        os.close(fd)


__all__ = [
    "SetupError",
    "SetupModelValidationRequest",
    "SetupPlan",
    "SetupPublicationError",
    "SetupResult",
    "SetupSecurityError",
    "SetupStateError",
    "SetupValidationError",
    "apply_setup",
    "prepare_setup",
    "setup_llm",
]
