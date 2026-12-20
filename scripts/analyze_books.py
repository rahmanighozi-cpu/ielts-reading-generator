#!/usr/bin/env python3
"""Measure Cambridge IELTS Academic books and write a calibration the validator can use.

  python analyze_books.py BOOK1.pdf [BOOK2.pdf ...] --out DIR

Writes DIR/calibration.local.json (same schema as references/calibration.json; pass it to
validate_test.py --calibration) and DIR/calibration-profile.local.md (human-readable tables).
It prints and stores AGGREGATE NUMBERS ONLY: no passage or question text is saved or echoed.
Needs `pdftotext` (poppler). Works on text-layer PDFs; pages without text are reported, never guessed.
"""
import argparse, collections, datetime, json, math, os, re, statistics, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from validate_test import sentences, syllables
from profile_text import MARK

PASS_RE = re.compile(r"READING\s+PASSAGE\s*(\d)")
QH = re.compile(r"^[ \t]*Questions?[ \t]+(\d{1,2})[ \t]*(?:[\u2013\-\u2014]|and|to)[ \t]*(\d{1,2})(?![^\n]*which are based)|^[ \t]*Question[ \t]+(\d{1,2})\b(?![^\n]*which are based)", re.M)
FOOT = re.compile(r"^\s*(\d{1,3}|Test\s*\d+|READING|Reading|Cambridge\s+IELTS.*|IELTS\s*\d+.*|\d+\s+Test\s*\d+|Test\s*\d+\s+\d+)\s*$")
RANGE = {1: (1, 13), 2: (14, 26), 3: (27, 40)}

def classify(t):
    s = re.sub(r"\s+", " ", t.lower())
    if "true if the statement agrees" in s or ("true" in s and "false" in s and "not given" in s and "information" in s): return "tfng"
    if "yes if the statement agrees" in s or ("yes" in s and "no" in s and "not given" in s and "views" in s): return "ynng"
    if "list of headings" in s: return "headings"
    if "which paragraph contains" in s or "which section contains" in s: return "info"
    if "sentence endings" in s or "with the correct ending" in s: return "endings"
    if re.search(r"choose (two|three|four) letters", s): return "mcq_multi"
    if "choose the correct letter" in s: return "mcq"
    if "flow-chart" in s or "flow chart" in s or "flowchart" in s: return "flowchart"
    if "label the diagram" in s or "label the plan" in s or "label the map" in s: return "diagram"
    if "complete the summary" in s: return "summary_bank" if ("list of words" in s or "from the box" in s or "list below" in s) else "summary"
    if "complete the notes" in s: return "notes"
    if "complete the table" in s: return "table"
    if "complete the sentences" in s or "complete each sentence with" in s: return "sentences"
    if "answer the questions below" in s: return "short_answer"
    if "match each" in s and ("list of" in s or "following" in s): return "features"
    return "completion_other" if "complete the" in s else "unclassified"

def word_limit(t):
    s = re.sub(r"\s+", " ", t.upper())
    m = re.search(r"(NO MORE THAN (?:ONE|TWO|THREE) WORDS?(?: AND/OR A NUMBER)?|ONE WORD ONLY(?: AND/OR A NUMBER)?|ONE WORD AND/OR A NUMBER|TWO WORDS AND/OR (?:A )?NUMBERS?)", s)
    return m.group(1) if m else None

def pstats(text):
    words = text.split(); w = re.findall(r"[A-Za-z][A-Za-z'-]*", text); ss = sentences(re.sub(r"\s+", " ", text)); sl = [len(x.split()) for x in ss] or [0]
    fk = 0.39 * statistics.mean(sl) + 11.8 * sum(syllables(x) for x in w) / max(len(w), 1) - 15.59
    return dict(words=len(words), msl=statistics.mean(sl), sdsl=statistics.pstdev(sl), fk=fk, longw=sum(len(x) >= 9 for x in w) / max(len(w), 1),
                ttr=len({x.lower() for x in w}) / max(len(w), 1), marked=sum(bool(MARK.search(x)) for x in ss) / max(len(ss), 1))

def extract_pages(pdf):
    t = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout
    pages = t.split("\f")
    return pages[:-1] if pages and not pages[-1].strip() else pages

