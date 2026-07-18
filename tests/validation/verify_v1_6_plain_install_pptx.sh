#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PYTHON="${PYTHON:-$ROOT/.venv/bin/python}"
TMP_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/folio-v1-6-wheel.XXXXXX")"
trap 'rm -rf "$TMP_ROOT"' EXIT

if [[ ! -x "$PYTHON" ]]; then
  echo "Python interpreter not found or not executable: $PYTHON" >&2
  exit 1
fi

"$PYTHON" -m build --wheel --outdir "$TMP_ROOT/dist" "$ROOT"
"$PYTHON" -m venv "$TMP_ROOT/venv"
"$TMP_ROOT/venv/bin/python" -m pip install --disable-pip-version-check \
  "$TMP_ROOT"/dist/folio_love-1.6.0-*.whl

mkdir -p "$TMP_ROOT/work"
cd "$TMP_ROOT/work"
env -u PYTHONPATH "$TMP_ROOT/venv/bin/python" - <<'PY'
from importlib.metadata import version
from pathlib import Path

from pptx import Presentation

from folio.pipeline.text import extract_structured

anthropic_version = tuple(
    int(part) for part in version("anthropic").split(".")[:3]
)
assert anthropic_version >= (0, 114, 0), anthropic_version

expected = "Folio plain-install PPTX extraction sentinel"
path = Path("plain-install.pptx")
presentation = Presentation()
slide = presentation.slides.add_slide(presentation.slide_layouts[1])
slide.shapes.title.text = "PPTX smoke"
slide.placeholders[1].text = expected
presentation.save(path)

slides = extract_structured(path)
assert slides, "plain wheel install returned no PPTX text"
assert any(expected in item.full_text for item in slides.values()), slides
print("plain-install-pptx: PASS")
print(f"plain-install-anthropic: PASS ({version('anthropic')})")
PY
