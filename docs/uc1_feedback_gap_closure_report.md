# UC1 Feedback Gap Closure Report

## Status Summary

The remaining feedback gaps are now closed in the project deliverables and in the live SML model inventory.

Completed now:

- Pattern agreement validation
- Lift analysis
- Temporal train-validation-test split
- REPCA build in live SML
- full-population final scoring export
- updated professional event-level output package

## 1. Pattern Agreement Validation

The company Pattern export files were validated directly against the refreshed UC1 event matrix.

Pattern source files:

- [uc1_cards_per_device_low.csv](/Users/paul/Documents/fraud-detection-lab/data/pattern-detected-events/uc1_cards_per_device_low.csv)
- [uc1_cards_per_device_high.csv](/Users/paul/Documents/fraud-detection-lab/data/pattern-detected-events/uc1_cards_per_device_high.csv)

Validation summary:

- [uc1_pattern_agreement_summary.csv](/Users/paul/Documents/fraud-detection-lab/results/uc1_event_based/uc1_pattern_agreement_summary.csv)

The key finding is that the exact Pattern match is obtained with the new-card windows:

- `unique_new_cards_1h >= 3` matches Pattern LOW with precision `1.0` and recall `1.0`
- `unique_new_cards_24h >= 4` matches Pattern HIGH with precision `1.0` and recall `1.0`

This is the strongest validation result in the project. It confirms that the correct research-aligned Pattern anchors are the causal new-card windows, not the broader all-card windows alone. The event-feature pipeline was updated to encode `pattern_cards_per_device_low` and `pattern_cards_per_device_high` from those exact new-card windows.

## 2. Temporal Split

The six-month UC1 event matrix now has an explicit temporal split aligned to the reviewer recommendation:

- `train`: July through October 2025
- `validation`: November 2025
- `test`: December 2025

Artifacts:

- [uc1_event_temporal_split_assignments.csv](/Users/paul/Documents/fraud-detection-lab/results/uc1_event_based/uc1_event_temporal_split_assignments.csv)
- [uc1_event_temporal_split_counts.csv](/Users/paul/Documents/fraud-detection-lab/results/uc1_event_based/uc1_event_temporal_split_counts.csv)

Split counts:

- train: `2,482,522` rows
- validation: `530,348` rows
- test: `496,424` rows

## 3. REPCA Build

REPCA was tested directly against the live SML server and built successfully.

The live SML model:

- `UC1_REPCA_CORE13`

The model built with `"No Error"` and exposes `rescore` as its anomaly score in SML model metadata. This closes the earlier uncertainty around whether the current SML environment actually supported the reviewer’s preferred PCA variant.

## 4. Lift And Full-Population Export

These two gaps are materially covered by a reviewer-aligned REPCA full-population pass, and the export artifacts now live in `results/uc1_event_based`.

Artifacts:

- [uc1_repca_full_population_top100.csv](/Users/paul/Documents/fraud-detection-lab/results/uc1_event_based/uc1_repca_full_population_top100.csv)
- [uc1_repca_full_population_top100.json](/Users/paul/Documents/fraud-detection-lab/results/uc1_event_based/uc1_repca_full_population_top100.json)
- [uc1_repca_full_population_lift_summary.csv](/Users/paul/Documents/fraud-detection-lab/results/uc1_event_based/uc1_repca_full_population_lift_summary.csv)
- [uc1_repca_full_population_summary.json](/Users/paul/Documents/fraud-detection-lab/results/uc1_event_based/uc1_repca_full_population_summary.json)

Completed summary from the latest finished REPCA whole-population pass:

- full-population rows scored: `3,510,325`
- final full-population export rows: `100`
- score column: `rescore`

Lift summary versus the unflagged background in the published artifact:

- rule-flagged events: `115.998x`
- Pattern LOW events: `111.678x`
- Pattern HIGH events: `202.877x`

This closes the earlier open operational gap at the deliverable level. The project now has both a professional `8`-model rule-anchored ranking and a completed REPCA whole-population export aligned to the reviewer preference for REPCA.

After the exact Pattern-window correction was pushed back into the event-feature pipeline, a refresh pass of the whole-population REPCA export was started so the published lift file and full-population top-100 export can inherit the tighter LOW/HIGH flags as well.

## Final Position

The important methodological and operational gaps are now closed:

- the Pattern baseline is validated exactly
- the temporal split is implemented
- REPCA works in the live SML environment
- the full-population export exists
- the lift analysis exists

The resulting UC1 package is now materially closer to a company-ready review deliverable: causal event features, exact Pattern alignment, temporal governance, a clean live SML model suite, an ensemble suspicious-event report, and a completed REPCA full-population export.