def analyse_book(name, pages):
    starts = [(i + 1, int(m.group(1))) for i, p in enumerate(pages) if (m := PASS_RE.search(p))]
    out, notes, test = [], [], 0
    for idx, (pno, num) in enumerate(starts):
        if num == 1: test += 1
        nxt = starts[idx + 1][0] if idx + 1 < len(starts) else None
        last = min((nxt - 1) if nxt and nxt > pno else pno + 6, pno + 7)
        full = "\n".join(pages[pno - 1:last]); m0 = PASS_RE.search(full); body = m0.end() if m0 else 0
        qm = QH.search(full, body)
        rec = dict(book=name, test=test, pos=num, ok=True, why=[])
        if not qm: rec["ok"] = False; rec["why"].append("no question heading found at line start")
        raw = full[body:(qm.start() if qm else len(full))]
        lines = [l for l in raw.splitlines() if not FOOT.match(l) and "should spend about" not in l]
        st = pstats(re.sub(r"\s+", " ", "\n".join(l for l in lines if not re.fullmatch(r"\s*[A-I]\s*", l))))
        rec.update(st)
        if not (500 <= st["words"] <= 1400): rec["ok"] = False; rec["why"].append(f"implausible length {st['words']}")
        groups = []; seen = set()
        qtxt = full[(qm.start() if qm else 0):]; heads = list(QH.finditer(qtxt))
        lo, hi = RANGE.get(num, (1, 40))
        for i, h in enumerate(heads):
            a = int(h.group(1) or h.group(3)); b = int(h.group(2) or a)
            if b < a or a < lo or b > hi or (a, b) in seen: continue
            seen.add((a, b)); seg = qtxt[h.end():(heads[i + 1].start() if i + 1 < len(heads) else len(qtxt))][:1800]
            groups.append(dict(a=a, b=b, n=b - a + 1, type=classify(seg), limit=word_limit(seg)))
        rec["groups"] = groups; rec["nq"] = sum(g["n"] for g in groups)
        if rec["nq"] < 12: rec["ok"] = False; rec["why"].append(f"only {rec['nq']} questions detected, so the first question group was missed and the passage text may include questions")
        rec["struct_ok"] = rec["ok"] and 12 <= rec["nq"] <= 15
        if not rec["ok"] or not rec["struct_ok"]: notes.append(f"{name} test {test} passage {num}: " + ("; ".join(rec["why"]) or f"{rec['nq']} questions detected"))
        out.append(rec)
    return out, notes, len(starts)

def mm(v): v = sorted(v); return [round(v[0], 3), round(statistics.median(v), 3), round(v[-1], 3)]
def fl(x, step): return int(math.floor(x / step) * step)
def ce(x, step): return int(math.ceil(x / step) * step)

def summarise(recs):
    good = [r for r in recs if r["ok"]]; sg = [r for r in recs if r["struct_ok"]]
    S = {"n_passages_found": len(recs), "n_passages_measured": len(good), "n_structure_measured": len(sg)}
    tests = collections.defaultdict(list)
    for r in good: tests[(r["book"], r["test"])].append(r["words"])
    totals = [sum(v) for v in tests.values() if len(v) == 3]; S["total_words_per_full_test"] = mm(totals) if totals else None
    for pos in (1, 2, 3):
        s = [r for r in good if r["pos"] == pos]
        if s: S[f"P{pos}"] = {k: mm([r[k] for r in s]) for k in ("words", "msl", "sdsl", "fk", "longw", "ttr", "marked")} | {"n": len(s)}
    for pos in (1, 2, 3):
        s = [r for r in sg if r["pos"] == pos]
        S[f"types_P{pos}"] = dict(collections.Counter(g["type"] for r in s for g in r["groups"]).most_common()); S[f"n_structure_P{pos}"] = len(s)
        S[f"groups_per_passage_P{pos}"] = mm([len(r["groups"]) for r in s]) if s else None
    sizes = collections.defaultdict(list)
    for r in sg:
        for g in r["groups"]: sizes[g["type"]].append(g["n"])
    S["group_sizes"] = {k: [min(v), statistics.median(v), max(v), len(v)] for k, v in sizes.items()}
    S["word_limits"] = dict(collections.Counter(g["limit"] for r in sg for g in r["groups"] if g["limit"]).most_common())
    return S, tests

