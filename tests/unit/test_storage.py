from __future__ import annotations

from pathlib import Path

import pytest
from tests.unit.snapshot_fixture import make_snapshot

from hybridclausesearch.bm25 import BM25Index
from hybridclausesearch.snapshot import load_snapshot
from hybridclausesearch.storage import load_index, save_index


def test_index_roundtrip_and_staleness(tmp_path: Path) -> None:
    root = tmp_path / "snapshot"
    digest = make_snapshot(root)
    snapshot = load_snapshot(root, expected_sha256=digest, require_ready=False)
    path = tmp_path / "index.json"
    save_index(BM25Index(snapshot), path)
    assert load_index(path, snapshot).records == BM25Index(snapshot).records
    with pytest.raises(ValueError, match="already exists"):
        save_index(BM25Index(snapshot), path)
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("unicode-nfkc-v1", "unicode-nfkc-v2"), encoding="utf-8")
    with pytest.raises(ValueError, match="checksum mismatch"):
        load_index(path, snapshot)


@pytest.mark.parametrize("defect", ["snapshot", "config", "citation"])
def test_rehashed_mismatched_index_is_rejected(tmp_path: Path, defect: str) -> None:
    import hashlib
    import json

    root = tmp_path / "snapshot"
    digest = make_snapshot(root)
    snapshot = load_snapshot(root, expected_sha256=digest, require_ready=False)
    path = tmp_path / "index.json"
    save_index(BM25Index(snapshot), path)
    wrapper = json.loads(path.read_bytes())
    payload = wrapper["payload"]
    if defect == "snapshot":
        payload["snapshot_sha256"] = "0" * 64
    elif defect == "config":
        payload["bm25"]["k1"] = 9
    else:
        payload["records"][0]["citation"]["document_id"] = "missing"
    wrapper["sha256"] = hashlib.sha256(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
    path.write_text(json.dumps(wrapper), encoding="utf-8")
    with pytest.raises(ValueError, match="stale|disagree"):
        load_index(path, snapshot)
