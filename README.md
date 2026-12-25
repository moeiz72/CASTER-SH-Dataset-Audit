# CASTER-SH: comparative ground-truth audit of public activity datasets

**Research title:** Can Public Activity Datasets Support Early Prediction of Forgotten Household Tasks? A Comparative Ground-Truth Audit

**Author:** Moeiz Miraoui, Arab Open University, Riyadh, Saudi Arabia

**Status:** v1.0.0 — prepared for versioned release and author approval. DOI pending.

This package supports a release-level audit of CASAS, Orange4Home, CaptainCook4D, and two Rostock KTA releases. It distinguishes device noncompletion, operational procedural omission, cognitive forgetting, and safety-deadline prediction. The recovered marker and graph references are proxies, not independently verified cognitive forgetting onsets. The CASAS benchmark is contemporaneous error-marker classification; the CaptainCook4D benchmark is exploratory oracle-action proxy prediction.

## Contents

- `notebooks/`: 19 recovered research notebooks, grouped by dataset; cell outputs are cleared. Code and configuration are preserved.
- `scripts/`: original audit and consolidation scripts, plus a new aggregate verification script.
- `results/`: selected aggregate output tables from the executed analyses; the current results are E14A (KTA), E14B (CaptainCook4D), E14C (CASAS).
- `manuscript_tables/`: machine-readable evidence used for Tables 4, 6 and 7; full precision, not rounded publication typography.
- `provenance/`: original archive and source file hashes and the provenance of copied output tables.
- `docs/REPRODUCE.md`: input sources, run order, local intermediate requirements, and known gaps.
- `docs/RELEASE_CHECKLIST.md`: public-release and DOI steps.

## Quick verification (no original data needed)

From the repository root:

```bash
python scripts/verify_published_aggregates.py
```

This tests arithmetic and consistency of the bundled aggregate evidence. It is not a rerun of the full machine-learning or raw-data pipeline. See `docs/REPRODUCE.md` for the original notebook workflows.

## Dataset access and privacy

No original dataset archives, EAF files, videos, sensor streams, raw timelines, row-level predictions or episode/participant-level result files are included. Obtain the source datasets from their original providers under their applicable conditions. Keep intermediate output archives private until redistribution terms and privacy have been reviewed. Published aggregate data are limited to the statistics needed to support the manuscript.

## Reproducibility limitations

The two early CASAS notebooks (23A and 23D) were recovered from distinct original saved Library records in rc2. Their intermediate outputs remain private. This version includes all previously identified notebooks, supports aggregate verification and documents the original execution workflows; a clean end-to-end rerun from raw files is not yet verified. Some notebooks require byte-identical archived intermediate ZIPs; reproducibility of regeneration across runtime versions or ZIP creation dates is not assumed. We have retained their strict original checksum checks. The E9 and E13 scripts and historical eligibility matrix are legacy context only, not sources of final CaptainCook4D or revised KTA performance claims.

## Rights and permission

The author has chosen an all-rights-reserved policy for original author-owned materials. Permission for reuse, modification, or redistribution may be requested from the corresponding author. See [LICENSE](LICENSE). Public access for scholarly inspection is intended after author review; it is not an open-source grant. Applicable law and platform terms remain unaffected. Third-party materials retain their original terms.

Repository: https://github.com/moeiz72/CASTER-SH-Dataset-Audit. The version-specific DOI remains pending. Before publishing the versioned release or deposit, confirm ownership and third-party redistribution conditions. Deposit manually on Zenodo using the custom rights notice in the [release checklist](docs/RELEASE_CHECKLIST.md); do not accept the default CC BY license or enable an unverified automated deposition.
