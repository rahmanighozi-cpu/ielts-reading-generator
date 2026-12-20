# IELTS Academic Reading: format specification (verified)

Verified on 19 Dec 2026 against ielts.org, British Council (takeielts), IDP and Cambridge English pages. Re-verify if more than a year old.

## Hard facts
- 60 minutes, 3 sections (one long text each), 40 questions, 1 mark each, no negative marking.
- Total text length 2,150-2,750 words across the three passages.
- Texts range from descriptive/factual to discursive/analytical; at least one contains detailed logical argument; may include diagrams/graphs; technical terms get a simple glossary definition.
- Questions follow the order of information in the text (the exceptions are matching-type tasks).
- Word limits are enforced: exceeding the limit loses the mark; hyphenated words count as one word; contractions are not tested; spelling must be correct.
- Typical split is 13 / 13 / 14 questions (any order of 13 and 14).
- Official question formats (14): multiple choice, identifying information (T/F/NG), identifying writer's views/claims (Y/N/NG), matching information, matching headings, matching features, matching sentence endings, sentence completion, summary completion, note completion, table completion, flow-chart completion, diagram label completion, short-answer questions.

## Raw score -> band (Academic Reading), ESTIMATE ONLY
39-40 = 9.0 | 37-38 = 8.5 | 35-36 = 8.0 | 33-34 = 7.5 | 30-32 = 7.0 | 27-29 = 6.5 | 23-26 = 6.0 | 19-22 = 5.5 | 15-18 = 5.0 | 13-14 = 4.5 | 10-12 = 4.0 | 8-9 = 3.5 | 6-7 = 3.0 | 4-5 = 2.5.
Official anchors (5=15, 6=23, 7=30, 8=35) are published by IELTS; the fine-grained table comes from IDP regional pages. Official wording: thresholds vary slightly between test versions. Always say "estimate". The table lives in `scripts/ielts_common.py` and is injected into the HTML/PDF: never retype it elsewhere.

## Question-type inventory used by this skill
| JSON type / format | IELTS task | Input in HTML |
|---|---|---|
| tfng | Identifying information | 3 radios |
| ynng | Identifying writer's views/claims | 3 radios |
| mcq | Multiple choice (one answer, A-D) | radios |
| mcq_multi | Multiple choice (choose TWO/THREE from A-E+) | checkboxes, capped |
| matching, subtype info | Matching information (paragraph letters) | dropdown |
| matching, subtype headings | Matching headings (roman numerals, spare headings) | dropdown |
| matching, subtype features | Matching features (people/theories/places) | dropdown |
| matching, subtype endings | Matching sentence endings | dropdown |
| completion, format sentences / summary / notes / table / flowchart / diagram / short_answer | the completion family | text box, or dropdown when a word bank exists |

## Typical mixture (design heuristic, calibrate from the books)
Each passage usually carries 2-4 task groups; across a test 5-8 distinct task types appear; Passage 3 usually includes at least one of Y/N/NG, matching features/sentence endings, or multiple choice on argument. A bank-based summary or a matching-headings task rarely appears on the same passage as matching information.
