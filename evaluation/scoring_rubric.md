# Scoring rubric

These rules were fixed before the first scored API call. `score_runs.py` applies them in code, and no AI model takes part in scoring. The scoring function receives only a list of findings. It does not know which model wrote them.

- **Detection.** A finding earns credit for a planned change only when it states the right before and after evidence for that change. The patterns sit in `manifest.json` under `match`. The change type and page numbers do not affect detection.
- **One to one.** Each finding can earn credit for one change at most, and each change can be credited once.
- **Duplicates.** A second finding that matches a change already credited counts as a duplicate, not as an error.
- **Side effects.** A finding that only describes a true knock-on effect of a planned change, such as a total that no longer adds up, is listed apart. It is neither a detection nor an error.
- **Unsupported findings.** Anything left over counts as a false positive. The pixel and text audit shows that the two PDFs differ only in the planned places.
- **Missed changes.** A planned change with no credited finding counts as missed.
- **Change type.** For each detected change, the `material` or `cosmetic` label is compared with the manifest.
- **Page reference.** For each detected change, both page numbers must match the manifest. For the removed footnote (M4), the revised page may be empty.
- **Failed responses.** If the stop reason is anything other than `end_turn`, the run is recorded as incomplete and is not repeated without saying so.
