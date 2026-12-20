#!/usr/bin/env python3
"""Build the self-contained computer-based exam page from a validated test.json.

  python build_html.py test.json out.html

Refuses to build when the validator reports a FAIL. The answer key is embedded in the page
(needed for instant marking) but is never displayed until the test is submitted.
"""
import json, os, re, shutil, subprocess, sys
from html import escape
from ielts_common import load_test, BAND_TABLE
from validate_test import validate

def post_checks(path):
    """Structural checks in pure Python, then the zero-dependency behaviour test when Node exists."""
    h = open(path, encoding="utf-8").read(); problems = []
    for ph in ("__DATA__", "__TITLE__", "__SEARCH__"):
        if ph in h: problems.append(f"template placeholder {ph} was not replaced")
    m = re.search(r'<script id="test-data"[^>]*>(.*?)</script>', h, re.S)
    try: json.loads(m.group(1))
    except Exception as e: problems.append(f"embedded test data is not valid JSON: {e}")
    for i in ("topbar", "stage", "navbar", "toast", "modal", "notepad"):
        if f'id="{i}"' not in h: problems.append(f"missing #{i}")
    if problems: print("HTML structural check FAILED:", *problems, sep="\n  - "); sys.exit(1)
    node = shutil.which("node")
    if not node: print("Node not found: behaviour test skipped (say so in the delivery note)."); return
    r = subprocess.run([node, os.path.join(os.path.dirname(os.path.abspath(__file__)), "logic_test.js"), path], capture_output=True, text=True, timeout=180)
    print("logic test:", (r.stdout.strip().splitlines() or ["no output"])[-1])
    if r.returncode: print(r.stdout, r.stderr); sys.exit(1)

def build(test_path, out_path):
    t = load_test(test_path)
    R = validate(t)
    if R.fail:
        print("Refusing to build: validator FAIL"); [print("  -", m) for m in R.fail]; sys.exit(1)
    meta = t["meta"]
    payload = dict(t); payload["band_table"] = [[lo, b] for lo, b in BAND_TABLE]
    data = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    topics = ", ".join(p["title"] for p in t["passages"])
    search = (f"Interactive IELTS Academic Reading practice test with {len(t['passages'])} passage(s) and timed computer-based layout: "
              f"{topics}. Answer questions, get instant marking, an estimated band score and explanations with evidence from the text.")
    tpl = open(os.path.join(os.path.dirname(__file__), "..", "assets", "exam-template.html"), encoding="utf-8").read()
    html = (tpl.replace("__TITLE__", escape(meta["title"])).replace("__SEARCH__", escape(search[:590], quote=True)).replace("__DATA__", data))
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    open(out_path, "w", encoding="utf-8").write(html)
    print(f"Built {out_path} ({len(html)//1024} KB); validator warnings: {len(R.warn)}")
    post_checks(out_path)

if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    build(sys.argv[1], sys.argv[2])
