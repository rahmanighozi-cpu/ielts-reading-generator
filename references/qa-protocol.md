# Quality gates: nothing ships until every gate passes

A test that merely looks convincing has not been checked. Each gate is designed so a failure is visible and a pass is evidence.

## The single source of truth: test.json
Write the whole test to one JSON file (schema below). HTML and PDF are rendered from it by scripts, so the key can never differ between formats, and the validator can check it mechanically.

## Gate 1: structure, grounding, calibration and provenance (deterministic)
`python scripts/validate_test.py test.json` must print `RESULT: PASS`. It checks:
- 3 passages (or 1 for single scope), 13/13/14 questions, numbered 1-40 once; types and options legal; every answer inside the options;
- completion answers inside the word limit and present in the passage; hyphenated words count as one; ONE WORD ONLY is the measured default (a warning appears for longer limits);
- every evidence quote verbatim in the passage (or in the named paragraph); NOT GIVEN carries no quote; questions follow passage order; answer-letter and T/F/NG balance;
- passage length per position, sentence length and spread, readability, long-word share, from `references/calibration.json` (or `--calibration FILE`);
- machine-text tells; thin explanations; stem/evidence content-word overlap (>= 60% warns: paraphrase more deeply);
- provenance: structured sources with tiers; at least two sources per passage and one `primary` or `authoritative`; a claim ledger whose entries are `verified|secondary|unverified`; verified claims must point at a primary/authoritative source; years, figures with units, titled or role-introduced names and institutions that appear in a passage must be covered by a claim.
Fix FAILs by editing test.json, never by weakening the script. Every WARN needs a fix or a one-line justification in the QA log. Never set `meta.selftest` (it relaxes length and provenance gates and is for fixtures only).

## Gate 2: blind solve (independent re-derivation)
Goal: the key is recoverable from the passage and the questions alone. Strength depends on who solves.

| Strength | Method | Label to use in the delivery note |
|---|---|---|
| Strong | `python scripts/make_blind_packet.py test.json blind-packet.md`; a fresh model instance (subagent, or the learner pasting the packet into a new chat, or an API call when a key and network exist) returns answers; save as `blind.json` (JSON, or lines such as `1. TRUE`) | "independent blind solve" |
| Weak | solve the packet yourself in a separate step before re-reading the key | "same-context blind solve, weak independence" |

Then `python scripts/validate_test.py test.json --blind blind.json`. Any mismatch means the item is ambiguous or the key is wrong: rewrite the item, not the blind answer. Offer the packet to the learner in the delivery note when you could only do the weak version.

## Gate 3: adversarial audit (judgment)
For each item ask: what is the best argument for a different answer? Specific traps: FALSE that is really NOT GIVEN; NOT GIVEN that is implied; TRUE that needs outside knowledge; MCQ with two correct readings; a heading that fits two paragraphs; a completion gap with two acceptable passage spans (add the variant or fix the gap); stems lifting passage phrases so the answer is found by keyword alone.

## Gate 4: authenticity and difficulty audit (8 yes/no checks)
1 Passage reads like published prose, not a summary of facts. 2 No machine-text tells. 3 Argumentative or explanatory spine. 4 Paraphrase is structural, not only synonymic. 5 Distractors are plausible. 6 Difficulty rises P1 to P3 as planned. 7 Task mix follows the measured blueprint with at least 5 distinct types. 8 Facts are sourced and ledgered. Any "no" is fixed before delivery.

## Gate 5: output functionality
- HTML: `build_html.py` validates, builds, checks structure and runs `scripts/logic_test.js` (Node only). The logic test covers band conversion for every raw score, scoring, normalisation, choose-N partial credit, submit, timer expiry, results and review rendering. It cannot judge appearance: the learner can open the file with `#selftest` appended to run an in-browser check. Optional DOM test: `scripts/smoke_test_html.js` (needs `npm i jsdom`).
- PDF: build the single file, then rasterise and look at the first question page, a page with a table or matching task, the answer sheet and the stop/band page. Confirm the key and explanations come after the stop page.
- If a check could not run (no Node, no svglib, no browser), say so in the delivery note instead of claiming it passed.

## Delivery QA note (6-10 lines)
Gates passed; warnings kept and why; blind-solve strength used; task mix; difficulty tiers; sources and any secondary-only or unverified facts; checks that could not run; calibration provenance.

# test.json schema (authoritative; runnable example: assets/example-skeleton.json)
```
meta: {title, test_id (slug), target_band, scope: "full"|"single", time_limit_minutes,
       sources: [{passage, title, publisher, year, url, tier: "primary"|"authoritative"|"secondary"}],
       claims:  [{passage, text, source: <index into sources>, status: "verified"|"secondary"|"unverified"}]}
passages[3]: {id, title, intro, paragraphs:[{label:"A"|null, text}], glossary?:[{term,def}], question_groups:[..]}
group common: {id, type, range:[first,last], instruction (\n for lines), key:{"<n>": {answer, paragraph?, quote, nearest?, explanation}}}
tfng|ynng:   items:[{n,text}]                      answer "TRUE"|"FALSE"|"NOT GIVEN" (or YES|NO|NOT GIVEN)
mcq:         items:[{n,text,options:[{l:"A".."D",t}]}]
mcq_multi:   block:{numbers:[n1,n2],choose:2,text,options:[{l,t}x5+]}   key per number = one correct letter
matching:    subtype:"info"|"headings"|"features"|"endings", options:[{l,t}], options_title?, reuse:bool, example?:{text,answer}, items:[{n,text}]
completion:  format:"sentences"|"summary"|"notes"|"table"|"flowchart"|"diagram"|"short_answer", word_limit:{n,number_allowed},
             lines:[str | {h:heading}] | table:{headers,rows} | steps:[..] | svg + diagram_labels:[..],  bank?:[{l,t}] (answers are letters), title?
             gaps are written {{n}} inside the text; answer may be a list of accepted variants (first = canonical)
NOT GIVEN key: {answer:"NOT GIVEN", quote:null, nearest:"<verbatim sentence>", explanation}
Inline markup allowed in text: *italic*, **bold**. Curly quotes are fine; quotes in `quote` are matched after normalisation.
Quote joins: "first part ... second part" (up to three fragments, each verbatim and in order).
```
