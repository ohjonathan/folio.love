"""Shared builder for the Tier-4 gold-corpus used by graph-operations tests.

Reproduces the exact 22-node / 3-engagement synthetic topology frozen in
``tests/validation/tier4_graph_traversal_demand_oracles.py`` as a real Folio
library (registry.json + frontmatter notes), so the product CLI can be exercised
against the frozen gold scenarios. The topology is loaded directly from the
oracle module to guarantee fidelity (no hand transcription).

Client assignment (the oracle NODES tuple carries engagement but not client):
engagements ``clienta_*`` -> ``ClientA``; ``clientb_*`` -> ``ClientB``;
``None`` engagement -> unscoped (no client).
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import yaml

_ORACLE_PATH = (
    Path(__file__).resolve().parent / "validation" / "tier4_graph_traversal_demand_oracles.py"
)

_SINGULAR = {"supersedes", "instantiates"}
_SOURCE_BACKED_TYPES = {"evidence", "deliverable", "interaction"}

# The active engagement used by the gold scenarios.
ACTIVE_SCOPE = "ClientA/clienta_ddq126"


def _load_oracle():
    spec = importlib.util.spec_from_file_location("tier4_oracle_fixture", _ORACLE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_ORACLE = _load_oracle()
NODES = _ORACLE.NODES  # id -> (type, engagement, review_status, is_digest, title)
EDGES = _ORACLE.EDGES  # (source, relation, target)


def short(node_id: str) -> str:
    return node_id.split("_")[-1]


def nid(label: str) -> str:
    """Resolve a short label (e.g. 'market-sizing') to a full document id.

    Short labels are the last underscore-delimited segment. The only collision
    in the frozen fixture is ``engagement`` (both context docs); it is
    disambiguated by preferring the active ``ddq126`` engagement.
    """
    if label in NODES:
        return label
    matches = [n for n in NODES if short(n) == label]
    if len(matches) == 1:
        return matches[0]
    ddq = [n for n in matches if "ddq126" in n]
    if len(ddq) == 1:
        return ddq[0]
    raise KeyError(f"ambiguous or unknown label: {label}")


def _client_for(engagement):
    if engagement is None:
        return None
    if engagement.startswith("clienta"):
        return "ClientA"
    if engagement.startswith("clientb"):
        return "ClientB"
    return None


def _relations_for(node_id: str) -> dict:
    """Collect this node's outgoing relations as a frontmatter dict."""
    by_relation: dict[str, list[str]] = {}
    for src, rel, tgt in EDGES:
        if src == node_id:
            by_relation.setdefault(rel, []).append(tgt)
    fields: dict[str, object] = {}
    for rel, targets in by_relation.items():
        if rel in _SINGULAR:
            fields[rel] = targets[0]
        else:
            fields[rel] = sorted(targets)
    return fields


def build_gold_corpus(tmp_path: Path) -> Path:
    """Materialize the gold corpus under ``tmp_path``; return the folio.yaml path."""
    library = tmp_path / "library"
    library.mkdir(parents=True, exist_ok=True)

    decks: dict[str, dict] = {}
    for node_id, (ntype, engagement, review_status, is_digest, title) in NODES.items():
        client = _client_for(engagement)
        subdir = engagement or "reference"
        markdown_path = f"{subdir}/{node_id}.md"
        deck_dir = subdir

        entry: dict = {
            "id": node_id,
            "title": title,
            "type": ntype,
            "markdown_path": markdown_path,
            "deck_dir": deck_dir,
            "review_status": review_status,
        }
        if client is not None:
            entry["client"] = client
        if engagement is not None:
            entry["engagement"] = engagement
        if is_digest:
            entry["subtype"] = "digest"
        if node_id == nid("customer-refs"):
            entry["review_flags"] = ["unvalidated_claim_slide_3"]
        if ntype in _SOURCE_BACKED_TYPES:
            entry.update(
                {
                    "source_relative_path": f"{node_id}.pptx",
                    "source_hash": f"{node_id}-hash",
                    "version": 1,
                    "converted": "2026-04-01T00:00:00Z",
                }
            )
        decks[node_id] = entry

        # Frontmatter note.
        fm: dict = {
            "id": node_id,
            "title": title,
            "type": ntype,
            "status": "active",
            "review_status": review_status,
        }
        if client is not None:
            fm["client"] = client
        if engagement is not None:
            fm["engagement"] = engagement
        if is_digest:
            fm["subtype"] = "digest"
        if node_id == nid("customer-refs"):
            fm["review_flags"] = ["unvalidated_claim_slide_3"]
        if ntype in _SOURCE_BACKED_TYPES:
            fm.update({"curation_level": "L0", "source": f"{node_id}.pptx",
                       "source_hash": f"{node_id}-hash", "version": 1})
        fm.update(_relations_for(node_id))

        note_path = library / markdown_path
        note_path.parent.mkdir(parents=True, exist_ok=True)
        yaml_str = yaml.dump(fm, default_flow_style=False, sort_keys=False, allow_unicode=True)
        note_path.write_text(f"---\n{yaml_str}---\n\n# {title}\n", encoding="utf-8")

    registry = {"_schema_version": 2, "updated_at": "2026-04-01T00:00:00Z", "decks": decks}
    (library / "registry.json").write_text(json.dumps(registry, indent=2), encoding="utf-8")

    config_path = tmp_path / "folio.yaml"
    config_path.write_text(yaml.dump({"library_root": str(library)}, default_flow_style=False))
    return config_path
