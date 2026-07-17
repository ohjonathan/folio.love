"""CLI contracts for doctor and automatic command-scoped preflight."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from click.testing import CliRunner

from folio.cli import cli
from folio.preflight import (
    CHECK_IDS,
    LLM_CHECK_IDS,
    PreflightCheck,
    PreflightReport,
)


def _check(
    check_id: str,
    *,
    status: str = "pass",
    code: str = "ok",
    message: str = "Ready.",
) -> PreflightCheck:
    return PreflightCheck(
        id=check_id,
        status=status,
        code=code,
        message=message,
    )


def _report(
    mode: str,
    *,
    ready: bool,
    failing_id: str | None = None,
    failing_code: str = "model_unavailable",
) -> PreflightReport:
    checks = []
    for check_id in CHECK_IDS:
        if check_id == failing_id:
            checks.append(
                _check(
                    check_id,
                    status="fail" if not ready else "warn",
                    code=failing_code,
                    message="Configured readiness failed.",
                )
            )
        elif mode == "skip" and check_id in LLM_CHECK_IDS and failing_id is None:
            checks.append(
                _check(
                    check_id,
                    status="skip",
                    code="not_applicable",
                    message="LLM analysis is not applicable.",
                )
            )
        elif not ready and check_id in LLM_CHECK_IDS and failing_id != check_id:
            checks.append(
                _check(
                    check_id,
                    status="skip",
                    code="not_applicable",
                    message="Not checked after failure.",
                )
            )
        else:
            checks.append(_check(check_id))
    return PreflightReport(ready=ready, llm_mode=mode, checks=tuple(checks))


def _conversion_result(tmp_path: Path):
    return SimpleNamespace(
        output_path=tmp_path / "output.md",
        slide_count=1,
        renderer_used="powerpoint",
        version=1,
        deck_id="deck-id",
        changes=SimpleNamespace(has_changes=False),
        cache_stats=None,
        diagram_retry_candidates=[],
    )


def test_doctor_json_is_only_the_stable_envelope(tmp_path: Path):
    source = tmp_path / "transcript.txt"
    source.write_text("non-empty")
    report = _report("skip", ready=True)

    with patch("folio.preflight.run_preflight", return_value=report):
        result = CliRunner().invoke(cli, ["doctor", str(source), "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.output)
    assert list(payload) == [
        "schema_version",
        "ready",
        "degraded",
        "llm_mode",
        "checks",
    ]
    assert payload["schema_version"] == "1.0"
    assert payload["degraded"] is False
    assert [item["id"] for item in payload["checks"]] == list(CHECK_IDS)
    assert "Ready:" not in result.output


def test_doctor_human_output_has_status_words_and_no_source_workflows():
    report = _report("skip", ready=True)
    with patch("folio.preflight.run_preflight", return_value=report):
        result = CliRunner().invoke(cli, ["doctor"])

    assert result.exit_code == 0
    assert "PASS config.structure" in result.output
    assert "SKIP llm.credentials" in result.output
    assert "[workflows:" in result.output
    assert "folio doctor SOURCE_OR_DIRECTORY" in result.output


def test_doctor_optional_llm_failure_labels_policy_ready_as_degraded(tmp_path: Path):
    source = tmp_path / "transcript.txt"
    source.write_text("non-empty")
    report = _report(
        "skip",
        ready=True,
        failing_id="llm.gateway",
        failing_code="gateway_missing",
    )

    with patch("folio.preflight.run_preflight", return_value=report):
        result = CliRunner().invoke(cli, ["doctor", str(source)])

    assert result.exit_code == 0
    assert (
        "Ready under current policy: yes | LLM mode: skip (degraded)"
        in result.output
    )


def test_report_degraded_envelope_distinguishes_skip_reason_and_other_modes():
    cases = (
        (_report("skip", ready=True), False),
        (
            _report(
                "skip",
                ready=True,
                failing_id="llm.gateway",
                failing_code="gateway_missing",
            ),
            True,
        ),
        (
            _report(
                "fail",
                ready=False,
                failing_id="llm.gateway",
                failing_code="gateway_missing",
            ),
            False,
        ),
        (_report("run", ready=True), False),
    )

    for report, expected in cases:
        assert report.degraded is expected
        assert report.to_dict()["degraded"] is expected


def test_doctor_directory_pattern_is_discovered_once(tmp_path: Path):
    (tmp_path / "a.txt").write_text("a")
    (tmp_path / "b.txt").write_text("b")
    (tmp_path / "ignored.md").write_text("ignored")
    report = _report("skip", ready=True)

    with patch("folio.preflight.run_preflight", return_value=report) as run:
        result = CliRunner().invoke(
            cli,
            ["doctor", str(tmp_path), "--pattern", "*.txt"],
        )

    assert result.exit_code == 0
    assert run.call_count == 1
    assert run.call_args.args[0] == [tmp_path / "a.txt", tmp_path / "b.txt"]


def test_doctor_empty_directory_match_is_a_stable_failure(tmp_path: Path):
    result = CliRunner().invoke(
        cli,
        ["doctor", str(tmp_path), "--pattern", "*.pptx", "--json"],
    )

    assert result.exit_code == 1
    payload = json.loads(result.output)
    source_check = next(
        item for item in payload["checks"] if item["id"] == "source.selection"
    )
    assert payload["ready"] is False
    assert source_check["code"] == "source_empty"


def test_doctor_invalid_config_json_is_redacted(tmp_path: Path):
    config = tmp_path / "folio.yaml"
    config.write_text("llm: [tenant-secret-value\n")

    result = CliRunner().invoke(
        cli,
        ["--config", str(config), "doctor", "--json"],
    )

    assert result.exit_code == 1
    payload = json.loads(result.output)
    config_check = next(
        item for item in payload["checks"] if item["id"] == "config.structure"
    )
    assert config_check["code"] == "config_invalid"
    assert "tenant-secret-value" not in result.output


def test_doctor_strict_llm_failure_prints_exact_copy(tmp_path: Path):
    source = tmp_path / "transcript.txt"
    source.write_text("non-empty")
    report = _report(
        "fail",
        ready=False,
        failing_id="llm.model",
    )

    with patch("folio.preflight.run_preflight", return_value=report):
        result = CliRunner().invoke(
            cli,
            ["doctor", str(source), "--require-llm"],
        )

    assert result.exit_code == 1
    assert (
        "LLM readiness is required, but the configured route is unavailable. "
        "No output was created."
    ) in result.output


def test_convert_strict_failure_never_constructs_converter(tmp_path: Path):
    source = tmp_path / "deck.pdf"
    source.write_bytes(b"non-empty")
    report = _report(
        "fail",
        ready=False,
        failing_id="llm.credentials",
        failing_code="credential_missing",
    )

    with (
        patch("folio.preflight.run_preflight", return_value=report),
        patch("folio.cli.FolioConverter") as converter,
    ):
        result = CliRunner().invoke(
            cli,
            ["convert", str(source), "--require-llm"],
        )

    assert result.exit_code == 1
    converter.assert_not_called()
    assert (
        "LLM readiness is required, but the configured route is unavailable. "
        "No output was created."
    ) in result.output


def test_optional_skip_prints_degraded_copy_once_and_forwards_report(tmp_path: Path):
    source = tmp_path / "deck.pdf"
    source.write_bytes(b"non-empty")
    report = _report(
        "skip",
        ready=True,
        failing_id="llm.model",
    )
    converter = MagicMock()
    converter.convert.return_value = _conversion_result(tmp_path)

    with (
        patch("folio.preflight.run_preflight", return_value=report),
        patch("folio.cli.FolioConverter", return_value=converter),
    ):
        result = CliRunner().invoke(cli, ["convert", str(source)])

    copy = (
        "LLM analysis was skipped. Source capture continues, and the saved output "
        "is flagged for review."
    )
    assert result.exit_code == 0, result.output
    assert result.output.count(copy) == 1
    assert converter.convert.call_args.kwargs["preflight_report"] is report


def test_not_applicable_docx_remains_ready_under_strict_mode(tmp_path: Path):
    source = tmp_path / "document.docx"
    source.write_bytes(b"non-empty")
    report = _report("skip", ready=True)
    converter = MagicMock()
    converted = _conversion_result(tmp_path)
    converted.renderer_used = "document-text"
    converter.convert.return_value = converted

    with (
        patch("folio.preflight.run_preflight", return_value=report),
        patch("folio.cli.FolioConverter", return_value=converter),
    ):
        result = CliRunner().invoke(
            cli,
            ["convert", str(source), "--require-llm"],
        )

    assert result.exit_code == 0, result.output
    assert "LLM analysis was skipped" not in result.output


def test_legacy_ppt_warning_uses_exact_copy(tmp_path: Path):
    source = tmp_path / "legacy.ppt"
    source.write_bytes(b"non-empty")
    report = _report(
        "skip",
        ready=True,
        failing_id="llm.credentials",
        failing_code="credential_missing",
    )
    converter = MagicMock()
    converter.convert.return_value = _conversion_result(tmp_path)

    with (
        patch("folio.preflight.run_preflight", return_value=report),
        patch("folio.cli.FolioConverter", return_value=converter),
    ):
        result = CliRunner().invoke(cli, ["convert", str(source)])

    assert result.exit_code == 0, result.output
    assert (
        "Legacy .ppt text is extracted from a rendered PDF and may have lower "
        "fidelity than native .pptx extraction."
    ) in result.output
