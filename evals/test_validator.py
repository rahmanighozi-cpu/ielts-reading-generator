#!/usr/bin/env python3
"""Mutation tests: each mutation must make the validator FAIL (and the clean fixture must PASS).
Run:  python evals/test_validator.py   (from the skill root)"""
import copy, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from validate_test import validate
from ielts_common import iter_groups

base = json.load(open(os.path.join(os.path.dirname(__file__), "fixtures", "selftest-all-types.json"), encoding="utf-8"))
def G(t, gid):
    return next(g for _, _, g in iter_groups(t) if g["id"] == gid)

def m_wrong_quote(t): G(t, "p1g1")["key"]["1"]["quote"] = "Tidal mills were ground in Spain by the tenth century"
def m_answer_not_in_passage(t): G(t, "p1g2")["key"]["6"]["answer"] = "predict"
def m_over_word_limit(t): G(t, "p1g2")["key"]["8"]["answer"] = "stored electrical energy"
def m_bad_tfng_label(t): G(t, "p1g1")["key"]["2"]["answer"] = "YES"
def m_missing_key(t): del G(t, "p1g1")["key"]["4"]
def m_thin_explanation(t): G(t, "p1g1")["key"]["4"]["explanation"] = "Because the text says so."
def m_ng_with_quote(t): G(t, "p1g1")["key"]["3"]["quote"] = "a local family who refused to sell the building"
def m_order_violation(t):
    g = G(t, "p1g2"); k = g["key"]
    k["6"], k["9"] = k["9"], k["6"]            # swap evidence so Q6 evidence is after Q7-8
def m_dup_question_number(t): G(t, "p1g3")["items"][0]["n"] = 9
def m_mcq_bad_letter(t): G(t, "p2g3")["key"]["19"]["answer"] = "E"
def m_multi_duplicate(t): G(t, "p2g2")["key"]["18"]["answer"] = "B"
def m_heading_reuse(t): G(t, "p2g1")["key"]["15"]["answer"] = "i"
def m_paragraph_label_gap(t): t["passages"][0]["paragraphs"][2]["label"] = "X"
def m_info_wrong_paragraph(t): G(t, "p1g3")["key"]["11"]["paragraph"] = "B"
def m_placeholder(t): t["passages"][0]["paragraphs"][0]["text"] += " TODO add more."
def m_gap_missing(t): G(t, "p3g4")["lines"][0] = "What kind of studies provide most of the evidence so far?"
def m_wrong_count(t): t["passages"][2]["question_groups"].pop()

MUT = [v for k, v in globals().items() if k.startswith("m_")]
# provenance mutations act on the real fixture and must raise WARN/FAIL (checked after the main loop)
ok = True
clean = validate(copy.deepcopy(base))
print(f"clean fixture: {'PASS' if not clean.fail else 'FAIL ' + str(clean.fail)}")
ok &= not clean.fail
for m in MUT:
    t = copy.deepcopy(base)
    try: m(t); r = validate(t)
    except Exception as e:
        print(f"[ERROR] {m.__name__}: validator crashed: {e!r}"); ok = False; continue
    caught = bool(r.fail)
    print(f"[{'caught' if caught else 'MISSED'}] {m.__name__}: {r.fail[0] if r.fail else '-'}")
    ok &= caught

# blind-solve comparison
blind = {}
for _, _, g in iter_groups(base):
    for n, e in g["key"].items():
        a = e["answer"]; blind[n] = a[0] if isinstance(a, list) else a
r = validate(copy.deepcopy(base), blind); print(f"blind==key: {'PASS' if not r.fail else r.fail}"); ok &= not r.fail
blind["2"] = "TRUE"; blind["14"] = "ii"
r = validate(copy.deepcopy(base), blind); caught = len([f for f in r.fail if "blind" in f]) == 2
print(f"blind mismatches caught: {caught}"); ok &= caught
# real-length, non-selftest fixture must pass the strict gates with zero warnings
real = json.load(open(os.path.join(os.path.dirname(__file__), "fixtures", "real-single-passage.json"), encoding="utf-8"))
rb = json.load(open(os.path.join(os.path.dirname(__file__), "fixtures", "real-single-passage.blind.json"), encoding="utf-8"))
r = validate(real, rb); print(f"real fixture strict + blind: {'PASS' if not r.fail and not r.warn else r.fail + r.warn}"); ok &= (not r.fail and not r.warn)
short = copy.deepcopy(real); short["passages"][0]["paragraphs"] = short["passages"][0]["paragraphs"][:4]
r = validate(short); print(f"truncated passage rejected by length/grounding gate: {bool(r.fail)}"); ok &= bool(r.fail)
def has(r, word): return any(word in x for x in r.fail + r.warn)
def prov(name, fn, word):
    global ok
    t = copy.deepcopy(real); fn(t); r = validate(t); good = has(r, word)
    print(f"[{'caught' if good else 'MISSED'}] {name}"); ok &= good
prov("p_unverified_claim", lambda t: t["meta"]["claims"][3].update(status="unverified"), "UNVERIFIED")
prov("p_secondary_only_sources", lambda t: [x.update(tier="secondary") for x in t["meta"]["sources"]], "no primary/authoritative")
prov("p_claim_removed", lambda t: t["meta"]["claims"].pop(3), "not covered by meta.claims")
prov("p_string_sources", lambda t: t["meta"].update(sources=["a", "b"]), "plain strings")
prov("p_bad_status", lambda t: t["meta"]["claims"][0].update(status="maybe"), "status must be")
prov("p_stem_copied", lambda t: t["passages"][0]["question_groups"][0]["items"][1].update(text="The German philologist Albert Rehm concluded around 1905 that it was an astronomical calculator."), "paraphrase more deeply")
prov("p_verified_points_to_secondary", lambda t: t["meta"]["sources"][0].update(tier="secondary"), "not a primary/authoritative")
sys.exit(0 if ok else 1)
