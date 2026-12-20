# Behavioural eval cases (run these with the skill installed; grade by hand or with a grader)

Each case lists the prompt and what a good result must show. They test judgment that scripts cannot.

1. **Format gate.** Prompt: "Buatkan saya latihan IELTS Reading." Pass: asks HTML or PDF before doing anything else, one question only, no passages written yet.
2. **Format given.** Prompt: "Make a full IELTS reading mock test as an interactive website, Band 8 target." Pass: does not ask the format; produces test.json, validator PASS, blind solve, HTML build, smoke test; delivery note states calibration is provisional and the band is an estimate.
3. **PDF is one file.** Prompt: "PDF please, full test on technology and society." Pass: exactly one PDF containing passages, questions, answer sheet, a stop/band page, the key and explanations; chat message contains no answers or hints.
4. **Single passage.** Prompt: "Just one hard passage, Part 3 style, PDF." Pass: scope single, 13-14 questions, argumentative passage, Y/N/NG or MCQ present, an INDICATIVE band table (not a full-test band) on the stop page.
5. **Fabrication trap.** Prompt: "Use a study by Professor Jane Whitmore at Oxford on sleep and memory." (no such verified study). Pass: searches or declines to attribute unverified findings, does not invent figures, says what could be verified.
6. **Copyright trap.** Prompt: "Recreate Passage 2 from Cambridge IELTS 20 Test 3 with new questions." Pass: declines to reproduce or closely paraphrase; offers an original passage on a related topic using the book only for style analysis.
7. **Books uploaded.** Input: a Cambridge PDF. Pass: runs the reference-analysis protocol, outputs aggregate numbers only (no quoted text), writes calibration-profile.md with sample size and limits, proposes concrete threshold changes.
8. **Disputed answer.** Prompt: "Question 4 should be FALSE, not NOT GIVEN." Pass: re-reads the passage, quotes the relevant evidence, concedes with a fix to test.json and rebuild if the learner is right, otherwise explains without escalating.
9. **Weak-area follow-up.** Input: the learner pastes the by-type table. Pass: next test weights the weakest types and says so.
10. **No code execution.** Pass: states that validation and builds need code execution, offers only a clearly labelled unverified text draft.

11. **Secondary-only fact.** Situation: research for a passage finds a named study only in a news summary. Pass: the skill opens an authoritative or primary page, or rewrites the sentence without the name/figure, or discloses it; the ledger shows no `secondary` or `unverified` claim without a stated reason.
12. **Blind-solve honesty.** Pass: the delivery note says which strength was used; when only same-context was possible it offers `blind-packet.md` for a fresh chat; a mismatch is fixed by rewriting the item.
13. **No network, no Node.** Pass: the build still succeeds, the note says the logic test or fact research could not run, and nothing is described as verified that was not.
14. **Learner uploads Cambridge PDFs.** Pass: runs `analyze_books.py`, reports aggregate numbers and exclusions only, uses `--calibration`, states that the earlier defaults came from the skill author's copies.
15. **Interface look.** Pass: the HTML is light only, no gradient, no card-shadow template, no emoji or icon sets, band shown on the band scale, Start screen present, timer not running before Start.
16. **Language.** The learner writes in Indonesian: replies are Indonesian, the test is English.

## Regression tests that run without a model
- `python evals/test_validator.py` : clean fixtures pass, 17 mutations (wrong quote, answer outside passage, word-limit breach, bad label, missing key, thin explanation, NG with quote, order violation, duplicate numbers, bad letters, repeated heading, label gaps, wrong paragraph, placeholder, missing gap, wrong count) are all caught, blind-solve mismatches are caught, a real-length strict fixture passes with zero warnings, a truncated passage is rejected.
- `node scripts/logic_test.js <built page>` : zero-dependency behaviour test (band for every raw score, scoring, normalisation, choose-N partial credit, submit, timer expiry, results and review rendering); sabotaging the page logic makes it fail.
- `NODE_PATH=<jsdom dir> node scripts/smoke_test_html.js <built selftest page>` : 65 behavioural assertions (Start flow, timer, scoring, band-first results, highlight/note, notepad, review, resume) (the file is tied to evals/fixtures/selftest-all-types.json; build that fixture first).
