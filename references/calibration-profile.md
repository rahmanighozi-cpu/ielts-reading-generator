# Calibration profile (MEASURED from Cambridge IELTS 19, 20 and 21 PDFs supplied by the skill author)

**Provenance.** These figures were measured on 19 Dec 2026 and are NOT derived from the current user's copies. The machine-readable form is `calibration.json`. To re-measure on other copies run `python scripts/analyze_books.py BOOK.pdf ... --out DIR` and pass `DIR/calibration.local.json` to `validate_test.py --calibration`, or replace `calibration.json`. The delivery note must state this provenance in one clause.

Measured on 19 Dec 2026 with `scripts/profile_text.py` logic plus a structure parser. Aggregate numbers and abstract patterns only: no book text is stored here. Treat as a calibration for style, length and task mix, never as content to reproduce.

## Sample and limits (read first)
- Located 36 Reading passages (3 books x 4 tests x 3). Measured **34**: Cambridge 20 Test 3 Passages 2 and 3 were excluded because their question headings are not machine-detectable in this PDF edition (not examined by eye).
- Text layer present in all three PDFs. Low-text pages were only covers and back covers (checked visually): no Reading content was missed.
- Answer keys parsed for Cambridge 19 and 21 only, and only 27-32 of 40 answers per test were captured, so key distributions below are small-sample indications, not frequencies. Cambridge 20 keys use a different layout and were not parsed.
- Word counts include the passage title and any glossary line (about +1-4%); the stated IELTS spec (2,150-2,750 words total) is lower than what this method measures (2,521-3,016 per test, median 2,760). Both are reported; the validator now warns above 2,950 and fails above 3,100.
- Task types were classified by instruction keywords. No "matching headings" task was detected in the 34 passages (this classifier may miss it; treat as "rare in these three books", not "never").
- Syllable/FK figures come from this project's own heuristic; compare only with the validator's output.

## Passage metrics (min / median / max)
| | P1 (n=12) | P2 (n=11) | P3 (n=11) |
|---|---|---|---|
| words | 761 / 899 / 981 | 776 / 922 / 1013 | 836 / 963 / 1053 |
| mean sentence (words) | 17.3 / 21.5 / 26.4 | 18.8 / 20.5 / 29.6 | 18.2 / 23.8 / 31.5 |
| sd of sentence length | 7.9 / 11.0 / 13.9 | 9.0 / 12.2 / 15.8 | 6.9 / 12.5 / 17.6 |
| FK grade (heuristic) | 9.9 / 12.8 / 15.0 | 10.3 / 12.4 / 15.6 | 9.8 / 13.1 / 17.9 |
| words of 9+ letters | 8.2% / 12.3% / 15.5% | 9.0% / 13.3% / 15.7% | 10.2% / 13.8% / 22.1% |
| type-token ratio | 0.40 / 0.46 / 0.50 | 0.42 / 0.49 / 0.52 | 0.42 / 0.47 / 0.51 |
Total per full test (11 tests): 2,521 / 2,760 / 3,016 words. Each passage carries 13 / 13 / 14 questions in every sampled test.
Difficulty rises only mildly in text metrics from P1 to P3 (about +0.3 FK, +2 words per sentence); most of the rise is in task type and inference demand.

## Task structure
Groups per passage: P1 2 (range 2-3), P2 3 (2-4), P3 3 (3-4). Distinct task types per full test: 5-8 (median 7).
- **P1** (12 sampled): True/False/Not Given in 12 of 12 and note completion in 11 of 12; usual pair = notes + T/F/NG (10 of 12); others: table + T/F/NG, flow-chart + notes + T/F/NG. T/F/NG groups hold 5-8 items (median 6); notes 3-8 (median 7).
- **P2** (11): matching information 9, multiple choice choose-TWO 7, summary completion 6 (+1 with word bank), matching features 5, sentence completion 3, one each of T/F/NG, notes, Y/N/NG, single MCQ. Matching information groups hold 3-6 items; features 4-6.
- **P3** (11): single-answer multiple choice 11 of 11 (usually 4 items, sometimes two MCQ groups), Y/N/NG 10 of 11 (4-6 items), summary completion 5 text-based + 3 with word bank (3-6 items; banks have 6 gaps in this sample), sentence endings 3 (4-5 items), one passage with matching information + features + summary. Typical P3 triples: MCQ + summary + Y/N/NG (6 of 11), MCQ + endings + Y/N/NG (3 of 11).
- Word limits stated in completion tasks: ONE WORD ONLY in 22 of 25 groups, ONE WORD AND/OR A NUMBER 2, NO MORE THAN TWO WORDS 1. **Default to ONE WORD ONLY.**
- Indicative key mixes (small partial sample): T/F/NG 8 TRUE, 4 FALSE, 9 NOT GIVEN (n=21); Y/N/NG 13 YES, 14 NO, 15 NOT GIVEN (n=42); single MCQ letters A10, B7, C9, D8 (n=34). Do not over-fit: aim for no label above ~45% in any group and all three labels present.

## Rules derived (apply when planning)
1. Passages 750-1,050 words; P1 shortest and most concrete, P3 longest and most argumentative; mean sentence about 20-24 words with a wide spread (sd 9-14).
2. Default blueprint, varying within it: P1 = T/F/NG (5-7) + note completion (6-8, ONE WORD ONLY); P2 = matching information (4-6) + one of {choose-TWO MCQ, summary, features, sentences}; P3 = MCQ (4) + Y/N/NG (4-6) + one of {summary with or without word bank, sentence endings}. Matching headings, table and flow-chart appear rarely; include one only deliberately.
3. Completion answers are single words unless the stem needs a number.
4. Paragraph letters A-G appear when matching information or features need them; many P1 and P3 texts are unlettered.