def calibration(S, totals_by_test, inputs):
    cal = {"provenance": f"Measured {datetime.date.today().isoformat()} by scripts/analyze_books.py from: {', '.join(inputs)}. "
                         f"{S['n_passages_measured']} passages measured, {S['n_structure_measured']} used for task structure. Aggregate numbers only.",
           "passage_words_warn": {}, "n_passages_measured": S["n_passages_measured"]}
    allw = []
    for pos in (1, 2, 3):
        k = f"P{pos}"
        if k in S: lo, _, hi = S[k]["words"]; cal["passage_words_warn"][str(pos)] = [fl(lo * .98, 10), ce(hi * 1.02, 10)]; allw += [lo, hi]
    if allw: cal["passage_words_fail"] = [fl(min(allw) * .85, 50), ce(max(allw) * 1.1, 50)]
    if S.get("total_words_per_full_test"):
        lo, _, hi = S["total_words_per_full_test"]; cal["total_words_warn"] = [fl(lo * .95, 50), ce(hi, 50)]; cal["total_words_fail"] = [2150, ce(hi * 1.03, 50)]
    ps = [S[f"P{p}"] for p in (1, 2, 3) if f"P{p}" in S]
    if ps:
        cal["mean_sentence"] = [math.floor(min(p["msl"][0] for p in ps) - .5), math.ceil(max(p["msl"][2] for p in ps) + 1)]
        cal["sd_sentence_min"] = round(min(p["sdsl"][0] for p in ps) * .95, 1)
        cal["fk"] = [math.floor(min(p["fk"][0] for p in ps)), math.ceil(max(p["fk"][2] for p in ps))]
        cal["long_word_ratio"] = [round(min(p["longw"][0] for p in ps) * .9, 2), round(max(p["longw"][2] for p in ps) * 1.08, 2)]
    lim = S.get("word_limits", {}); tot = sum(lim.values()) or 1
    cal["one_word_limit_share"] = round(sum(v for k, v in lim.items() if k.startswith("ONE WORD")) / tot, 2)
    return cal

def markdown(S, cal, notes, inputs):
    L = ["# Calibration profile (measured, local)", "", f"Sources: {', '.join(inputs)}. {cal['provenance']}", "",
         "Aggregate measurements only; no text from the books is stored. Syllable and FK figures use this project's heuristic.", "", "## Exclusions and limits"]
    L += [f"- {n}" for n in notes] or ["- none"]
    L += ["- Task types are classified from instruction keywords; unclassified or rare types may be missed.", "", "## Passage metrics (min / median / max)",
          "| | " + " | ".join(f"P{p} (n={S[f'P{p}']['n']})" for p in (1, 2, 3) if f"P{p}" in S) + " |", "|---|" + "---|" * sum(f"P{p}" in S for p in (1, 2, 3))]
    for k, label in (("words", "words"), ("msl", "mean sentence"), ("sdsl", "sd sentence"), ("fk", "FK grade"), ("longw", "9+ letter share"), ("ttr", "type-token")):
        L.append(f"| {label} | " + " | ".join(" / ".join(str(x) for x in S[f"P{p}"][k]) for p in (1, 2, 3) if f"P{p}" in S) + " |")
    L += ["", f"Total words per full test: {S.get('total_words_per_full_test')}", "", "## Task structure"]
    for p in (1, 2, 3): L.append(f"- P{p} (n={S[f'n_structure_P{p}']}): groups per passage {S[f'groups_per_passage_P{p}']}; types {S[f'types_P{p}']}")
    L += [f"- Group sizes [min, median, max, count]: {S['group_sizes']}", f"- Word limits: {S['word_limits']}", "", "## Thresholds written to calibration.local.json", "```", json.dumps(cal, indent=1), "```"]
    return "\n".join(L)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("pdfs", nargs="+"); ap.add_argument("--out", default="."); a = ap.parse_args()
    recs, notes, inputs = [], [], []
    for pdf in a.pdfs:
        name = os.path.splitext(os.path.basename(pdf))[0][:40]; pages = extract_pages(pdf); inputs.append(os.path.basename(pdf))
        empty = [i + 1 for i, p in enumerate(pages) if len(p.strip()) < 300]
        if not pages or len(empty) > 0.5 * len(pages): notes.append(f"{name}: text layer missing on {len(empty)} of {len(pages)} pages; OCR needed, not measured"); continue
        if empty: notes.append(f"{name}: {len(empty)} page(s) with little text (covers/blank/scans): pages {empty[:20]}; view them as images before trusting the sample")
        r, n, found = analyse_book(name, pages); recs += r; notes += n
        if found == 0: notes.append(f"{name}: no 'READING PASSAGE n' markers found; edition layout not recognised")
    if not [r for r in recs if r["ok"]]: sys.exit("No passage could be measured. " + "; ".join(notes))
    S, tests = summarise(recs); cal = calibration(S, tests, inputs)
    os.makedirs(a.out, exist_ok=True)
    json.dump(cal, open(os.path.join(a.out, "calibration.local.json"), "w"), indent=1); open(os.path.join(a.out, "calibration-profile.local.md"), "w", encoding="utf-8").write(markdown(S, cal, notes, inputs))
    json.dump(S, open(os.path.join(a.out, "calibration-summary.local.json"), "w"), indent=1)
    print(json.dumps({k: S[k] for k in ("n_passages_found", "n_passages_measured", "n_structure_measured", "total_words_per_full_test", "P1", "P2", "P3") if k in S}, indent=1))
    print("notes:", *notes, sep="\n  "); print("wrote calibration.local.json, calibration-profile.local.md, calibration-summary.local.json to", a.out)

if __name__ == "__main__":
    main()
