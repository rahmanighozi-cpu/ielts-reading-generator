# Delivering the test

All commands run from the skill folder (`<skill>` below). Work in `/home/claude/work/`, deliver from `/mnt/user-data/outputs/`.

## HTML (interactive computer-based simulation)
```
python <skill>/scripts/build_html.py work/test.json /mnt/user-data/outputs/<test_id>.html
   # validates, builds, runs structural checks, then scripts/logic_test.js (Node only, no npm, no network)
# optional DOM-level test, needs network for jsdom:
#   cd /tmp && mkdir -p jt && cd jt && npm init -y >/dev/null && npm i jsdom --silent
#   NODE_PATH=/tmp/jt/node_modules node <skill>/scripts/smoke_test_html.js /mnt/user-data/outputs/<test_id>.html
# in the learner's own browser: open the file with #selftest appended to the address
```
The page is one self-contained file: no network, no external fonts, works offline and when published. Experience (modelled on the reference simulation the user supplied: interaction conventions only, no code, text, logo or branding copied): a guidance screen where the learner picks a mode and must click **Start** (the clock never runs before that); then a split view with the passage on the left ("PART n" heading, instruction line) and the questions on the right, draggable divider, header with the countdown shown as "N minutes remaining" (seconds in the last minute, click to hide), Notepad, text-size and full-screen buttons, a "Saved" indicator and a green Submit button; select passage text for Highlight / Note, click a highlight to remove it; matching tasks use pill dropdowns beside each stem; bottom bar with one pill per part (the active part expands into numbered circles, the others show "0 of 13 questions"); floating previous/next buttons and a Flag button; mobile tabs for Passage/Questions; confirm-before-submit dialog; autosave and resume (guarded browser storage); auto-submit with a "Time is up" notice. Results lead with the estimated IELTS band (indicative for a single part), then raw score /N, correct/incorrect/unanswered, distance to Band 8.0, accuracy by part and by question type (weakest first), and a review mode listing every question with the learner's answer, the correct answer, the verbatim evidence (highlighted in the passage on click) and the explanation.
Deliver with `present_files`. If an Artifact publishing tool is available and the user wants a link, also publish the same file; do not edit its logic for publishing (it already satisfies the hosting rules). Tell the learner the answer key is inside the file but not displayed until submission.
Band estimates appear only for a full 40-question attempt.

## PDF (paper practice, ONE file)
```
pip install svglib --break-system-packages -q     # only needed when a diagram task exists
python <skill>/scripts/build_pdf.py work/test.json /mnt/user-data/outputs/   # writes /mnt/user-data/outputs/<test_id>.pdf
```
Produces ONE file, `<test_id>.pdf`, in this order: cover and instructions; each passage followed by its questions; the answer sheet; a stop page (spoiler warning, raw-score and band boxes, score-to-band table); the answer key; the explanations with verbatim evidence per question. Because the key is inside, tell the learner to stop at the stop page and mark afterwards. Do not write any answer, hint or explanation in the chat message.
Check by rasterising: `pdftoppm -r 70 -png -f N -l N file.pdf /tmp/x` then view the first question page, a table/matching page, the answer sheet and the stop/band page. If a diagram shows a placeholder box, svglib is missing.

## Look and feel (fixed by the user's brief)
**HTML.** Light only: never add a dark mode or theme switch. The design concept is an exam instrument: two sheets (passage, questions) on a quiet cool-grey desk. Type: serif for the passage (Charter, Iowan Old Style, Palatino, Georgia stack), humanist sans for questions and controls, tabular numerals for numbers. One accent (marine blue) reserved for interaction; green and brick only mean correct and incorrect; amber only means flagged. Controls are square-cornered (3-4 px); question numbers are plain numerals, not badges; gap fields are underlined like printed answer lines; the band scale on the result screen shows the band, the raw score at which each band starts, and a Band 8.0 marker.
Avoid the templated look: no gradients or glass, no stack of identical rounded cards with soft shadows, no pill-shaped everything, no emoji or decorative icon sets, no uppercase tracked eyebrow labels, no middle-dot meta strings, no arrow glyphs on buttons, no big-number hero card, no cream-and-terracotta palette. Copy is plain and sentence case.
**PDF.** Compact but airy A4: 18 mm side margins, Caladea and Carlito (DejaVu fallback), passage and its questions flow on the same page, each passage starts a new page, group headings are kept with their first items, a stop page precedes the key, the key is a four-column table, explanations run in two columns.

## Both
Build both from the same test.json.

## Delivery message (HTML or PDF)
3-6 lines: what was built; passage titles and topics; task types per passage; difficulty plan; how to use (timer, review); QA note (see qa-protocol.md); calibration status (provisional until the books are analysed).
