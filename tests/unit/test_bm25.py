from __future__ import annotations

from datetime import date
from pathlib import Path

from tests.unit.snapshot_fixture import make_snapshot

from hybridclausesearch.bm25 import BM25Index
from hybridclausesearch.contracts import SearchRequest
from hybridclausesearch.snapshot import load_snapshot


def test_ranked_retrieval_and_zero_hits(tmp_path: Path) -> None:
    digest = make_snapshot(tmp_path)
    index = BM25Index(load_snapshot(tmp_path, expected_sha256=digest, require_ready=False))
    request = SearchRequest(
        query_id="q",
        query="chuyển nhượng đất",
        snapshot_sha256=digest,
        review_date=date(2024, 1, 1),
    )
    hits = index.search(request)
    assert [(h.rank, h.provision_version_id) for h in hits] == [(1, "pv:test")]
    assert hits[0].citation.text == "1. Người sử dụng đất có quyền chuyển nhượng."
    assert index.search(request.model_copy(update={"query": "xyzabsent"})) == ()
    assert index.search(request.model_copy(update={"review_date": date(2019, 1, 1)})) == ()


def test_tied_ranks_use_version_id_and_unknown_stays_explicit(tmp_path: Path) -> None:
    from dataclasses import replace

    from hybridclausesearch.contracts import Eligibility
    from hybridclausesearch.records import build_records

    digest = make_snapshot(tmp_path)
    snapshot = load_snapshot(tmp_path, expected_sha256=digest, require_ready=False)
    records = build_records(snapshot)
    a = replace(
        records[0], citation=records[0].citation.model_copy(update={"provision_version_id": "pv:a"})
    )
    z = replace(
        records[0], citation=records[0].citation.model_copy(update={"provision_version_id": "pv:z"})
    )
    request = SearchRequest(
        query_id="q", query="1", snapshot_sha256=digest, review_date=date(2024, 1, 1)
    )
    for order in ((a, z), (z, a)):
        hits = BM25Index(snapshot, order).search(request)
        assert [h.provision_version_id for h in hits] == ["pv:a", "pv:z"]
        assert hits[0].score == hits[1].score
    families = dict(snapshot.records)
    families["document_versions"] = ({**families["document_versions"][0], "status": "unknown"},)
    index = BM25Index(replace(snapshot, records=families))
    assert index.search(request)[0].eligibility == Eligibility.UNKNOWN
    assert index.search(request.model_copy(update={"include_unknown": False})) == ()
