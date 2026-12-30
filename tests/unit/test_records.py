from __future__ import annotations

from pathlib import Path

from tests.unit.snapshot_fixture import make_snapshot

from hybridclausesearch.records import build_records, tokenize
from hybridclausesearch.snapshot import load_snapshot


def test_tokens_and_exact_citation(tmp_path: Path) -> None:
    digest = make_snapshot(tmp_path)
    records = build_records(load_snapshot(tmp_path, expected_sha256=digest, require_ready=False))
    assert tokenize("KHÔNG chuyển nhượng 12/2024") == ("không", "chuyển", "nhượng", "12/2024")
    assert len(records) == 1
    assert records[0].citation.text == "1. Người sử dụng đất có quyền chuyển nhượng."
    assert "luật" in records[0].tokens


def test_parent_context_is_bound_to_document_version(tmp_path: Path) -> None:
    from dataclasses import replace

    digest = make_snapshot(tmp_path)
    snapshot = load_snapshot(tmp_path, expected_sha256=digest, require_ready=False)
    families = dict(snapshot.records)
    logical = families["provisions"][0]
    item = families["provision_versions"][0]
    parent = {**logical, "provision_id": "parent", "label": "Parent"}
    families["provisions"] = ({**logical, "parent_provision_id": "parent"}, parent)
    families["document_versions"] += (
        {**families["document_versions"][0], "document_version_id": "version:other"},
    )
    families["provision_versions"] += (
        {**item, "provision_id": "parent", "provision_version_id": "parent:old", "text": "old"},
        {
            **item,
            "provision_id": "parent",
            "provision_version_id": "parent:new",
            "text": "new",
            "document_version_id": "version:other",
        },
    )
    records = build_records(replace(snapshot, records=families))
    clause = next(
        r for r in records if r.citation.provision_version_id == item["provision_version_id"]
    )
    assert clause.parent_context == "Parent old"
