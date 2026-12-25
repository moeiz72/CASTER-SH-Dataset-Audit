# Reproduction instructions

## 1. Environment

The Phase E14B recomputation recorded Python 3.12.16, numpy 2.3.5, pandas 2.2.3 and scikit-learn 1.8.0. This is the environment used for aggregate checking and final local phases; the earlier Colab runtimes may differ. The pinned requirements are a recommended reproduction environment, not a claim every historical notebook was run under it. Open each notebook in a CPU Google Colab runtime and execute in cell order. Set explicit local input paths in the configuration cells or use the upload prompts. Some original notebooks use network access on Colab. Downloads may fail; use the official repository and manual upload when documented.

## 2. Original sources

| Dataset | Source | Version/fingerprint guidance |
|---|---|---|
| CASAS scripted cognitive-related errors | https://doi.org/10.5281/zenodo.15716889 | cognitive_errors.zip; published MD5 7460f9c19fcaf3b76438022f1038cc43 |
| Orange4Home | https://github.com/JCumin/jcumin.github.io (orange4home.zip) | SHA-256 e37c1d78b6623358196f618355c73685e63794da5f340029f4eaac980a7a10a9 |
| CaptainCook4D | https://github.com/CaptainCook4D/annotations | full annotation repository ZIP; SHA-256 bea38be14dc07fbd77f837efc07ca254d277eda0426ad810a877595637042ebe; current main may differ |
| Original KTA | https://doi.org/10.18453/rosdok_id00002605 | original annotations; E11C recovers selected EAF/TXT inputs, not full video |
| Revised KTA | https://github.com/DataScienceLab-HGW/Benchmark_KTA_Rostock | repository ZIP SHA-256 bae4e457d368d18572c8493d5ea7756126aee0445234eec54671a6cbcbb20011 |

These are the original workflow source identifiers, not newly downloaded or license-verified sources. Verify agreement with source fingerprints before comparing numbers. For prior archive fingerprints see `provenance/input_archive_sha256.csv`.

## 3. Run order and dependencies

### CASAS

1. Historical raw/semantic audit: 23A, 23B, 23C, and 23D (23A and 23D recovered for rc2). The executed 23D archive includes the annotation alignment tables and normalized events. Retain privately.
2. 23E consumes the 23D result archive for activity-constrained linkage.
3. E5 code-aware correction (see original script and its source requirements). E5B notebook uses the original CASAS ZIP; execute with PARTIAL_SCHEMA=False and again with True. Preserve both outputs and the original combined E5B archive format (primary/ and sensitivity/).
4. Phase24C uses the original CASAS dataset to create participant-disjoint splits and row-order features. Retain its predictions and split manifest privately.
5. E14C consumes Phase23D, Phase23E, E5 preliminary, E5B combined, and Phase24C archive files. Run the E14C notebook or its Python script from a directory containing those archives. All thresholds and predictions are fixed; resampling is over participants. Results E14C supersede E4/E6 uncertainty estimates.

The original 23A/23D notebooks are now included. The current release supports aggregate validation but does not ship their outputs or patient-/event-level data. Their full raw-source rerun has not been performed in rc2.

### Orange4Home

Run E3A structural audit, E3B state episode reconstruction, E3C pseudoreplication audit. E3C reads the E3B archive. Cooktop pulses are clustered by cooking activity; no validated omission prediction model was fitted. Review the source file checksum and E3B archive checksum before reproducing.

### CaptainCook4D

Run E8A (fixed, full annotation archive), E8B graph audit, E8C causal risk-set benchmark, E8D history/context audit, then E14B horizon-consistent validation thresholds. E8D and E14B require the exact E8C archive; E14B optionally compares its regenerated tests against the old E8D archive. The archive fingerprint is recorded in provenance and checked by the notebook. Do not silently bypass a mismatching checksum. Repackaging a ZIP may change bytes; if regenerated outputs differ, document the changes and validate the member contents, schema and numeric results before an alternate rerun. The published aggregates use E14B, not E9's original any-warning threshold replay.

### KTA

E11A is the initial structural audit; E11C recovers original KTA annotation files. Run `python scripts/KTA_E12_semantic_temporal_audit.py <private E11C result ZIP> <output directory>` (see script for details). E14A notebook is the complete revised KTA audit of all four feature/label nested archives, replacing E11A's incomplete feature inspection. Do not publish any original annotation byte copies. The E12 primary milestones are researcher-defined, retrospective, not verified safety deadlines.

## 4. Reproduce selected published statistics

Run the aggregate verifier without source data. It checks counts, FPR/recall, bootstrap interval values, the single-detection overlap count, and KTA/Orange4Home summary quantities using the bundled derived statistics. It does not independently regenerate bootstrap samples without original held-out predictions, examine raw signals, or verify clinical omission labels.

The exact archived intermediate datasets and original data are excluded from this release candidate. The author can provide a separately reviewed route to access intermediate results when necessary. For historical consolidation scripts E4/E6/E9/E13, consult each script's original arguments; the legacy outputs must not be taken as the final manuscript values.
