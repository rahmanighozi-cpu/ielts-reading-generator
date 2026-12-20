# IELTS Academic Reading Test Generator

A Claude skill that writes **complete, original IELTS Academic Reading practice tests** and delivers them either as an **interactive computer-based exam (HTML)** or as **one print-ready PDF**. It is built around one idea: a test is only useful if its passages are credible, its answer key is provably grounded in the text, and its score means something. So every step that can be checked by a program *is* checked by a program.

> One request produces one full test: **3 reading passages, 40 questions (13 / 13 / 14), 60 minutes**, an answer key with evidence, and a result reported as an **estimated IELTS band**.

This project is a practice aid. It is not an official IELTS product and is not affiliated with IELTS, IDP, the British Council or Cambridge University Press & Assessment. Band scores are estimates.

---

## Highlights

- **Cambridge-like passages.** Length, sentence profile and readability were measured on Cambridge IELTS 19, 20 and 21 (34 of 36 passages measurable) and are enforced by a validator.
- **Cambridge-like task mix.** Default blueprint: Passage 1 = True/False/Not Given + note completion; Passage 2 = matching information + one more task; Passage 3 = multiple choice + Yes/No/Not Given + summary or sentence endings; completion answers default to ONE WORD ONLY.
- **Every answer has evidence.** Each question stores a verbatim quote from the passage and an explanation; the validator rejects a quote that is not literally in the passage (or not in the named paragraph).
- **Facts are ledgered.** Every named person, date, figure and study finding must appear in a claim ledger with a source tier and a status. Secondary-only facts raise warnings.
- **Honest QA.** Three strengths of blind-solve independence, a stem/evidence overlap check for paraphrase depth, machine-text detection, and a mutation-tested validator.
- **A real exam interface.** Start screen, 60-minute timer, split passage/questions view, numbered navigator, Notes, highlight and note-on-text, flagging, autosave, instant marking, band-first results and a review mode that highlights the evidence in the passage.
- **One PDF.** Passages, questions, answer sheet, a stop page with a score-to-band table, the key and the explanations, laid out compactly but comfortably.
- **Works offline.** The HTML is a single self-contained file; the build and the logic test need no network.

---

## What you get

| Output | File | Contents |
|---|---|---|
| Interactive exam | `<test_id>.html` | Self-contained page: Start screen, timer, passages, questions, auto-marking, band estimate, review with evidence |
| Printable test | `<test_id>.pdf` | Cover and instructions, each passage followed by its questions, answer sheet, stop page, band conversion, answer key, explanations with evidence |
| Optional | `blind-packet.md` | Key-free packet for an independent blind solve in a fresh chat |
| Optional | `calibration.local.json` | Thresholds re-measured from your own Cambridge PDFs |

### HTML exam interface

- **Start screen**: choose Full test (60 min), one part (20 min) or untimed practice; the clock starts only when you press **Start**.
- **Header**: "N minutes remaining" (switches to seconds in the last minute; click to hide), Notes (a private notepad that is not marked), text size, full screen, **Submit**, and a "Saved" indicator.
- **Reading**: passage on the left (serif text, lettered paragraphs in a gutter), questions on the right, draggable divider, tabs on phones. Select text to **Highlight** or attach a **Note**; click a highlight to remove it.
- **Answering**: radio buttons, choose-N checkboxes (capped), dropdowns for matching, underlined gap fields for completion, tables, flow-charts and diagram labels.
- **Navigation**: one tab per part; the active part expands into numbered squares; unanswered parts show "0 of 13". Flag, Previous and Next sit in the same bar.
- **Safety**: confirm-before-submit dialog, autosave and resume in the browser, auto-submit when time runs out.
- **Result**: the estimated band on a band scale (with the raw score at which each band starts and a Band 8.0 marker), raw score, correct/incorrect/not answered, accuracy by part and by question type (weakest first), distance to Band 8.0.
- **Review**: each question with your answer, the correct answer, the verbatim evidence (click to highlight it in the passage) and the explanation.
- **Self-check**: open the file with `#selftest` at the end of the address to run an in-browser check (answers everything from the key and verifies the score).

A single-part or untimed attempt shows an **indicative** band, clearly labelled, because a real band needs 40 questions.

---

## How a test is built

```
request ──> ask format (HTML or PDF) ──> plan topics, blueprint, difficulty
        ──> research + claim ledger ──> draft 3 passages ──> write items (key-first)
        ──> assemble test.json ──> gates (validator, blind solve, audits) ──> build HTML / PDF ──> deliver
```

`test.json` is the single source of truth. The HTML and PDF are rendered from it by scripts, so the key can never differ between formats and every check runs on one data set.

### Quality gates

| Gate | What it proves | How |
|---|---|---|
| Structure and grounding | 3 passages, 40 numbered questions, legal options, completion answers inside the word limit and present in the passage, every evidence quote verbatim, NOT GIVEN carries no quote, questions follow passage order | `scripts/validate_test.py` (deterministic) |
| Length and style | Per-position passage length, sentence length and spread, readability, long-word share, machine-text tells | validator, thresholds from `references/calibration.json` |
| Paraphrase depth | Stems do not repeat the evidence (warns at >= 60% content-word overlap) | validator |
| Provenance | Source tiers, claim ledger, uncovered names/dates/figures | validator |
| Blind solve | The key is recoverable from the passage and questions alone | `make_blind_packet.py` + `validate_test.py --blind` |
| Adversarial and authenticity audit | No second defensible answer; reads like published prose | checklist in `references/qa-protocol.md` |
| Output works | Page structure, scoring and timer logic, PDF layout | `build_html.py` (runs `logic_test.js`), page rasterising |

