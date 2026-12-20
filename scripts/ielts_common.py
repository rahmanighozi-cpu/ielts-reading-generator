"""Shared helpers for the IELTS Reading generator: schema constants, text
normalisation, band conversion. Single source of truth for validator, HTML and PDF."""
import json, os, re, sys

# Raw score (out of 40) -> Academic Reading band. Anchors verified against IELTS/IDP/British
# Council published tables (5=15, 6=23, 7=30, 8=35; fuller table from IDP regional pages).
# Official sources say exact thresholds vary slightly per test version: always label as ESTIMATE.
BAND_TABLE = [(39, 9.0), (37, 8.5), (35, 8.0), (33, 7.5), (30, 7.0), (27, 6.5), (23, 6.0),
              (19, 5.5), (15, 5.0), (13, 4.5), (10, 4.0), (8, 3.5), (6, 3.0), (4, 2.5)]

def raw_to_band(raw):
    for lo, band in BAND_TABLE:
        if raw >= lo:
            return band
    return None  # below 2.5 -> not estimated

def band_label(raw):
    b = raw_to_band(raw)
    return "below 2.5" if b is None else f"{b:.1f}"

QTYPES = {"tfng", "ynng", "mcq", "mcq_multi", "matching", "completion"}
COMPLETION_FORMATS = {"sentences", "summary", "notes", "table", "flowchart", "diagram", "short_answer"}
ORDERED_STRICT = {"tfng", "ynng", "mcq"}                       # answers must follow passage order
ORDERED_COMPLETION = {"sentences", "summary", "notes", "flowchart", "short_answer"}
GAP_RE = re.compile(r"\{\{\s*(\d+)\s*\}\}")

def load_test(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def norm(s):
    """Whitespace/quote-normalised, lower-cased text for matching quotes and answers."""
    s = (s or "")
    for a, b in (("\u2018", "'"), ("\u2019", "'"), ("\u201c", '"'), ("\u201d", '"'),
                 ("\u2013", "-"), ("\u2014", "-"), ("\u00a0", " ")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip().lower()

def norm_answer(s):
    s = norm(str(s)).replace("-", " ")
    s = re.sub(r"[^\w\s%.]", "", s)
    s = re.sub(r"(?<!\d)\.|\.(?!\d)", "", s)
    return re.sub(r"\s+", " ", s).strip()

NUM_TOKEN = re.compile(r"^[\D]{0,3}[\d][\d.,]*%?$")

def answer_word_count(ans, number_allowed):
    """Hyphenated words count as one (official rule). Returns (words, numbers)."""
    toks = ans.split()
    nums = [t for t in toks if NUM_TOKEN.match(t)] if number_allowed else []
    return len(toks) - len(nums), len(nums)

def word_count(text):
    return len(re.findall(r"\S+", text or ""))

def passage_text(p):
    return " ".join(par["text"] for par in p["paragraphs"])

def iter_groups(test):
    for pi, p in enumerate(test["passages"]):
        for g in p["question_groups"]:
            yield pi, p, g

def group_numbers(g):
    if g["type"] == "mcq_multi":
        return list(g["block"]["numbers"])
    if g["type"] == "completion":
        nums = []
        for blob in completion_blobs(g):
            nums += [int(m) for m in GAP_RE.findall(blob)]
        return nums
    return [it["n"] for it in g["items"]]

def completion_blobs(g):
    out = list(g.get("lines", []))
    out = [l["text"] if isinstance(l, dict) and "text" in l else (l if isinstance(l, str) else "") for l in out]
    if g.get("table"):
        for row in g["table"]["rows"]:
            out += [str(c) for c in row]
    out += [str(s) for s in g.get("steps", [])]
    out += [str(s) for s in g.get("diagram_labels", [])]
    return out

def die(msg):
    print(msg, file=sys.stderr); sys.exit(2)

CAL_DEFAULT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "calibration.json")

def load_calibration(path=None):
    """Machine-readable thresholds measured from reference books (see references/calibration-profile.md).
    Pass a path (e.g. calibration.local.json produced by analyze_books.py) to calibrate to different books."""
    try:
        with open(path or CAL_DEFAULT, encoding="utf-8") as f: return json.load(f)
    except Exception:
        return {}

def load_blind(path):
    """Accepts JSON ({"1": "TRUE", ...}) or plain text lines such as '1. TRUE', '14: iii', '17 B'. Code fences are ignored."""
    raw = open(path, encoding="utf-8").read()
    try:
        d = json.loads(re.sub(r"^```\w*|```$", "", raw.strip(), flags=re.M).strip())
        if isinstance(d, dict): return {str(k): (v if isinstance(v, str) else str(v)) for k, v in d.items()}
    except Exception:
        pass
    out = {}
    for line in raw.splitlines():
        m = re.match(r"^\s*(?:Q|Question\s*)?(\d{1,2})\s*[.:)\-]?\s+(.+?)\s*$", line)
        if m and m.group(1) not in out: out[m.group(1)] = m.group(2).strip().strip("*`\"'")
    return out
