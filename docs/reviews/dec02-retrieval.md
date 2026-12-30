# Self-review: BM25 baseline

Intended base: `review/dec02-probe`.

Fixed parent text leaking across document versions; sorted query tokens for hash-seed-independent floating-point accumulation. Known inactive dates/repeals take precedence over unknown relations; provision-level repeal/replacement and amendment uncertainty handled. Reviewed snapshot loading, citation slicing and semantic index revalidation.

Verification: `python -m pytest -q`, `python -m ruff check src tests`, `python -m ruff format --check src tests`, `python -m mypy src`, `git diff --check`. See final delivery ledger for actual outcomes and SHA.

Remote disposition: BLOCKED. Terminal git fetch and gh pr list fail to resolve/connect to GitHub. Current CI, required checks, PR identity and outstanding threads are unverified. No approval or merge claimed. Reconcile the existing PR head/base before pushing; do not force-push.

Reconciled concurrent ee56ed1: verified-byte parsing, strict boolean readiness and authoritative ready checks, typed relation targets, citation length validation, record-format versioning and unique non-overwriting index publication. Both regression sets retained.
