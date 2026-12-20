#!/usr/bin/env python3
"""Write a key-free packet for an INDEPENDENT blind solve.

  python make_blind_packet.py test.json blind-packet.md

The packet holds the passages, task instructions and questions but no answers, evidence or explanations.
Strongest check: paste it into a NEW chat (a fresh model instance with none of the authoring context),
ask for the answers as JSON, save the reply as blind.json and run:
  python validate_test.py test.json --blind blind.json
Weaker fallback: solve it yourself in the authoring conversation and label the result 'same-context'.
"""
import re, sys
from ielts_common import load_test, iter_groups, GAP_RE

def gaps(s): return GAP_RE.sub(lambda m: f"[{m.group(1)}]______", str(s))

def render(t):
    o = ["# Independent solve packet", "",
         "Answer every question using ONLY the passages below. Reply with a single JSON object mapping each question number to its answer, e.g. {\"1\": \"TRUE\", \"14\": \"iii\", \"20\": \"ten thousand\"}.",
         "Rules: follow each task's word limit exactly; copy completion answers from the passage; for 'choose TWO' tasks give each letter under its own number; no explanations.", ""]
    for p in t["passages"]:
        o += [f"## Reading Passage {p['id']}: {p['title']}", ""]
        for par in p["paragraphs"]: o += [(f"**{par['label']}** " if par.get("label") else "") + par["text"], ""]
        for g in p["question_groups"]:
            lo, hi = g["range"]; o += [f"### Questions {lo}-{hi}", "", g["instruction"].replace("\n", "  \n"), ""]
            ty = g["type"]
            if ty in ("tfng", "ynng", "matching"):
                if ty == "matching" and g.get("options"): o += [f"- **{x['l']}** {x['t']}" for x in g["options"]] + [""]
                o += [f"{it['n']}. {it['text']}" for it in g["items"]] + [""]
            elif ty == "mcq":
                for it in g["items"]: o += [f"{it['n']}. {it['text']}"] + [f"   {x['l']}. {x['t']}" for x in it["options"]] + [""]
            elif ty == "mcq_multi":
                b = g["block"]; o += [f"{b['numbers'][0]}-{b['numbers'][-1]}. {b['text']}"] + [f"   {x['l']}. {x['t']}" for x in b["options"]] + [""]
            else:
                if g.get("bank"): o += [f"- **{x['l']}** {x['t']}" for x in g["bank"]] + [""]
                if g.get("title"): o += [f"**{g['title']}**", ""]
                if g.get("table"): o += ["| " + " | ".join(g["table"]["headers"]) + " |", "|" + "---|" * len(g["table"]["headers"])] + ["| " + " | ".join(gaps(c) for c in r) + " |" for r in g["table"]["rows"]] + [""]
                for l in g.get("lines", []): o.append(("**" + l["h"] + "**") if isinstance(l, dict) and "h" in l else "- " + gaps(l if isinstance(l, str) else l["text"]))
                for st in g.get("steps", []): o.append("- " + gaps(st))
                if g.get("diagram_labels"): o += ["(diagram: see labels)"] + ["- " + gaps(x) for x in g["diagram_labels"]]
                o.append("")
    return "\n".join(o)

if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    open(sys.argv[2], "w", encoding="utf-8").write(render(load_test(sys.argv[1]))); print("wrote", sys.argv[2])
