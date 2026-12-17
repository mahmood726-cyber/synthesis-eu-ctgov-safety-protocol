# Pilot (ranks 1-150 of the hash order; excluded from the main sample). Accessed 17 December 2026.
No SAE or death numerator was compared between registers.

| Block | Trials | EU results page | Tabular both | Comparable |
|---|---|---|---|---|
| Development (1-60) | 60 | 47 | 35 | 25 |
| Held-out (61-150) | 90 | 70 | 57 | 47 |
| All | 150 | 117 | 92 | 72 |

- Parser A versus parser B, held-out: 0 of 58 EU tabular trials (176 reporting groups) with any disagreement in SAE, denominator, deaths or AE-death fields. Wilson upper 95% limit 6.2%. Frozen parser hashes: parser_frozen_before_heldout.txt.
- AI reading of 12 random held-out trials (39 groups) against the page text: no error. This is not a human check.
- One rule was added after development (drop empty reporting groups), in linkage.py, not the parser.
- Files: dev_report.txt, heldout_report.txt (61-120), heldout2_report.txt (121-150). dev_report.txt was written after that rule was added.
- Linkage: of 117 EU results pages, 84 name the same NCT number, 32 name none, 1 names a different one.
- Comparable trials: time-frame text identical in 41 of 72; deaths comparable in 42 of 72.
