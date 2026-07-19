"""Unit tests for the shared mutation/init JSON envelope + error taxonomy."""

from __future__ import annotations

import json

from folio import envelope as env


def test_schema_version_is_one_zero():
    assert env.SCHEMA_VERSION == "1.0"


def test_envelope_fixed_key_order():
    e = env.build_envelope("links.add", ok=True, result={"changed": True}, error=None)
    assert list(e.keys()) == ["schema_version", "command", "ok", "result", "error"]


def test_success_envelope():
    e = env.success_envelope("deliverable.init", {"id": "x"})
    assert e["ok"] is True and e["error"] is None and e["result"] == {"id": "x"}


def test_capture_error_exit_and_error_object():
    err = env.CaptureError("cross_client_forbidden", "nope")
    assert err.exit_code == 1
    e = env.error_envelope("links.add", err)
    assert e["ok"] is False and e["result"] is None
    assert e["error"] == {"code": "cross_client_forbidden", "message": "nope"}


def test_capture_error_extra_carried():
    err = env.CaptureError("write_failed", "boom", extra={"recovery": "manual_required"})
    assert err.to_error()["recovery"] == "manual_required"


def test_all_domain_codes_exit_1():
    assert all(v == 1 for v in env.EXIT_FOR_CODE.values())
    assert "registry_corrupt" in env.EXIT_FOR_CODE
    assert "document_exists" in env.EXIT_FOR_CODE


def test_render_deterministic():
    e = env.success_envelope("links.add", {"changed": False, "b": 1, "a": 2})
    assert env.render_envelope(e) == env.render_envelope(json.loads(env.render_envelope(e)))
