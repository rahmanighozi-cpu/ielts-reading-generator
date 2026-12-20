#!/usr/bin/env python3
"""Deterministic QA gate for a generated IELTS Academic Reading test (test.json).

Usage:
  python validate_test.py test.json                    # full gate
  python validate_test.py test.json --blind blind.json # also compare an independent solve
  python validate_test.py test.json --json report.json # machine-readable report

Exit code 0 = no FAIL (warnings allowed), 1 = at least one FAIL. Never deliver on exit 1.
Warnings are not optional reading: each needs a fix or a one-line justification in the QA log.
"""
import argparse, json, re, statistics, sys
from collections import Counter
from ielts_common import *

# Calibrated on Cambridge IELTS 19-21 (references/calibration-profile.md): measured per-position ranges, widened ~5%.
LEN_TOTAL_FAIL = (2150, 3100)      # stated spec 2,150-2,750; measured books run 2,521-3,016 with this counting method
LEN_TOTAL_WARN = (2400, 2950)
LEN_PASSAGE_FAIL = (650, 1150)
LEN_PASSAGE_WARN = {1: (750, 1000), 2: (770, 1030), 3: (830, 1070)}   # measured min-max P1 761-981, P2 776-1013, P3 836-1053

AI_TELLS = ["delve", "tapestry", "testament to", "fast-paced world", "important to note",
            "worth noting", "crucial role", "myriad", "navigate the complexities", "ever-evolving",
            "in conclusion", "in summary", "game-changer", "shed light on", "underscores",
            "realm of", "landscape of", "pivotal", "multifaceted", "intricate interplay",
            "not only", "it is no secret", "in the modern era", "stands as a"]
PLACEHOLDER_RE = re.compile(r"\b(TODO|TBD|lorem ipsum|XXX)\b|\[\.\.\.\]|\[insert", re.I)

class Report:
    def __init__(self): self.fail, self.warn, self.info = [], [], []
    def F(self, m): self.fail.append(m)
    def W(self, m): self.warn.append(m)
    def I(self, m): self.info.append(m)

def syllables(w):
    w = re.sub(r"[^a-z]", "", w.lower())
    if not w: return 0
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith("le") and n > 1: n -= 1
    return max(n, 1)

def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])[\"')\u201d\u2019]*\s+(?=[A-Z\u201c\"'\u2018(0-9])", text) if s.strip()]

def find_quote(quote, hay_norm, start=0):
    """Locate quote (segments joined by ... or the ellipsis char) in order. Returns first index or None."""
    segs = [norm(s).strip(" .,;:") for s in re.split(r"\u2026|\.\.\.", quote) if len(norm(s).strip(" .,;:")) >= 3]
    if not segs: return None
    pos, first = start, None
    for s in segs:
        i = hay_norm.find(s, pos)
        if i < 0: return None
        first = i if first is None else first
        pos = i + len(s)
    return first


STOPW = set("the a an of to in on at for and or but with by from as is are was were be been being this that these those it its their his her which who whom whose than then there also not no yes have has had into over under more most such only both each other some any all can could may might would will should does did".split())
def _stem(w):
    for suf in ("ing", "ed", "es", "s", "ly"):
        if w.endswith(suf) and len(w) - len(suf) >= 4: return w[:-len(suf)]
    return w
def content_words(s, drop=frozenset()):
    return {_stem(w) for w in (x.lower() for x in re.findall(r"[A-Za-z]+", s) if x not in drop) if len(w) >= 4 and w not in STOPW}

TIER_OK = {"primary", "authoritative"}
CHECK_YEAR = re.compile(r"\b(1[0-9]{3}|20[0-9]{2})\b")
CHECK_NUM = re.compile(r"\b\d[\d,.]*\s?(?:per cent|percent|%|years|year|fragments|gears|metres|meters|millimetres|millimeters|kilometres|kilometers|kilograms|tonnes|species|people|million|billion)\b")
CHECK_TITLED = re.compile(r"\b(?:Dr|Professor|Prof\.|Sir)\s+(?:[A-Z]\.\s*)*[A-Z][a-z]+(?:\s+(?:de|van|von|der|[A-Z][a-z]+))*")
CHECK_ROLE = re.compile(r"\b(?:philologist|historian(?: of science)?|engineer|philosopher|radiologist|mathematician|physicist|archaeologist|astronomer|economist|psychologist|linguist|biologist|chemist|geologist|anthropologist|neuroscientist)\s+((?:[A-Z][a-z]+(?:\s+(?:de|van|von|der))*\s*){2,4})")
CHECK_INST = re.compile(r"\b(?:University of [A-Z][A-Za-z]+(?: [A-Z][A-Za-z]+)?|(?:[A-Z][A-Za-z]+ ){1,3}(?:University|Institute|Museum|College|Observatory|Academy))\b")

