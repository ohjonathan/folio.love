"""Tests for folio batch deduplication (P0)."""

import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from folio.cli import cli, _content_hash


@pytest.fixture(autouse=True)
def command_preflight(monkeypatch):
    """Keep legacy batch tests focused while exposing the command report seam."""
    report = SimpleNamespace(ready=True, llm_mode="run", checks=())
    preflight = MagicMock(return_value=report)
    monkeypatch.setattr("folio.cli._run_command_preflight", preflight)
    return preflight


class TestContentHash:
    """Test the streaming SHA-256 helper."""

    def test_deterministic(self, tmp_path):
        f = tmp_path / "a.txt"
        f.write_bytes(b"hello world")
        assert _content_hash(f) == _content_hash(f)

    def test_different_content_different_hash(self, tmp_path):
        a = tmp_path / "a.txt"
        b = tmp_path / "b.txt"
        a.write_bytes(b"hello")
        b.write_bytes(b"world")
        assert _content_hash(a) != _content_hash(b)

    def test_same_content_same_hash(self, tmp_path):
        a = tmp_path / "a.txt"
        b = tmp_path / "b.txt"
        a.write_bytes(b"identical content")
        b.write_bytes(b"identical content")
        assert _content_hash(a) == _content_hash(b)


class TestBatchDedup:
    """Test batch deduplication at the CLI boundary."""

    @patch("folio.cli.FolioConverter")
    def test_duplicate_files_skipped(self, mock_converter_cls, tmp_path):
        """Two identical files and one unique → only 2 conversions run."""
        # Create files
        unique = tmp_path / "unique.pptx"
        dup1 = tmp_path / "dup_a.pptx"
        dup2 = tmp_path / "dup_b.pptx"
        unique.write_bytes(b"unique content")
        dup1.write_bytes(b"same content")
        dup2.write_bytes(b"same content")

        mock_converter = MagicMock()
        mock_result = MagicMock()
        mock_result.slide_count = 1
        mock_result.renderer_used = "powerpoint"
        mock_converter.convert.return_value = mock_result
        mock_converter_cls.return_value = mock_converter

        runner = CliRunner()
        result = runner.invoke(cli, ["batch", str(tmp_path), "--pattern", "*.pptx"])

        assert mock_converter.convert.call_count == 2
        assert "duplicate of" in result.output
        assert "Duplicates skipped: 1" in result.output

    @patch("folio.cli.FolioConverter")
    def test_six_files_share_one_command_preflight_report(
        self,
        mock_converter_cls,
        command_preflight,
        tmp_path,
    ):
        for index in range(6):
            (tmp_path / f"deck_{index}.pptx").write_bytes(f"content-{index}".encode())

        mock_converter = MagicMock()
        mock_result = MagicMock(slide_count=1, renderer_used="powerpoint")
        mock_converter.convert.return_value = mock_result
        mock_converter_cls.return_value = mock_converter

        result = CliRunner().invoke(
            cli,
            ["batch", str(tmp_path), "--pattern", "*.pptx"],
        )

        assert result.exit_code == 0, result.output
        command_preflight.assert_called_once()
        assert mock_converter.convert.call_count == 6
        frozen_report = command_preflight.return_value
        assert all(
            call.kwargs["preflight_report"] is frozen_report
            for call in mock_converter.convert.call_args_list
        )

    @patch("folio.cli.FolioConverter")
    def test_different_content_both_process(self, mock_converter_cls, tmp_path):
        """Different content → both process, regardless of names.

        Note: batch uses non-recursive Path.glob(), so same-basename files in
        subdirectories are not discoverable. This test proves content-based
        dedup by verifying two files with different content are both processed.
        """
        (tmp_path / "a.pptx").write_bytes(b"content A")
        (tmp_path / "b.pptx").write_bytes(b"content B")

        mock_converter = MagicMock()
        mock_result = MagicMock()
        mock_result.slide_count = 1
        mock_result.renderer_used = "powerpoint"
        mock_converter.convert.return_value = mock_result
        mock_converter_cls.return_value = mock_converter

        runner = CliRunner()
        result = runner.invoke(cli, ["batch", str(tmp_path), "--pattern", "*.pptx"])

        assert mock_converter.convert.call_count == 2
        assert "Duplicates skipped: 0" in result.output

    @patch("folio.cli.FolioConverter")
    def test_empty_file_skipped(self, mock_converter_cls, tmp_path):
        """Empty file is skipped with warning and never converted."""
        empty = tmp_path / "empty.pptx"
        empty.write_bytes(b"")  # 0 bytes
        normal = tmp_path / "normal.pptx"
        normal.write_bytes(b"real content")

        mock_converter = MagicMock()
        mock_result = MagicMock()
        mock_result.slide_count = 1
        mock_result.renderer_used = "powerpoint"
        mock_converter.convert.return_value = mock_result
        mock_converter_cls.return_value = mock_converter

        runner = CliRunner()
        result = runner.invoke(cli, ["batch", str(tmp_path), "--pattern", "*.pptx"])

        # Only the non-empty file should be converted
        assert mock_converter.convert.call_count == 1
        assert "empty, skipped" in result.output
        assert "Empty files skipped: 1" in result.output

    @patch("folio.cli.FolioConverter")
    def test_summary_shows_both_counters(self, mock_converter_cls, tmp_path):
        """Summary always includes invalid, duplicate, and empty counters."""
        f = tmp_path / "only.pptx"
        f.write_bytes(b"content")

        mock_converter = MagicMock()
        mock_result = MagicMock()
        mock_result.slide_count = 1
        mock_result.renderer_used = "powerpoint"
        mock_converter.convert.return_value = mock_result
        mock_converter_cls.return_value = mock_converter

        runner = CliRunner()
        result = runner.invoke(cli, ["batch", str(tmp_path), "--pattern", "*.pptx"])

        assert "Non-convertible entries skipped: 0" in result.output
        assert "Duplicates skipped: 0" in result.output
        assert "Empty files skipped: 0" in result.output

    @patch("folio.cli.FolioConverter")
    def test_empty_files_not_duplicates(self, mock_converter_cls, tmp_path):
        """Empty files are counted separately from duplicates."""
        empty1 = tmp_path / "a_empty.pptx"
        empty2 = tmp_path / "b_empty.pptx"
        empty1.write_bytes(b"")
        empty2.write_bytes(b"")

        mock_converter = MagicMock()
        mock_converter_cls.return_value = mock_converter

        runner = CliRunner()
        result = runner.invoke(cli, ["batch", str(tmp_path), "--pattern", "*.pptx"])

        # Both should be skipped as empty, not as duplicates
        assert "Empty files skipped: 2" in result.output
        assert "Duplicates skipped: 0" in result.output
        assert mock_converter.convert.call_count == 0