### Independence of the blind solve

| Strength | Method |
|---|---|
| Strong | A fresh model instance solves `blind-packet.md` (paste it into a new chat, or use a subagent or API call) and its answers are compared with the key |
| Weak | The authoring conversation solves the packet itself before looking at the key; always labelled "same-context" |

---

## Quick start

After installing (see [INSTALL.md](INSTALL.md)), talk to Claude naturally:

```
Buatkan saya latihan IELTS Reading.                       -> Claude asks: HTML or PDF?
Make a full IELTS Academic Reading mock test as an interactive website, Band 8 target.
PDF please, full test, topics: linguistics, urban history, ecology.
One hard Part 3 style passage, PDF.
Analyse my Cambridge IELTS 19-21 PDFs and calibrate the generator to them.
Here are my results by question type: <paste>. Make the next test target my weak spots.
```

### Using the scripts directly (no Claude needed)

```bash
pip install -r requirements.txt
python scripts/validate_test.py my-test.json                    # gates
python scripts/validate_test.py my-test.json --blind blind.json # + compare an independent solve
python scripts/make_blind_packet.py my-test.json blind-packet.md
python scripts/build_html.py my-test.json out/my-test.html      # validates, builds, runs the logic test
python scripts/build_pdf.py  my-test.json out/                  # writes out/<test_id>.pdf
python scripts/analyze_books.py CambridgeA.pdf CambridgeB.pdf --out calib/
python scripts/validate_test.py my-test.json --calibration calib/calibration.local.json
```

`assets/example-skeleton.json` is a runnable example of the `test.json` schema (a self-test fixture, not a real test). The schema is documented in `references/qa-protocol.md`.

---

## Calibration and provenance

`references/calibration.json` holds the thresholds the validator uses; `references/calibration-profile.md` explains them. They were **measured on 19 December 2026 from Cambridge IELTS 19, 20 and 21 PDFs supplied by the skill author**: they are **not** derived from your copies unless you run `scripts/analyze_books.py` on them.

Measured (min / median / max):

| | P1 | P2 | P3 |
|---|---|---|---|
| words | 761 / 899 / 981 | 776 / 922 / 1013 | 836 / 963 / 1053 |
| mean sentence length | 17.3 / 21.5 / 26.4 | 18.8 / 20.5 / 29.6 | 18.2 / 23.8 / 31.5 |

Limits you should know about: 34 of 36 passages were measurable (Cambridge 20 Test 3 Passages 2 and 3 were not); task types are classified by instruction keywords (matching headings were not detected in this sample, which may mean "rare" rather than "absent"); answer-key distributions were only partly parsed and are indications, not frequencies; word counts include titles and so run above the stated 2,150-2,750 spec; readability uses this project's own heuristic, so compare it only with the validator's output. No book text is stored anywhere in the skill.

---

## Sources and the claim ledger

Passages are built on checked facts. `meta.sources` lists structured sources with a tier (`primary`, `authoritative`, `secondary`); `meta.claims` lists every named person, date, figure and study finding with a status (`verified`, `secondary`, `unverified`). The validator warns when a claim is not verified, when a verified claim points at a secondary source, when a passage has fewer than two sources or no primary/authoritative one, and when it detects a year, a figure with a unit, a titled or role-introduced name or an institution that no claim covers. During development, this process caught a false "first time" claim and a wrong team-leader attribution in the demo passage that a draft written from memory had contained.

---

## Repository layout

```
ielts-reading-generator/
├── SKILL.md                  the skill itself (instructions Claude follows)
├── README.md  INSTALL.md  requirements.txt
├── references/               format spec, passage and question craft, difficulty,
│                             calibration (profile + JSON), QA protocol, output design
├── scripts/                  validator, builders, blind packet, book analyser, tests
├── assets/                   exam-template.html, example-skeleton.json
└── evals/                    behavioural cases, mutation tests, fixtures
```

## Testing

```bash
python evals/test_validator.py                     # 17 mutations must be caught; fixtures must pass
python scripts/build_html.py evals/fixtures/real-single-passage.json /tmp/demo.html   # structure + logic test
node scripts/logic_test.js /tmp/demo.html          # zero-dependency behaviour test (scoring, band, timer, results)
npm i jsdom && node scripts/smoke_test_html.js /tmp/demo.html   # optional DOM-level test (needs network)
```

## Known limitations

- **Visual verification.** The page and PDF were checked structurally and by logic tests, and the PDF was inspected as rendered images; the HTML was not inspected in a real browser by its author (no browser was available in the build sandbox). Use `#selftest` and your own eyes.
- **A full-length 40-question test** has been exercised through the pipeline with fixtures and a real single passage; independent verification of a full test depends on the strong blind-solve option.
- **Band estimates** use published conversion tables; real thresholds vary slightly between test versions.
- **Fact checking** needs a search tool; without one the skill avoids precise attributions and says so.
- **Blind solve in the same conversation** has weak independence; use the packet for the strong version.

## Disclaimer

Practice material only. Not affiliated with, endorsed by or sponsored by IELTS, IDP, the British Council or Cambridge University Press & Assessment. Passages and questions are original; Cambridge books were used only to measure aggregate style and structure, and no book text is stored.