def check_provenance(t, R):
    meta = t.get("meta", {}); src = meta.get("sources", []); claims = meta.get("claims")
    if not src: R.W("meta.sources is empty: list every source as {passage,title,publisher,year,url,tier}"); 
    if any(not isinstance(x, dict) for x in src): R.W("meta.sources has plain strings: use objects {passage,title,publisher,year,url,tier:'primary'|'authoritative'|'secondary'}")
    objs = [x for x in src if isinstance(x, dict)]
    for p in t.get("passages", []):
        mine = [x for x in objs if x.get("passage") in (p.get("id"), None)]
        if len(mine) < 2: R.W(f"Passage {p.get('id')}: fewer than 2 structured sources")
        if mine and not any(x.get("tier") in TIER_OK for x in mine): R.W(f"Passage {p.get('id')}: no primary/authoritative source (only secondary summaries)")
    if not claims: R.W("meta.claims is empty: list every named person, date, figure and study finding with its status and source index"); return
    for c in claims:
        st = c.get("status")
        if st not in ("verified", "secondary", "unverified"): R.F(f"claim '{str(c.get('text'))[:50]}': status must be verified|secondary|unverified"); continue
        if st == "verified":
            i = c.get("source")
            if not isinstance(i, int) or not (0 <= i < len(src)) or not isinstance(src[i], dict) or src[i].get("tier") not in TIER_OK:
                R.W(f"claim '{str(c.get('text'))[:60]}': marked verified but its source is not a primary/authoritative entry")
        else: R.W(f"{st.upper()} claim (verify, soften or disclose in the delivery note): {str(c.get('text'))[:90]}")
    blob = " ".join(str(c.get("text", "")) for c in claims).lower()
    for p in t.get("passages", []):
        txt = passage_text(p); found = set()
        for rx in (CHECK_YEAR, CHECK_NUM, CHECK_TITLED, CHECK_INST):
            found |= {m.group(0).strip() for m in rx.finditer(txt)}
        found |= {m.group(1).strip() for m in CHECK_ROLE.finditer(txt)}
        miss = sorted(x for x in found if x.lower() not in blob)
        if miss: R.W(f"Passage {p.get('id')}: checkable details not covered by meta.claims: {miss[:8]}{' ...' if len(miss) > 8 else ''}")

