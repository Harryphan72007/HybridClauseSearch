"""Conservative as-of and scope decisions for versioned evidence."""

from __future__ import annotations

from datetime import date
from typing import Any

from hybridclausesearch.contracts import Eligibility, SearchRequest


def assess(
    version: dict[str, Any],
    document: dict[str, Any],
    request: SearchRequest,
    relations: tuple[dict[str, Any], ...] = (),
    *,
    provision_version_id: str | None = None,
) -> tuple[Eligibility, tuple[str, ...]]:
    if document.get("jurisdiction") != request.jurisdiction:
        return Eligibility.INELIGIBLE, ("jurisdiction outside requested scope",)
    if request.document_ids and version["document_id"] not in request.document_ids:
        return Eligibility.INELIGIBLE, ("document outside requested scope",)
    start = version.get("effective_from")
    end = version.get("effective_to")
    if start and request.review_date < date.fromisoformat(start):
        return Eligibility.INELIGIBLE, ("review date precedes effective_from",)
    if end and request.review_date >= date.fromisoformat(end):
        return Eligibility.INELIGIBLE, ("review date is on or after effective_to",)

    targets = {("document_version", version["document_version_id"])}
    if provision_version_id is not None:
        targets.add(("provision_version", provision_version_id))
    uncertain = set()
    for edge in relations:
        kind = edge.get("relation_type")
        target = edge.get("target", {})
        if (
            kind not in ("amends", "repeals", "replaces")
            or (target.get("record_type"), target.get("record_id")) not in targets
        ):
            continue
        when = edge.get("effective_from")
        if when is None:
            uncertain.add(f"undated {kind} relation")
        elif date.fromisoformat(when) <= request.review_date:
            if kind in ("repeals", "replaces"):
                return Eligibility.INELIGIBLE, (f"{kind} effective {when}",)
            uncertain.add(f"amendment effective {when}; scope requires review")
    if uncertain:
        return Eligibility.UNKNOWN, tuple(sorted(uncertain))
    if start is None:
        return Eligibility.UNKNOWN, ("effective_from unknown",)
    status = version.get("status", "unknown")
    if status != "in_force":
        return Eligibility.UNKNOWN, (
            f"status {status} does not establish historical applicability",
        )
    return Eligibility.ELIGIBLE, ("dated interval and explicit in_force status",)
