"""Deterministic JSON envelope + error taxonomy for relation-capture and managed
document-creation commands (`links add`/`links remove`, `analysis init`,
`deliverable init`).

This envelope is intentionally distinct from the graph-query envelope in
``folio/graph_queries.py``: it is a new, lighter five-key contract
(``schema_version``, ``command``, ``ok``, ``result``, ``error``) whose
``schema_version`` is ``"1.0"`` and is independent of the graph schema version.
"""

from __future__ import annotations

import json
from typing import Optional

SCHEMA_VERSION = "1.0"

# All domain error codes map to process exit 1. Click syntax/type validation
# failures exit 2 and are owned by Click, never wrapped in this envelope.
ERROR_CODES = (
    "registry_corrupt",
    "source_not_found",
    "target_not_found",
    "source_type_invalid",
    "self_link",
    "cross_client_forbidden",
    "cross_engagement_requires_opt_in",
    "flagged_input_requires_opt_in",
    "target_unscoped",
    "frontmatter_corrupt",
    "path_escape",
    "lock_unavailable",
    "write_failed",
    "document_exists",  # init-only: refuse overwriting an existing doc/registry id
)

EXIT_FOR_CODE = {code: 1 for code in ERROR_CODES}


class CaptureError(Exception):
    """A domain failure for a relation-capture / managed-doc command.

    ``code`` is a stable member of :data:`ERROR_CODES`. ``extra`` carries
    optional structured fields (e.g. ``recovery`` for a ``write_failed``
    double-fault) surfaced under ``error`` in JSON mode.
    """

    def __init__(self, code: str, message: str, *, extra: Optional[dict] = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.extra = dict(extra) if extra else {}

    @property
    def exit_code(self) -> int:
        return EXIT_FOR_CODE.get(self.code, 1)

    def to_error(self) -> dict:
        payload = {"code": self.code, "message": self.message}
        payload.update(self.extra)
        return payload

    def human_line(self) -> str:
        return f"✗ {self.code}: {self.message}"


def build_envelope(command: str, *, ok: bool, result: Optional[dict],
                   error: Optional[dict]) -> dict:
    """Assemble the envelope in the frozen fixed key order."""
    return {
        "schema_version": SCHEMA_VERSION,
        "command": command,
        "ok": ok,
        "result": result,
        "error": error,
    }


def success_envelope(command: str, result: dict) -> dict:
    return build_envelope(command, ok=True, result=result, error=None)


def error_envelope(command: str, err: CaptureError) -> dict:
    return build_envelope(command, ok=False, result=None, error=err.to_error())


def render_envelope(envelope: dict) -> str:
    """Deterministic, ASCII-safe JSON rendering (matches graph-query style)."""
    return json.dumps(envelope, indent=2, ensure_ascii=True, sort_keys=False)
