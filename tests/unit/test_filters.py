from __future__ import annotations

from datetime import date

from hybridclausesearch.contracts import Eligibility, SearchRequest
from hybridclausesearch.filters import assess


def test_date_scope_and_unknown_remain_distinct() -> None:
    request = SearchRequest(
        query_id="q", query="đất", snapshot_sha256="a" * 64, review_date=date(2024, 1, 1)
    )
    version = {
        "document_version_id": "dv:1",
        "document_id": "doc:1",
        "effective_from": "2020-01-01",
        "status": "in_force",
    }
    document = {"jurisdiction": "VN"}
    assert assess(version, document, request)[0] == Eligibility.ELIGIBLE
    assert assess({**version, "status": "repealed"}, document, request)[0] == Eligibility.UNKNOWN
    assert assess({**version, "effective_from": None}, document, request)[0] == Eligibility.UNKNOWN
    assert (
        assess(
            version,
            document,
            request,
            (
                {
                    "relation_type": "repeals",
                    "target": {"record_type": "document_version", "record_id": "dv:1"},
                    "effective_from": "2023-01-01",
                },
            ),
        )[0]
        == Eligibility.INELIGIBLE
    )
    assert assess(version, {"jurisdiction": "OTHER"}, request)[0] == Eligibility.INELIGIBLE


def test_known_inactive_wins_over_undated_and_missing_start() -> None:
    request = SearchRequest(
        query_id="q", query="x", snapshot_sha256="a" * 64, review_date=date(2024, 1, 1)
    )
    version = {
        "document_version_id": "dv:1",
        "document_id": "d",
        "effective_from": None,
        "effective_to": "2023-01-01",
        "status": "in_force",
    }
    unknown = {
        "relation_type": "repeals",
        "target": {"record_type": "document_version", "record_id": "dv:1"},
    }
    dated = {**unknown, "effective_from": "2022-01-01"}
    for edges in ((unknown, dated), (dated, unknown), (unknown,), ()):
        assert assess(version, {"jurisdiction": "VN"}, request, edges)[0] == Eligibility.INELIGIBLE
    clause_edge = {**dated, "target": {"record_type": "provision_version", "record_id": "pv:1"}}
    assert (
        assess(
            {**version, "effective_to": None},
            {"jurisdiction": "VN"},
            request,
            (clause_edge,),
            provision_version_id="pv:1",
        )[0]
        == Eligibility.INELIGIBLE
    )


def test_dated_provision_removal_takes_priority_over_amendment_uncertainty() -> None:
    request = SearchRequest(
        query_id="q", query="sample", snapshot_sha256="a" * 64, review_date=date(2024, 1, 1)
    )
    version = {
        "document_version_id": "dv:1",
        "document_id": "doc:1",
        "effective_from": "2020-01-01",
        "status": "in_force",
    }
    document = {"jurisdiction": "VN"}
    target = {"record_type": "provision_version", "record_id": "pv:1"}
    amendment = {"relation_type": "amends", "target": target, "effective_from": "2023-01-01"}
    repeal = {"relation_type": "repeals", "target": target, "effective_from": "2023-01-01"}
    assert assess(version, document, request, (amendment,), provision_version_id="pv:1")[0] == (
        Eligibility.UNKNOWN
    )
    assert assess(version, document, request, (amendment, repeal), provision_version_id="pv:1")[
        0
    ] == (Eligibility.INELIGIBLE)
    assert assess(version, document, request, (repeal,), provision_version_id="pv:2")[0] == (
        Eligibility.ELIGIBLE
    )