def validate(t, blind=None, cal=None):
    R = Report()
    cal = cal if cal is not None else load_calibration()
    tot_fail = tuple(cal.get("total_words_fail", LEN_TOTAL_FAIL)); tot_warn = tuple(cal.get("total_words_warn", LEN_TOTAL_WARN))
    p_fail = tuple(cal.get("passage_words_fail", LEN_PASSAGE_FAIL))
    p_warn = {int(k): tuple(v) for k, v in cal.get("passage_words_warn", {}).items()} or LEN_PASSAGE_WARN
    ms_lo, ms_hi = cal.get("mean_sentence", [16, 33]); sd_min = cal.get("sd_sentence_min", 6.5)
    fk_lo, fk_hi = cal.get("fk", [9, 19]); lw_lo, lw_hi = cal.get("long_word_ratio", [0.07, 0.24])
    meta = t.get("meta", {})
    selftest = bool(meta.get("selftest"))
    scope = meta.get("scope", "full")
    if selftest: R.W("meta.selftest=true: length gates relaxed. THIS FILE MUST NOT BE DELIVERED AS A REAL TEST.")
    for k in ("title", "test_id", "target_band"):
        if not meta.get(k): R.F(f"meta.{k} missing")
    P = t.get("passages", [])
    want = 3 if scope == "full" else 1
    if len(P) != want: R.F(f"scope '{scope}' needs {want} passage(s), found {len(P)}")

    allnums, key_pos = [], {}
    all_answers = {"tfng": [], "mcq": [], "matching": []}
    longest_is_correct = [0, 0]
    qtypes_seen = Counter()
    total_words = 0; overlaps = []

    for pi, p in enumerate(P):
        label = f"Passage {pi+1}"
        pars = p.get("paragraphs", [])
        text = passage_text(p); tn = norm(text)
        wc = word_count(text); total_words += wc
        # --- length / prose gates
        lo, hi = p_fail
        if wc < lo or wc > hi:
            (R.W if selftest else R.F)(f"{label}: {wc} words (hard range {lo}-{hi})")
        else:
            wlo, whi = p_warn.get(p.get("id", pi + 1), (750, 1070))
            if not (wlo <= wc <= whi): R.W(f"{label}: {wc} words outside the Cambridge-measured range {wlo}-{whi} for this position")
        if PLACEHOLDER_RE.search(text): R.F(f"{label}: placeholder text found")
        sents = sentences(text); sl = [word_count(s) for s in sents] or [0]
        words = re.findall(r"[A-Za-z][A-Za-z'-]*", text)
        mean_sl = statistics.mean(sl); sd_sl = statistics.pstdev(sl)
        fk = 0.39 * mean_sl + 11.8 * (sum(syllables(w) for w in words) / max(len(words), 1)) - 15.59
        longw = sum(1 for w in words if len(w) >= 9) / max(len(words), 1)
        R.I(f"{label}: {wc} words, {len(pars)} paragraphs, mean sentence {mean_sl:.1f}w (sd {sd_sl:.1f}), "
            f"FK grade {fk:.1f}, long-word ratio {longw:.2f}")
        if not selftest:
            if mean_sl < ms_lo or mean_sl > ms_hi: R.W(f"{label}: mean sentence length {mean_sl:.1f} outside calibrated {ms_lo}-{ms_hi}")
            if sd_sl < sd_min: R.W(f"{label}: sentence lengths too uniform (sd {sd_sl:.1f}) - reads machine-made")
            if fk < fk_lo or fk > fk_hi: R.W(f"{label}: FK grade {fk:.1f} outside calibrated {fk_lo}-{fk_hi}")
            if longw < lw_lo or longw > lw_hi: R.W(f"{label}: long-word ratio {longw:.2f} outside calibrated {lw_lo}-{lw_hi}")
            plen = [word_count(x["text"]) for x in pars]
            if len(pars) < 3 or len(pars) > 12: R.W(f"{label}: {len(pars)} paragraphs (unusual)")
            if len(plen) > 2 and statistics.pstdev(plen) / statistics.mean(plen) < 0.15:
                R.W(f"{label}: paragraph lengths nearly identical - reads templated")
        low = text.lower()
        hits = [(x, low.count(x)) for x in AI_TELLS if x in low]
        if sum(c for _, c in hits) >= 3 or any(x in ("delve", "tapestry", "testament to") for x, _ in hits):
            R.W(f"{label}: AI-tell phrases {hits}")
        if (text.count("\u2014") + text.count(" - ")) / max(wc, 1) * 1000 > 6:
            R.W(f"{label}: heavy dash use (AI-text tell)")
        starts = Counter((re.findall(r"\w+", x) or [""])[0].lower() for x in sents)
        if sents and max(starts.values()) / len(sents) > 0.35: R.W(f"{label}: >35% of sentences open with the same word")
        # --- paragraph labels
        labels = [x.get("label") for x in pars]
        labelled = any(labels)
        if labelled:
            exp = [chr(65 + i) for i in range(len(pars))]
            if labels != exp: R.F(f"{label}: paragraph labels must run A,B,C... in order, got {labels}")
        plabels = {x["label"]: norm(x["text"]) for x in pars if x.get("label")}

        # --- groups
        groups = p.get("question_groups", [])
        pn = []
        for g in groups:
            gt = g.get("type"); gid = g.get("id", "?")
            if gt not in QTYPES: R.F(f"{label}/{gid}: unknown type '{gt}'"); continue
            fmt = g.get("format") if gt == "completion" else None
            if gt == "completion" and fmt not in COMPLETION_FORMATS: R.F(f"{label}/{gid}: bad completion format '{fmt}'"); continue
            qtypes_seen[(gt, fmt) if fmt else gt] += 1
            nums = group_numbers(g); pn += nums
            rng = g.get("range")
            if not rng or sorted(nums) != list(range(rng[0], rng[1] + 1)):
                R.F(f"{label}/{gid}: numbers {sorted(nums)} do not match range {rng}")
            if not g.get("instruction"): R.F(f"{label}/{gid}: instruction missing")
            key = g.get("key", {})
            for n in nums:
                if str(n) not in key: R.F(f"Q{n}: no key entry")
            for k in key:
                if int(k) not in nums: R.F(f"Q{k}: key entry without a question in {gid}")
            # type-specific structure
            if gt in ("tfng", "ynng"):
                valid = {"TRUE", "FALSE", "NOT GIVEN"} if gt == "tfng" else {"YES", "NO", "NOT GIVEN"}
                for it in g["items"]:
                    a = str(key.get(str(it["n"]), {}).get("answer", "")).upper()
                    if a not in valid: R.F(f"Q{it['n']}: answer '{a}' not in {sorted(valid)}")
                    else: all_answers["tfng"].append((it["n"], a))
                cnt = Counter(str(key[str(it["n"])]["answer"]).upper() for it in g["items"] if str(it["n"]) in key)
                if len(g["items"]) >= 5 and (len(cnt) < 3 or max(cnt.values()) > len(g["items"]) * 0.5):
                    R.W(f"{label}/{gid}: unbalanced answer mix {dict(cnt)} (want all three labels, none >50%)")
            elif gt == "mcq":
                for it in g["items"]:
                    ls = [o["l"] for o in it["options"]]
                    if ls != list("ABCD"): R.F(f"Q{it['n']}: MCQ needs options A-D, got {ls}")
                    a = key.get(str(it["n"]), {}).get("answer")
                    if a not in ls: R.F(f"Q{it['n']}: answer '{a}' not among options")
                    else:
                        all_answers["mcq"].append(a)
                        lens = {o["l"]: len(o["t"]) for o in it["options"]}
                        longest_is_correct[1] += 1; longest_is_correct[0] += (max(lens, key=lens.get) == a)
            elif gt == "mcq_multi":
                b = g["block"]; ls = [o["l"] for o in b["options"]]
                if len(ls) < b["choose"] + 2 or ls != [chr(65 + i) for i in range(len(ls))]:
                    R.F(f"{gid}: choose-N block needs lettered options with at least N+2 choices")
                ans = [key.get(str(n), {}).get("answer") for n in b["numbers"]]
                if len(set(ans)) != len(ans) or any(a not in ls for a in ans): R.F(f"{gid}: answers {ans} invalid/duplicated")
                if len(b["numbers"]) != b["choose"]: R.F(f"{gid}: numbers count != choose")
            elif gt == "matching":
                ol = [o["l"] for o in g["options"]]
                if len(set(ol)) != len(ol): R.F(f"{gid}: duplicate option labels")
                for it in g["items"]:
                    a = key.get(str(it["n"]), {}).get("answer")
                    if a not in ol: R.F(f"Q{it['n']}: answer '{a}' not in options {ol}")
                    else: all_answers["matching"].append(a)
                    if g.get("subtype") == "info" and a not in plabels: R.F(f"Q{it['n']}: '{a}' is not a paragraph label")
                if g.get("subtype") in ("headings", "info") and not labelled: R.F(f"{label}: needs lettered paragraphs for {g.get('subtype')} matching")
                if g.get("subtype") == "headings" and len(ol) < len(g["items"]) + 2:
                    R.W(f"{gid}: headings list should have >= items+2 options (real tests include spare headings)")
                if not g.get("reuse") and len({key[str(i['n'])]['answer'] for i in g['items'] if str(i['n']) in key}) < len(g["items"]):
                    R.F(f"{gid}: options marked single-use but an answer repeats")
            elif gt == "completion":
                bank = g.get("bank")
                blobs = completion_blobs(g)
                found = sorted(int(m) for b_ in blobs for m in GAP_RE.findall(b_))
                if found != sorted(set(found)): R.F(f"{gid}: duplicate gap placeholder")
                wl = g.get("word_limit") or {}
                for n in nums:
                    ans = key.get(str(n), {}).get("answer")
                    alts = ans if isinstance(ans, list) else [ans]
                    if not alts or any(not a for a in alts): R.F(f"Q{n}: empty answer"); continue
                    if bank:
                        bl = [o["l"] for o in bank]
                        if alts[0] not in bl: R.F(f"Q{n}: bank answer '{alts[0]}' not in bank")
                        continue
                    if not wl.get("n"): R.F(f"{gid}: word_limit.n required for text completion"); break
                    for a in alts:
                        w, nu = answer_word_count(str(a), wl.get("number_allowed", False))
                        if w > wl["n"] or nu > 1: R.F(f"Q{n}: answer '{a}' exceeds limit ({wl['n']} word(s){' + number' if wl.get('number_allowed') else ''})")
                    pa = norm(str(alts[0]))
                    if not re.search(r"(?<![\w])" + re.escape(pa) + r"(?![\w])", tn):
                        R.F(f"Q{n}: answer '{alts[0]}' does not appear in the passage (completion answers must be passage words)")
                if not bank and wl.get("n", 1) >= 2: R.W(f"{gid}: word limit of {wl['n']} words; the Cambridge 19-21 sample used ONE WORD ONLY in 22 of 25 completion groups")
                if fmt == "diagram" and not (g.get("svg") or g.get("diagram_labels")): R.F(f"{gid}: diagram group needs svg or diagram_labels")

            # --- evidence grounding
            for n in nums:
                e = key.get(str(n), {})
                ans = e.get("answer")
                if not e.get("explanation") or len(e["explanation"].split()) < 12:
                    R.F(f"Q{n}: explanation missing/too thin (state the paraphrase link and why distractors fail)")
                notgiven = isinstance(ans, str) and ans.upper() == "NOT GIVEN"
                q = e.get("quote")
                if notgiven:
                    if q: R.F(f"Q{n}: NOT GIVEN must have quote=null (use 'nearest' for the closest related sentence)")
                    near = e.get("nearest")
                    if near and find_quote(near, tn) is None: R.F(f"Q{n}: 'nearest' text not found verbatim in passage")
                    continue
                if not q: R.F(f"Q{n}: evidence quote missing"); continue
                hay = plabels.get(e.get("paragraph"), tn) if e.get("paragraph") else tn
                if e.get("paragraph") and e["paragraph"] not in plabels: R.F(f"Q{n}: paragraph '{e['paragraph']}' does not exist"); continue
                pos = find_quote(q, hay)
                if pos is None:
                    R.F(f"Q{n}: evidence quote not found verbatim{' in paragraph '+e['paragraph'] if e.get('paragraph') else ''}")
                    continue
                if g.get("subtype") == "info" and e.get("paragraph") != ans: R.F(f"Q{n}: evidence paragraph != answer letter")
                if gt == "completion" and not bank:
                    a0 = norm(str((ans if isinstance(ans, list) else [ans])[0]))
                    if a0 not in norm(q): R.F(f"Q{n}: evidence quote must contain the answer '{a0}'")
                if e.get("paragraph") is None:
                    key_pos[n] = find_quote(q, tn)
                else:
                    off = tn.find(plabels[e["paragraph"]][:40]); key_pos[n] = (off if off >= 0 else 0) + pos

            # --- stem/evidence lexical overlap (paraphrase depth)
            if gt in ("tfng", "ynng", "mcq"):
                for it in g["items"]:
                    e = key.get(str(it["n"]), {}); ev = e.get("quote") or e.get("nearest")
                    seg0 = norm(re.split(r"\u2026|\.\.\.", ev)[0]).strip(" .,;:") if ev else ""
                    host = next((x for x in sentences(text) if seg0 and seg0 in norm(x)), ev or "")      # the full evidence sentence
                    names = frozenset(re.findall(r"\b[A-Z][A-Za-z]+", host))                          # proper nouns must repeat; do not count them
                    cw = content_words(it["text"], names)
                    if ev and len(cw) >= 5:
                        ratio = max(len(cw & content_words(ev)), len(cw & content_words(host))) / len(cw); overlaps.append(ratio)
                        if ratio >= 0.6: R.W(f"Q{it['n']}: stem repeats {ratio:.0%} of its content words from the evidence; paraphrase more deeply")
            # --- order of information
            strict = gt in ORDERED_STRICT or (gt == "completion" and fmt in ORDERED_COMPLETION)
            if strict:
                seq = [(n, key_pos.get(n)) for n in sorted(nums) if key_pos.get(n) is not None]
                for (n1, a), (n2, b) in zip(seq, seq[1:]):
                    if b < a - 2:
                        R.F(f"{label}/{gid}: Q{n2} evidence precedes Q{n1} - questions must follow passage order")
                        break

        allnums += pn
        cnt_p = len(pn)
        if scope == "full" and cnt_p not in (13, 14): R.F(f"{label}: {cnt_p} questions (expected 13 or 14)")
        if scope == "single" and cnt_p not in (13, 14): R.F(f"{label}: {cnt_p} questions (expected 13 or 14)")

    expected = 40 if scope == "full" else len(allnums)
    if scope == "full" and sorted(allnums) != list(range(1, 41)):
        R.F(f"Questions must be numbered 1-40 exactly once; got {len(allnums)} items, issues: "
            f"missing={sorted(set(range(1,41))-set(allnums))} dup={[n for n,c in Counter(allnums).items() if c>1]}")
    if scope == "single" and sorted(allnums) != list(range(1, len(allnums) + 1)):
        R.F("Single-passage numbering must run 1..N")
    if scope == "full":
        lo, hi = tot_fail
        if not (lo <= total_words <= hi): (R.W if selftest else R.F)(f"Total {total_words} words outside {lo}-{hi}")
        elif not (tot_warn[0] <= total_words <= tot_warn[1]): R.W(f"Total {total_words} words outside calibrated {tot_warn[0]}-{tot_warn[1]} (stated spec 2,150-2,750)")
        R.I(f"Total passage length: {total_words} words")
        if len(qtypes_seen) < 5 and not selftest: R.W(f"Only {len(qtypes_seen)} distinct question types; real tests mix more")
    # distribution warnings
    mc = Counter(all_answers["mcq"])
    if len(all_answers["mcq"]) >= 4 and max(mc.values()) / len(all_answers["mcq"]) > 0.5: R.W(f"MCQ answer letters skewed: {dict(mc)}")
    if longest_is_correct[1] >= 4 and longest_is_correct[0] / longest_is_correct[1] > 0.5:
        R.W("Correct MCQ option is the longest in >50% of items (testwise giveaway)")
    if overlaps: R.I(f"Stem/evidence lexical overlap: mean {statistics.mean(overlaps):.0%} over {len(overlaps)} items (lower = deeper paraphrase)")
    if not selftest: check_provenance(t, R)
    R.I("Question types: " + ", ".join(f"{k}x{v}" for k, v in qtypes_seen.items()))

    # --- blind solve comparison
    if blind is not None:
        key_all = {}
        for _, _, g in iter_groups(t):
            for n, e in g.get("key", {}).items(): key_all[int(n)] = (g, e)
        mism = []
        for n, (g, e) in sorted(key_all.items()):
            b = blind.get(str(n))
            if b is None: mism.append((n, "no blind answer", e["answer"])); continue
            ans = e["answer"]; alts = ans if isinstance(ans, list) else [ans]
            if g["type"] == "mcq_multi":
                gs = {norm_answer(key_all[m][1]["answer"]) for m in g["block"]["numbers"]}
                bs = {norm_answer(blind.get(str(m), "")) for m in g["block"]["numbers"]}
                if not bs <= gs or norm_answer(b) not in gs: mism.append((n, b, ans))
            elif norm_answer(b) not in {norm_answer(a) for a in alts}: mism.append((n, b, ans))
        R.I(f"Blind solve: {len(key_all)-len(mism)}/{len(key_all)} agree with key")
        for n, b, a in mism: R.F(f"Q{n}: blind solve '{b}' != key '{a}' - item is ambiguous or key wrong; rewrite the item")
    return R

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("test"); ap.add_argument("--blind"); ap.add_argument("--json"); ap.add_argument("--calibration", help="calibration JSON (default references/calibration.json)")
    a = ap.parse_args()
    t = load_test(a.test)
    blind = load_blind(a.blind) if a.blind else None
    R = validate(t, blind, load_calibration(a.calibration) if a.calibration else None)
    for tag, lst in (("INFO", R.info), ("WARN", R.warn), ("FAIL", R.fail)):
        for m in lst: print(f"[{tag}] {m}")
    print(f"\nRESULT: {'FAIL' if R.fail else 'PASS'}  ({len(R.fail)} fail, {len(R.warn)} warn)")
    if a.json: json.dump({"fail": R.fail, "warn": R.warn, "info": R.info}, open(a.json, "w"), indent=2)
    sys.exit(1 if R.fail else 0)

if __name__ == "__main__":
    main()