class TestCombinedBatchScenario:
    """B4: Combined mocked batch test per spec §7.1.

    One duplicate + one empty + two unique files in a single invocation.
    """

    @patch("folio.cli.FolioConverter")
    def test_combined_batch(self, mock_converter_cls, tmp_path):
        """Mixed scenario: 2 unique, 1 duplicate, 1 empty → 2 conversions."""
        # Two unique files
        (tmp_path / "unique_a.pptx").write_bytes(b"content alpha")
        (tmp_path / "unique_b.pptx").write_bytes(b"content beta")
        # One duplicate of unique_a
        (tmp_path / "dup_of_a.pptx").write_bytes(b"content alpha")
        # One empty file
        (tmp_path / "empty.pptx").write_bytes(b"")

        mock_converter = MagicMock()
        mock_result = MagicMock()
        mock_result.slide_count = 1
        mock_result.renderer_used = "powerpoint"
        mock_converter.convert.return_value = mock_result
        mock_converter_cls.return_value = mock_converter

        runner = CliRunner()
        result = runner.invoke(cli, ["batch", str(tmp_path), "--pattern", "*.pptx"])

        # Only 2 unique non-empty files should be converted
        assert mock_converter.convert.call_count == 2
        assert "Duplicates skipped: 1" in result.output
        assert "Empty files skipped: 1" in result.output
        # Verify output mentions both skips
        assert "duplicate of" in result.output
        assert "empty, skipped" in result.output


