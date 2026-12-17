# Protocol: do posted serious adverse event and death counts agree between the EU Clinical Trials Register and ClinicalTrials.gov?

AI-written, 17 December 2026. Written after a pilot on trials excluded from the main sample. **No serious adverse event or death count had been compared between the two registers, in the pilot or elsewhere, when this was written.** Status: frozen by hash (PROTOCOL.sha256); not yet externally timestamped.

## 1. Question
For trials that post results on both registers, do the posted numbers of participants with a serious adverse event (SAE), and of deaths, agree when trial, completion date, analysis stage and group denominators match?

This study does not ask, and will not say, which register is right.

## 2. Data sources and permissions (read 17 December 2026)
- **ClinicalTrials.gov**, API v2 (data timestamp 2026-12-17T10:00:07). Terms: free to all requesters; publications must name ClinicalTrials.gov as source, keep data current, show the date the data were processed and state any modification. The site's robots.txt disallows `/api/` to web crawlers; we use the API as the documented programmatic interface, not as a crawler.
- **EU Clinical Trials Register**, public results pages. Legal notice: name the source as "EU Clinical Trials Register" and show the date of access; e-mail addresses must not be used for promotion. Copyright follows the European Medicines Agency notice: reproduction allowed with acknowledgement. No prohibition of automated retrieval was found in the legal notice or About page; the site has no robots.txt.
- **Access rules.** One request at a time; at least 4 s apart (EU) and 1.5 s (ClinicalTrials.gov); generic client name; stop on HTTP 403 or 429. Contact sections are discarded in memory; no names or e-mail addresses are stored.

## 3. Sampling frame and sample
- **Frame** (`data/frame.csv`): ClinicalTrials.gov studies with posted results and exactly one well-formed EudraCT number among their identifiers: 9,219 of 81,514.
- Pairs whose EudraCT number appears on more than one record are removed: 9,125 remain.
- Order: SHA-256 of `T5-2026-12-17|NCT number`. **Ranks 1-150 are the pilot and are excluded.** The main sample is taken from rank 151 onward in order, until 300 comparable trials are reached or 1,200 trials have been fetched.

## 4. Comparable trial (applied in this order; every exclusion is counted and reported)
1. No EU results page.
2. No tabular EU safety data (for example, attached report only).
3. No tabular ClinicalTrials.gov safety data.
4. EU page carries a notice that posted values are placeholders.
5. EU page names a different NCT number (an absent number is allowed).
6. EU analysis stage not "Final", or ClinicalTrials.gov status not completed or terminated.
7. EU "global end of trial" and ClinicalTrials.gov completion date differ by more than 31 days, or one is missing (month-only dates are read as the 15th).
8. Different number of reporting groups, after removing empty groups and one aggregate ("total") group.
9. Different multiset of group denominators (participants exposed or at risk).

Rules 8 and 9 use no group names, so no arm matching is needed for the primary analysis.

## 5. Estimands
- **Primary.** Among comparable trials, the proportion in which the total number of participants with at least one SAE, summed over reporting groups, differs between registers (any difference of one or more). Wilson 95% interval. The sum is a posted total, not a count of unique people: a crossover participant can appear in two groups on both sides.
- **Decision rule.** "Differences are common" if the lower limit exceeds 10%; "rare" if the upper limit is below 5%; otherwise "intermediate or uncertain".
- **Why these thresholds.** The same sponsor reports the same trial, completion date and denominators, so the expected difference is near zero apart from definitions. A reviewer who extracts from one register would get a different number from the other in more than one trial in ten at the upper threshold; 5% is the conventional tolerance. These are judgements, fixed before any comparison.
- **Change from the shortlist.** The shortlist's primary mixed deaths and SAEs with thresholds of 20% and 10%. SAE is now primary because many older ClinicalTrials.gov records post no all-cause deaths (pilot: deaths comparable in 42 of 72 comparable trials).

## 6. Secondary analyses (descriptive, no decision rule)
- All-cause deaths, where every group posts them on both sides with equal denominators.
- SAE or deaths differing, in the same subset.
- Group-level (denominator, SAE count) pairs differing.
- Primary proportion split by whether the two reporting time-frame descriptions are textually identical (after removing case and punctuation).
- Size of difference: absolute, and as a share of the larger count; how often each register has the larger number (no judgement of correctness).
- The exclusion flow itself, including the share of final, date-matched trials with different group structure or denominators.

## 7. Legitimate differences and how they are handled
| Source of legitimate difference | Handling |
|---|---|
| Interim versus final data | Rules 6 and 7 |
| Different analysis population | Rules 8 and 9 |
| Arms pooled or split | Rules 8 and 9 |
| Different safety reporting window | Cannot be fully removed; reported by time-frame text |
| All-cause deaths recorded over a longer window than adverse events | Deaths are secondary only |
| Different frequency threshold | Affects non-serious events only, which are not studied |
| Later correction of one record | Current version of each record on the access date; stated as a limit |

A remaining difference means "the two posted numbers differ", not "one is wrong".

## 8. Validity checks
- A second parser, written separately in the same project (`code/eu_parse_b.py`), re-reads group SAE counts and denominators for every comparable trial; disagreements are listed and resolved by reading the page, then reported.
- **Human check (under 1.5 h, non-clinician).** `code/human_check.py` draws up to 30 differing and 10 agreeing trials. The checker opens both pages, adds the SAE participants on each and records whether they differ, without seeing the program's numbers. Any disagreement is examined; a program error is fixed, the fix is logged as a deviation and the whole analysis re-run. If more than 3 of the 30 flagged differences are program or matching errors, the primary proportion is not reported as a finding.

## 9. Sample size
300 comparable trials give a 95% interval half-width of at most 5.7 points (at 50%), about 3.4 points at 10%. "Rare" requires 7 or fewer differing trials of 300. The pilot yield was 72 comparable of 150 (48%), so about 625 trials will need fetching.

## 10. Limits known in advance
- Sponsors may submit one file to both registers, so agreement partly measures copying, not accuracy.
- Only trials with tabular results on both sides and matching structure are compared; the estimate does not describe the excluded trials, where disagreement may be greater.
- The frame needs a EudraCT number on the ClinicalTrials.gov record; trials not cross-linked there are missed, and CTIS records are not covered.
- Equal denominators are required, so differences in the number analysed appear only in the flow, not in the primary estimate.
- One access date; records change.
- About 60 pages were fetched in an earlier scouting check of field formats. Those trials were not recorded and some may fall in the main sample; no values were compared then.

## 11. Reporting
Same title whatever the result. STROBE items for a cross-sectional study. Source and access dates for both registers. No statement that either register is wrong, and no sponsor or trial is named as at fault.

## 12. Run
`python code/analyse.py` (checks PROTOCOL.sha256, fetches, writes `results/`), then `python code/human_check.py`. Tests: `python -m pytest tests`.
