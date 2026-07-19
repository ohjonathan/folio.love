"""Active-engagement scope resolution for Folio v1.7.0 document graph operations.

Resolves exactly one ``(client, engagement)`` pair for a graph query, using
canonical registry fields (never path prefixes). Resolution order:

1. Explicit ``--scope CLIENT/ENGAGEMENT``.
2. Exact ``defaults.client`` AND ``defaults.engagement`` from ``folio.yaml``.
3. The only distinct non-empty ``(client, engagement)`` pair in the registry.

Zero or ambiguous candidates are refused with a sorted, bounded, actionable
response. This module is read-only and writes nothing.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .config import FolioConfig
from .tracking import registry as registry_mod

# Bound the number of candidate engagements surfaced in a refusal message.
_CANDIDATE_CAP = 50


@dataclass(frozen=True)
class ResolvedScope:
    """A resolved, single ``(client, engagement)`` active scope."""

    client: str
    engagement: str


@dataclass(frozen=True)
class ScopeRefusal:
    """A structured scope-resolution refusal.

    ``code`` is one of ``scope_required`` | ``scope_not_found`` |
    ``scope_ambiguous``. ``candidates`` is a sorted, bounded list of engagement
    ids the operator can choose from.
    """

    code: str
    message: str
    candidates: tuple[str, ...] = ()


def _distinct_pairs(registry_data: dict) -> list[tuple[str, str]]:
    """Sorted distinct non-empty ``(client, engagement)`` pairs in the registry.

    Uses canonical ``client``/``engagement`` fields. Entries missing either
    field (e.g. unscoped reference documents with ``engagement: None``) are not
    scope candidates.
    """
    pairs: set[tuple[str, str]] = set()
    for entry_data in registry_data.get("decks", {}).values():
        entry = registry_mod.entry_from_dict(entry_data)
        if entry.client and entry.engagement:
            pairs.add((entry.client, entry.engagement))
    return sorted(pairs)


def _candidate_engagements(pairs: list[tuple[str, str]]) -> tuple[str, ...]:
    """Sorted, bounded list of distinct engagement ids for a refusal message."""
    engagements = sorted({eng for _client, eng in pairs})
    return tuple(engagements[:_CANDIDATE_CAP])


def resolve_scope(
    registry_data: dict,
    config: FolioConfig,
    *,
    scope_arg: Optional[str] = None,
) -> ResolvedScope | ScopeRefusal:
    """Resolve the single active ``(client, engagement)`` scope.

    See module docstring for the three-tier order and refusal codes.
    """
    pairs = _distinct_pairs(registry_data)
    candidates = _candidate_engagements(pairs)

    # Tier 1 — explicit --scope CLIENT/ENGAGEMENT.
    if scope_arg is not None:
        client, sep, engagement = scope_arg.partition("/")
        if not sep or not client or not engagement:
            return ScopeRefusal(
                code="scope_required",
                message=(
                    "Malformed --scope. Use --scope CLIENT/ENGAGEMENT "
                    "(a single slash separating client and engagement)."
                ),
                candidates=candidates,
            )
        if (client, engagement) in pairs:
            return ResolvedScope(client=client, engagement=engagement)
        return ScopeRefusal(
            code="scope_not_found",
            message=(
                f"No documents found for scope '{client}/{engagement}'. "
                "Choose one of the known engagements or check the spelling."
            ),
            candidates=candidates,
        )

    # Tier 2 — exact defaults.client + defaults.engagement (both required).
    default_client = config.defaults.client
    default_engagement = config.defaults.engagement
    if default_client and default_engagement:
        if (default_client, default_engagement) in pairs:
            return ResolvedScope(client=default_client, engagement=default_engagement)
        return ScopeRefusal(
            code="scope_not_found",
            message=(
                f"Configured defaults '{default_client}/{default_engagement}' "
                "match no documents in the registry. Set --scope explicitly."
            ),
            candidates=candidates,
        )

    # Tier 3 — the only distinct non-empty pair.
    if len(pairs) == 1:
        client, engagement = pairs[0]
        return ResolvedScope(client=client, engagement=engagement)
    if len(pairs) == 0:
        return ScopeRefusal(
            code="scope_required",
            message=(
                "No scoped documents in the registry. Set folio.yaml defaults "
                "or pass --scope CLIENT/ENGAGEMENT."
            ),
            candidates=(),
        )
    return ScopeRefusal(
        code="scope_ambiguous",
        message=(
            "Multiple engagements are present; specify one with "
            "--scope CLIENT/ENGAGEMENT."
        ),
        candidates=candidates,
    )