class TestDedupRobustness:
    """R3 Blocking #3: Hash/read failures are per-file non-fatal."""

    @patch("folio.cli.FolioConverter")
    @patch("folio.cli._content_hash", side_effect=OSError("Permission denied"))
    def test_hash_failure_still_processes(self, mock_hash, mock_converter_cls, tmp_path):
        """File with hash read error is still processed (not skipped or aborted)."""
        f = tmp_path / "deck.pptx"
        f.write_bytes(b"content")

        mock_converter = MagicMock()
        mock_result = MagicMock()
        mock_result.slide_count = 1
        mock_result.renderer_used = "powerpoint"
        mock_converter.convert.return_value = mock_result
        mock_converter_cls.return_value = mock_converter

        runner = CliRunner()
        result = runner.invoke(cli, ["batch", str(tmp_path), "--pattern", "*.pptx"])

        assert result.exit_code == 0
        assert mock_converter.convert.call_count == 1
        assert "read error" in result.output
        assert "processing anyway" in result.output

    @patch("folio.cli.FolioConverter")
    def test_all_empty_batch_no_pdf_mode(self, mock_converter_cls, tmp_path):
        """All-empty batch does not print 'Mode: PDF mitigation'."""
        (tmp_path / "a.pdf").write_bytes(b"")
        (tmp_path / "b.pdf").write_bytes(b"")

        mock_converter_cls.return_value = MagicMock()

        runner = CliRunner()
        result = runner.invoke(cli, ["batch", str(tmp_path), "--pattern", "*.pdf"])

        assert "Mode: PDF mitigation" not in result.output
        assert "Empty files skipped: 2" in result.output


class TestBatchEntryIsolation:
    """Invalid glob entries are isolated before batch-wide preflight."""

    @patch("folio.cli.FolioConverter")
    def test_broad_pattern_skips_unrelated_entries_but_processes_supported_file(
        self,
        mock_converter_cls,
        command_preflight,
        tmp_path,
    ):
        healthy = tmp_path / "healthy.pptx"
        healthy.write_bytes(b"pptx content")
        unreadable = tmp_path / "unreadable.pptx"
        unreadable.write_bytes(b"unreadable metadata")
        (tmp_path / "notes.xlsx").write_bytes(b"spreadsheet")
        (tmp_path / ".DS_Store").write_bytes(b"metadata")
        (tmp_path / "assets").mkdir()

        mock_converter = MagicMock()
        mock_converter.convert.return_value = MagicMock(
            slide_count=1,
            renderer_used="powerpoint",
        )
        mock_converter_cls.return_value = mock_converter

        original_stat = Path.stat

        def selective_stat(path, *args, **kwargs):
            if path == unreadable:
                raise PermissionError("stat denied")
            return original_stat(path, *args, **kwargs)

        with patch.object(Path, "stat", selective_stat):
            result = CliRunner().invoke(
                cli,
                ["batch", str(tmp_path), "--pattern", "*"],
            )

        assert result.exit_code == 0, result.output
        command_preflight.assert_called_once()
        assert command_preflight.call_args.args[1] == [healthy]
        mock_converter.convert.assert_called_once()
        assert mock_converter.convert.call_args.kwargs["source_path"] == healthy
        assert "unsupported format" in result.output
        assert "not a file" in result.output
        assert "stat error" in result.output
        assert "Non-convertible entries skipped: 4" in result.output

    @patch("folio.cli.FolioConverter")
    def test_default_pattern_skips_dangling_and_directory_pptx_entries(
        self,
        mock_converter_cls,
        command_preflight,
        tmp_path,
    ):
        healthy = tmp_path / "healthy.pptx"
        healthy.write_bytes(b"pptx content")
        (tmp_path / "folder.pptx").mkdir()
        (tmp_path / "dangling.pptx").symlink_to(tmp_path / "missing-target.pptx")

        mock_converter = MagicMock()
        mock_converter.convert.return_value = MagicMock(
            slide_count=1,
            renderer_used="powerpoint",
        )
        mock_converter_cls.return_value = mock_converter

        result = CliRunner().invoke(cli, ["batch", str(tmp_path)])

        assert result.exit_code == 0, result.output
        command_preflight.assert_called_once()
        assert command_preflight.call_args.args[1] == [healthy]
        assert mock_converter.convert.call_count == 1
        assert "missing or dangling" in result.output
        assert "not a file" in result.output
        assert "Non-convertible entries skipped: 2" in result.output

    @patch("folio.cli.FolioConverter")
    def test_all_invalid_entries_skip_preflight_and_conversion(
        self,
        mock_converter_cls,
        command_preflight,
        tmp_path,
    ):
        (tmp_path / "folder.pptx").mkdir()
        (tmp_path / "dangling.pptx").symlink_to(tmp_path / "missing-target.pptx")
        mock_converter = MagicMock()
        mock_converter_cls.return_value = mock_converter

        result = CliRunner().invoke(cli, ["batch", str(tmp_path)])

        assert result.exit_code == 0, result.output
        command_preflight.assert_not_called()
        mock_converter.convert.assert_not_called()
        assert "Converting 0 files..." in result.output
        assert "No files processed." in result.output
        assert "Non-convertible entries skipped: 2" in result.output


