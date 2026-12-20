# Installation Guide

This guide covers three ways to use the skill: in Claude (web or desktop), in Claude Code, and as plain command-line scripts without Claude. Menu names in apps change from time to time; if a label below does not match what you see, check the current Claude Help Center.

## 1. What you need

| Requirement | Needed for | Notes |
|---|---|---|
| A Claude plan that supports skills, with **code execution and file creation** enabled | running the scripts and creating files | In Claude: Settings, Capabilities |
| Python 3.9+ | validator, builders, analyser | usually present in Claude's sandbox |
| `reportlab` | PDF output | `pip install reportlab` |
| `svglib` (optional) | diagram tasks in the PDF | without it a placeholder box is drawn |
| `pdfplumber` (optional) | `profile_text.py --pdf` only | |
| `poppler-utils` (optional) | `analyze_books.py`, PDF page checks (`pdftotext`, `pdftoppm`) | |
| Node.js 16+ (optional) | `logic_test.js` behaviour test | no npm packages required |
| Fonts Caladea and Carlito (optional) | PDF typography | DejaVu is the fallback |
| Search access (optional but important) | checking facts for passages | without it the skill avoids precise attributions |

Install the Python packages in one go: `pip install -r requirements.txt`.

## 2. Install in Claude (web or desktop app)

1. Download `ielts-reading-generator.zip`. The zip must contain the folder `ielts-reading-generator/` with `SKILL.md` directly inside it; do not unzip and re-zip the inner files.
2. Open the **Plugins** page in Claude (claude.ai/plugins; in the sidebar, or under Explore in the new-look beta).
3. Choose **Add**, then **Upload plugin**. This option also accepts skill ZIP files. Select the zip.
4. Find the skill under **Your plugins** (Skills filter) and make sure it is **enabled**. On Team and Enterprise plans an owner may have to allow uploads: Organization settings, Library or Policy, "Plugins and skills".
5. Make sure **Code execution and file creation** is on (Settings, Capabilities). The skill builds files with scripts.
6. Start a chat and either type `/` and pick the skill, or just ask: "Make me an IELTS Reading practice test."

The first thing the skill does is ask whether you want an interactive HTML exam or a PDF.

## 3. Install in Claude Code

Copy the skill folder into a skills directory; Claude Code discovers it from the `SKILL.md` inside.

```bash
# personal (all projects)
mkdir -p ~/.claude/skills
unzip ielts-reading-generator.zip -d ~/.claude/skills/

# or for one project
mkdir -p .claude/skills
unzip ielts-reading-generator.zip -d .claude/skills/
```

Restart Claude Code (or start a new session), then ask for an IELTS reading test. Install the Python requirements in the environment Claude Code uses: `pip install -r ~/.claude/skills/ielts-reading-generator/requirements.txt`.

## 4. Use the scripts without Claude

```bash
unzip ielts-reading-generator.zip && cd ielts-reading-generator
pip install -r requirements.txt
python scripts/validate_test.py assets/example-skeleton.json      # selftest fixture: expect warnings, no FAIL
python scripts/build_html.py evals/fixtures/real-single-passage.json demo.html
python scripts/build_pdf.py  evals/fixtures/real-single-passage.json out/
```

Write your own tests as `test.json` following the schema in `references/qa-protocol.md`.

## 5. Verify the installation

Run these from the skill folder; all should succeed.

```bash
python evals/test_validator.py            # fixtures pass, all 17 mutations are caught, blind solve works
python scripts/build_html.py evals/fixtures/real-single-passage.json /tmp/demo.html
                                          # prints "logic test: N passed, 0 failed" when Node is installed
python scripts/build_pdf.py evals/fixtures/real-single-passage.json /tmp/out
```

Then open `/tmp/demo.html`: you should see a Start screen. Add `#selftest` to the address and reload; a bar at the top should report that the self-check passed.

Inside Claude, a good smoke test is: "Make a single IELTS reading passage as a PDF." Expect one question (format already given, so none), a validated build and one PDF with a stop/band page.

## 6. Calibrate to your own books (optional)

The shipped thresholds were measured on Cambridge IELTS 19-21 copies supplied by the skill author. To measure your copies:

```bash
python scripts/analyze_books.py "Cambridge IELTS 19.pdf" "Cambridge IELTS 20.pdf" --out calib/
python scripts/validate_test.py my-test.json --calibration calib/calibration.local.json
```

To make it permanent, replace `references/calibration.json` with `calib/calibration.local.json`. The analyser stores aggregate numbers only. PDFs must have a text layer; scanned books need OCR first.

## 7. Updating and removing

- **Update**: upload the new zip over the old one (Claude), or replace the folder (Claude Code).
- **Remove**: Plugins page, three-dot menu on the skill, Remove (Claude); delete the folder (Claude Code).
- Your test attempts are stored only in your own browser (localStorage) by the HTML exam; clearing site data removes them.

## 8. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Skill does not appear after upload | zip has the files at its root or a nested extra folder | zip the folder `ielts-reading-generator/` itself so `SKILL.md` is one level down |
| Skill is listed but never triggers | it is disabled, or blocked by organization policy | enable it; ask an owner to allow "Plugins and skills" |
| "ModuleNotFoundError: reportlab" | Python package missing | `pip install reportlab` (add `--break-system-packages` inside Claude's sandbox) |
| Diagram appears as a grey placeholder in the PDF | `svglib` missing | `pip install svglib` |
| `build_html.py` says "Node not found: behaviour test skipped" | Node.js not installed | install Node 16+ or accept that the logic test was skipped (the skill must say so) |
| `analyze_books.py` reports "text layer missing" | scanned PDF | run OCR first; the analyser never guesses |
| Validator prints many WARN lines on a new test | provenance or length gates | fix or justify each; they are not noise |
| Passage fails the length gate | long-form generation ran short | extend with substance (examples, complications), not filler |
| Network is off in the sandbox | restricted environment | everything in the build path works offline; only fact research and `npm i jsdom` need network |
| PDF text looks different from the samples | Caladea/Carlito not installed | install them or accept the DejaVu fallback |

## 9. Privacy

The skill itself sends nothing anywhere. The HTML exam is one local file with no network requests; it keeps your answers and notes in browser storage on your device only.