class TestSameBasenameDifferentContent:
    """Literal same-basename, different content via recursive glob."""

    @patch("folio.cli.FolioConverter")
    def test_same_basename_different_content_recursive(self, mock_converter_cls, tmp_path):
        """Same basename in subdirs + recursive glob → both process (content differs)."""
        sub_a = tmp_path / "a"
        sub_b = tmp_path / "b"
        sub_a.mkdir()
        sub_b.mkdir()

        # Literally same filename, different content
        (sub_a / "deck.pptx").write_bytes(b"content A")
        (sub_b / "deck.pptx").write_bytes(b"content B")

        mock_converter = MagicMock()
        mock_result = MagicMock()
        mock_result.slide_count = 1
        mock_result.renderer_used = "powerpoint"
        mock_converter.convert.return_value = mock_result
        mock_converter_cls.return_value = mock_converter

        runner = CliRunner()
        # Recursive glob pattern discovers same-basename files in subdirs
        result = runner.invoke(cli, ["batch", str(tmp_path), "--pattern", "**/*.pptx"])

        assert mock_converter.convert.call_count == 2
        assert "Duplicates skipped: 0" in result.output

    @patch("folio.cli.FolioConverter")
    def test_same_basename_same_content_deduped(self, mock_converter_cls, tmp_path):
        """Same basename + same content via recursive glob → one deduped."""
        sub_a = tmp_path / "a"
        sub_b = tmp_path / "b"
        sub_a.mkdir()
        sub_b.mkdir()

        # Same filename AND same content
        (sub_a / "deck.pptx").write_bytes(b"identical content")
        (sub_b / "deck.pptx").write_bytes(b"identical content")

        mock_converter = MagicMock()
        mock_result = MagicMock()
        mock_result.slide_count = 1
        mock_result.renderer_used = "powerpoint"
        mock_converter.convert.return_value = mock_result
        mock_converter_cls.return_value = mock_converter

        runner = CliRunner()
        result = runner.invoke(cli, ["batch", str(tmp_path), "--pattern", "**/*.pptx"])

        assert mock_converter.convert.call_count == 1
        assert "Duplicates skipped: 1" in result.output
        assert "duplicate of" in result.output
