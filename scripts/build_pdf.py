#!/usr/bin/env python3
"""Build ONE printable PDF from a validated test.json.

  python build_pdf.py test.json out_dir/     ->  out_dir/<test_id>.pdf

Order inside the single file: cover and instructions, each passage followed by its questions, the answer sheet,
then (after a stop page) the score-to-band conversion, the answer key and a verbatim-evidence explanation per question.
Refuses to build when the validator reports a FAIL.
"""
import os, re, sys
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table, TableStyle,
                                PageBreak, KeepTogether, CondPageBreak, Flowable, FrameBreak, NextPageTemplate)
from ielts_common import *
from validate_test import validate

# ---- fonts: Caladea (serif) + Carlito (sans) are compact and easy on the eye; fall back to DejaVu, then the core fonts
def register_fonts():
    sets = [("/usr/share/fonts/truetype/crosextra/", dict(Serif="Caladea-Regular.ttf", **{"Serif-B": "Caladea-Bold.ttf", "Serif-I": "Caladea-Italic.ttf", "Serif-BI": "Caladea-BoldItalic.ttf",
              "Sans": "Carlito-Regular.ttf", "Sans-B": "Carlito-Bold.ttf", "Sans-I": "Carlito-Italic.ttf", "Sans-BI": "Carlito-BoldItalic.ttf"})),
            ("/usr/share/fonts/truetype/dejavu/", dict(Serif="DejaVuSerif.ttf", **{"Serif-B": "DejaVuSerif-Bold.ttf", "Serif-I": "DejaVuSerif-Italic.ttf", "Serif-BI": "DejaVuSerif-BoldItalic.ttf",
              "Sans": "DejaVuSans.ttf", "Sans-B": "DejaVuSans-Bold.ttf", "Sans-I": "DejaVuSans-Oblique.ttf", "Sans-BI": "DejaVuSans-BoldOblique.ttf"}))]
    for base, files in sets:
        try:
            for name, f in files.items(): pdfmetrics.registerFont(TTFont(name, base + f))
            for fam in ("Serif", "Sans"): pdfmetrics.registerFontFamily(fam, normal=fam, bold=fam + "-B", italic=fam + "-I", boldItalic=fam + "-BI")
            return "Serif", "Sans"
        except Exception:
            continue
    return "Times-Roman", "Helvetica"
SERIF, SANS = register_fonts()
BOLD = SANS + "-B" if SANS == "Sans" else "Helvetica-Bold"

INK = colors.HexColor("#25303b"); NAVY = colors.HexColor("#2c4a63"); RULE = colors.HexColor("#c3cbc8"); SOFT = colors.HexColor("#f1f5f1")
S = {
 "title": ParagraphStyle("title", fontName=BOLD, fontSize=18, leading=22, textColor=NAVY, spaceAfter=2),
 "h1": ParagraphStyle("h1", fontName=BOLD, fontSize=12, leading=15, textColor=NAVY, spaceBefore=2, spaceAfter=3),
 "h2": ParagraphStyle("h2", fontName=BOLD, fontSize=10.4, leading=13, textColor=NAVY, spaceBefore=7, spaceAfter=2),
 "body": ParagraphStyle("body", fontName=SERIF, fontSize=10.6, leading=14.4, alignment=TA_JUSTIFY, spaceAfter=5, textColor=INK),
 "ui": ParagraphStyle("ui", fontName=SANS, fontSize=9.8, leading=12.6, spaceAfter=2, textColor=INK),
 "small": ParagraphStyle("small", fontName=SANS, fontSize=8.2, leading=10.4, textColor=colors.HexColor("#5b6670")),
 "q": ParagraphStyle("q", fontName=SANS, fontSize=10, leading=13, spaceAfter=2, textColor=INK),
 "cell": ParagraphStyle("cell", fontName=SANS, fontSize=9.4, leading=11.8, textColor=INK),
 "ex": ParagraphStyle("ex", fontName=SANS, fontSize=8.9, leading=11.2, spaceAfter=1.5, textColor=INK),
}
def fmt(s):
    s = escape(str(s)); s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s); return re.sub(r"\*(.+?)\*", r"<i>\1</i>", s)
def P(text, st="ui"): return Paragraph(fmt(text), S[st])          # plain text (escaped)
def RP(markup, st="ui"): return Paragraph(markup, S[st])           # caller supplies safe markup
def instr(text):
    out = []
    for l in str(text).split("\n"):
        l = fmt(l); l = re.sub(r"^(TRUE|FALSE|YES|NO|NOT GIVEN)\b", r"<b>\1</b>", l); out.append(Paragraph(l, S["ui"]))
    return out
LINE = "_" * 16
def gaps(s, bank=False):
    return GAP_RE.sub(lambda m: f"<b>{m.group(1)}</b>&nbsp;{'(____)' if bank else LINE}", fmt(s))

class Box(Flowable):                      # small answer box for matching / TFNG lines
    def __init__(self, w=22 * mm, h=6 * mm): super().__init__(); self.w, self.h = w, h
    def wrap(self, *a): return self.w, self.h
    def draw(self): self.canv.setStrokeColor(INK); self.canv.rect(0, 0, self.w, self.h)

def render_group(g, selftest):
    out = [P(f"Questions {group_numbers(g)[0] if g['type']!='completion' else min(group_numbers(g))}\u2013{max(group_numbers(g))}"
             if len(group_numbers(g)) > 1 else f"Question {group_numbers(g)[0]}", "h2")] + instr(g["instruction"])
    t = g["type"]
    if t in ("tfng", "ynng"):
        for it in g["items"]: out.append(Table([[RP(f"<b>{it['n']}</b>", "q"), P(it["text"], "q"), Box()]], colWidths=[9 * mm, 118 * mm, 26 * mm],
                                               style=[("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    elif t == "mcq":
        for it in g["items"]:
            out.append(KeepTogether([Paragraph(f"<b>{it['n']}</b>&nbsp;&nbsp;{fmt(it['text'])}", S["q"])] +
                                    [Paragraph(f"&nbsp;&nbsp;&nbsp;&nbsp;<b>{o['l']}</b>&nbsp;&nbsp;{fmt(o['t'])}", S["q"]) for o in it["options"]] + [Spacer(1, 4)]))
    elif t == "mcq_multi":
        b = g["block"]
        out.append(KeepTogether([Paragraph(f"<b>{b['numbers'][0]}\u2013{b['numbers'][-1]}</b>&nbsp;&nbsp;{fmt(b['text'])}", S["q"])] +
                                [Paragraph(f"&nbsp;&nbsp;&nbsp;&nbsp;<b>{o['l']}</b>&nbsp;&nbsp;{fmt(o['t'])}", S["q"]) for o in b["options"]]))
    elif t == "matching":
        rows = [[RP(f"<b>{o['l']}</b>", "cell"), P(o["t"], "cell")] for o in g["options"]]
        if g.get("options_title") or g.get("subtype") != "info":
            out.append(KeepTogether([RP(f"<b>{escape(g.get('options_title',''))}</b>", "ui"),
                       Table(rows, colWidths=[14 * mm, 120 * mm], style=[("BOX", (0, 0), (-1, -1), .6, INK), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("BACKGROUND", (0, 0), (-1, -1), SOFT)])]))
        if g.get("example"): out.append(RP(f"<b>Example:</b>&nbsp;&nbsp;{escape(g['example']['text'])}&nbsp;&nbsp;<b>{escape(g['example']['answer'])}</b>", "ui"))
        out.append(Spacer(1, 4))
        for it in g["items"]: out.append(Table([[RP(f"<b>{it['n']}</b>", "q"), P(it["text"], "q"), Box()]], colWidths=[9 * mm, 118 * mm, 26 * mm], style=[("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    elif t == "completion":
        f = g["format"]; bank = bool(g.get("bank"))
        if bank:
            out.append(Table([[RP(f"<b>{escape(o['l'])}</b>&nbsp;&nbsp;{fmt(o['t'])}", "cell")] for o in g["bank"]], colWidths=[100 * mm], style=[("BOX", (0, 0), (-1, -1), .6, INK), ("BACKGROUND", (0, 0), (-1, -1), SOFT)]))
            out.append(Spacer(1, 4))
        if g.get("title"): out.append(Paragraph(f"<b>{fmt(g['title'])}</b>", S["q"]))
        if f == "table":
            rows = [[Paragraph(f"<b>{fmt(h)}</b>", S["cell"]) for h in g["table"]["headers"]]] + [[Paragraph(gaps(c, bank), S["cell"]) for c in r] for r in g["table"]["rows"]]
            out.append(Table(rows, colWidths=[(174 * mm) / len(rows[0])] * len(rows[0]), repeatRows=1,
                             style=[("GRID", (0, 0), (-1, -1), .6, INK), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("BACKGROUND", (0, 0), (-1, 0), SOFT)]))
        elif f == "flowchart":
            for i, s in enumerate(g["steps"]):
                if i: out.append(Paragraph("\u2193", ParagraphStyle("ar", parent=S["q"], leftIndent=40)))
                out.append(Table([[Paragraph(gaps(s, bank), S["q"])]], colWidths=[120 * mm], style=[("BOX", (0, 0), (-1, -1), .8, INK), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
        elif f == "diagram":
            out.append(svg_flowable(g.get("svg")))
            for l in g.get("diagram_labels", []): out.append(Paragraph(gaps(l, bank), S["q"]))
        elif f == "notes":
            for l in g["lines"]:
                if isinstance(l, dict) and "h" in l: out.append(Paragraph(f"<b>{fmt(l['h'])}</b>", S["q"]))
                else: out.append(Paragraph("\u2022&nbsp;&nbsp;" + gaps(l if isinstance(l, str) else l["text"], bank), ParagraphStyle("n", parent=S["q"], leftIndent=12)))
        else:
            for l in g["lines"]:
                if isinstance(l, dict) and "h" in l: out.append(Paragraph(f"<b>{fmt(l['h'])}</b>", S["q"]))
                else: out.append(Paragraph(gaps(l if isinstance(l, str) else l["text"], bank), S["q"]))
    k = 1 + len(str(g["instruction"]).split("\n")) + 2        # keep heading + instruction + first body items together
    flat = lambda xs: [y for x in xs for y in (x._content if isinstance(x, KeepTogether) else [x])]   # nested KeepTogether misbehaves
    out = [KeepTogether(flat(out[:k]))] + out[k:]
    out.append(Spacer(1, 5)); return out

def svg_flowable(svg):
    """Render the diagram SVG when svglib is available; otherwise a clear placeholder box (labels still listed)."""
    if not svg: return Spacer(1, 1)
    try:
        from svglib.svglib import svg2rlg; import io
        d = svg2rlg(io.StringIO(re.sub(r"currentColor", "#16191d", svg).replace("<svg ", '<svg xmlns:xlink="http://www.w3.org/1999/xlink" ', 1) if "xmlns:xlink" not in svg else svg))
        sc = min(1.0, 150 * mm / d.width); d.width *= sc; d.height *= sc; d.scale(sc, sc); return d
    except Exception:
        return Table([[P("[Diagram: see labelled boxes below]", "small")]], colWidths=[150 * mm], style=[("BOX", (0, 0), (-1, -1), .6, RULE)])

def make_doc(path, title, footer_left, selftest, key_h=90):
    L, B = 18 * mm, 17 * mm; W = 210 * mm - 2 * L; H = 297 * mm - 2 * B; gap = 6 * mm; cw = (W - gap) / 2; kh = key_h * mm
    def deco(c, d):
        c.saveState(); c.setFont(SANS, 8); c.setFillColor(colors.HexColor("#6b7680"))
        c.drawString(L, 297 * mm - 11 * mm, title); c.drawRightString(L + W, 297 * mm - 11 * mm, "IELTS Academic Reading")
        c.setStrokeColor(RULE); c.setLineWidth(.5); c.line(L, 297 * mm - 13 * mm, L + W, 297 * mm - 13 * mm); c.line(L, 13 * mm, L + W, 13 * mm)
        c.drawString(L, 8.5 * mm, footer_left + ("  |  SELF-TEST FIXTURE, NOT A REAL TEST" if selftest else "")); c.drawRightString(L + W, 8.5 * mm, f"Page {d.page}"); c.restoreState()
    fr = lambda i, x, y, w, h: Frame(x, y, w, h, id=i, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc = BaseDocTemplate(path, pagesize=A4, title=title, author="IELTS Reading Generator")
    doc.addPageTemplates([PageTemplate(id="one", frames=[fr("f", L, B, W, H)], onPage=deco),
        PageTemplate(id="twocol", frames=[fr("c1", L, B, cw, H), fr("c2", L + cw + gap, B, cw, H)], onPage=deco),
        PageTemplate(id="keypage", frames=[fr("k", L, B + H - kh, W, kh), fr("kc1", L, B, cw, H - kh - 3 * mm), fr("kc2", L + cw + gap, B, cw, H - kh - 3 * mm)], onPage=deco)])
    return doc

def question_story(t):
    m = t["meta"]; sc = m.get("scope", "full"); selftest = bool(m.get("selftest")); st = []
    nq = sum(len(group_numbers(g)) for _, _, g in iter_groups(t))
    intro = [P("Answer all the questions. Write your answers on the answer sheet at the end of this paper (or in the spaces provided).", "q"),
             P("Each question is worth one mark. Spelling must be correct. Keep to the word limit in each task; a hyphenated word counts as one word.", "q"),
             P("There is no penalty for a wrong answer, so attempt every question. Keep to the time limit, and do not read the pages after the answer sheet until you have finished.", "q")]
    box = Table([[ [RP("<b>Instructions</b>", "ui")] + intro ]], colWidths=[174 * mm], style=[("BACKGROUND", (0, 0), (-1, -1), SOFT), ("BOX", (0, 0), (-1, -1), .5, RULE),
                 ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)])
    st += [Paragraph(fmt(m["title"]), S["title"]),
           RP(f"<b>Time allowed: {'1 hour' if sc == 'full' else '20 minutes'}</b> &nbsp;&middot;&nbsp; {nq} questions &nbsp;&middot;&nbsp; Name: ____________________ &nbsp; Date: ____________", "ui"),
           Spacer(1, 4), box, Spacer(1, 8)]
    for i, p in enumerate(t["passages"]):
        if i: st.append(PageBreak())
        st += [RP(f"<b>READING PASSAGE {p['id']}</b>", "h1"), P(p["intro"], "ui"), Spacer(1, 2), Paragraph(f"<b>{fmt(p['title'])}</b>", ParagraphStyle("pt", parent=S["h1"], fontSize=14.5, leading=18, spaceAfter=5))]
        for par in p["paragraphs"]:
            lab = f"<b><font color='#2c4a63'>{par['label']}</font></b>&nbsp;&nbsp;" if par.get("label") else ""
            st.append(Paragraph(lab + fmt(par["text"]), S["body"]))
        if p.get("glossary"): st += [RP("<b>Glossary</b>", "small")] + [RP(f"<b>{escape(g['term'])}</b>: {escape(g['def'])}", "small") for g in p["glossary"]]
        st += [Spacer(1, 4), CondPageBreak(70 * mm)]
        for g in p["question_groups"]: st += render_group(g, selftest)
    nums = sorted(n for _, _, g in iter_groups(t) for n in group_numbers(g)); half = (len(nums) + 1) // 2
    rows = []
    for i in range(half):
        a = nums[i]; b = nums[i + half] if i + half < len(nums) else None
        rows.append([RP(f"<b>{a}</b>", "ui"), "", RP(f"<b>{b}</b>", "ui") if b else "", ""])
    tb = Table(rows, colWidths=[12 * mm, 70 * mm, 12 * mm, 70 * mm], rowHeights=[8.6 * mm] * len(rows),
               style=[("LINEBELOW", (1, 0), (1, -1), .5, INK), ("LINEBELOW", (3, 0), (3, -1), .5, INK), ("VALIGN", (0, 0), (-1, -1), "BOTTOM")])
    st += [PageBreak(), RP("<b>ANSWER SHEET</b>", "h1"), P(m["title"], "ui"), RP("Name: ____________________ &nbsp;&nbsp; Date: ____________", "ui"),
           P("Write one answer per number. For matching and multiple-choice tasks write the letter (or roman numeral) only.", "small"), Spacer(1, 6), tb]
    return st

def band_page(t):
    """Divider page: spoiler warning, score box, and the raw-score -> band conversion (the learner's result is a band)."""
    m = t["meta"]; sc = m.get("scope", "full")
    n = sum(len(group_numbers(g)) for _, _, g in iter_groups(t))
    st = [Spacer(1, 6 * mm), P("STOP: ANSWER KEY, BAND AND EXPLANATIONS FOLLOW", "title"),
          RP("<b>Stop.</b> Finish the test and your answer sheet before you read any further. Everything after this page gives away the answers.", "ui"), Spacer(1, 8),
          P("1. Mark your answer sheet against the key on the next page (1 mark per correct answer).", "ui"),
          P("2. Count your marks and write the total below.", "ui"), P("3. Read your band from the table.", "ui"), Spacer(1, 8)]
    box = Table([[P(f"Your raw score:  ______ / {n}", "h1"), P("Your estimated band:  ______", "h1")]], colWidths=[85 * mm, 85 * mm], style=[("BOX", (0, 0), (-1, -1), .8, INK), ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 10)])
    st += [box, Spacer(1, 10)]
    if sc == "full":
        rows = [[P("Raw score (/40)", "cell"), P("Estimated band", "cell")]]; hi = 40
        for lo, b in BAND_TABLE: rows.append([P(f"{lo}\u2013{hi}" if lo != hi else f"{lo}", "cell"), RP(f"<b>{b:.1f}</b>", "cell")]); hi = lo - 1
        rows.append([P("0\u20133", "cell"), P("below 2.5", "cell")])
        st += [P("Score conversion (Academic Reading)", "h2"), Table(rows, colWidths=[45 * mm, 40 * mm], style=[("GRID", (0, 0), (-1, -1), .4, RULE), ("BACKGROUND", (0, 0), (-1, 0), SOFT)]),
               P("Based on published conversion tables. Exact thresholds vary slightly between real test versions, so treat the band as an estimate, not an official result.", "small")]
    else:
        rows = [[P(f"Raw score (/{n})", "cell"), P("Indicative band", "cell")]]
        for r in range(n, -1, -1): rows.append([P(str(r), "cell"), RP(f"<b>{band_label(round(r / n * 40))}</b>", "cell")])
        st += [P("Indicative band for a single passage", "h2"), Table(rows, colWidths=[45 * mm, 40 * mm], style=[("GRID", (0, 0), (-1, -1), .4, RULE), ("BACKGROUND", (0, 0), (-1, 0), SOFT)]),
               P("A real band needs a full 40-question test. This table assumes the same accuracy would hold across a full test, so use it only as a rough guide.", "small")]
    return st

def key_story(t):
    m = t["meta"]; sc = m.get("scope", "full")
    items = sorted((n, g["key"][str(n)]["answer"]) for _, _, g in iter_groups(t) for n in group_numbers(g))
    def show(a): return " / ".join(map(str, a)) if isinstance(a, list) else str(a)
    per = -(-len(items) // 4)
    rows = [[]]
    for c in range(4): rows[0] += [RP("<b>Q</b>", "cell"), RP("<b>Answer</b>", "cell")]
    for i in range(per):
        r = []
        for c in range(4):
            k = c * per + i
            r += [P(str(items[k][0]), "cell"), P(show(items[k][1]), "cell")] if k < len(items) else ["", ""]
        rows.append(r)
    keyt = Table(rows, colWidths=[8 * mm, 35.5 * mm] * 4, repeatRows=1, style=[("GRID", (0, 0), (-1, -1), .35, RULE), ("BACKGROUND", (0, 0), (-1, 0), SOFT),
            ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2), ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)])
    key_h = (per + 1) * 5.6 + 25
    st = band_page(t) + [NextPageTemplate("keypage"), PageBreak(), NextPageTemplate("twocol"), RP("<b>ANSWER KEY</b>", "h1"), keyt,
          Spacer(1, 3), P("In multiple-answer tasks the letters may be given in either order. Where several answers are shown separated by a slash, any one of them is accepted.", "small"), FrameBreak(),
          RP("<b>Explanations and evidence</b>", "h1")]
    for p in t["passages"]:
        st.append(P(f"Passage {p['id']}: {p['title']}", "h2"))
        for g in p["question_groups"]:
            for n in sorted(group_numbers(g)):
                k = g["key"][str(n)]; a = k["answer"]
                ev = (f"Evidence{' (paragraph ' + k['paragraph'] + ')' if k.get('paragraph') else ''}: \u201c{k['quote']}\u201d" if k.get("quote")
                      else ("No evidence in the passage." + (f" Closest text: \u201c{k['nearest']}\u201d" if k.get("nearest") else "")))
                st.append(KeepTogether([Paragraph(f"<b>Q{n}.</b>&nbsp;<b>{escape(show(a))}</b>", S["ex"]), Paragraph(fmt(ev), S["ex"]), Paragraph(fmt(k["explanation"]), S["ex"]), Spacer(1, 4)]))
    return st, key_h

def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    t = load_test(sys.argv[1]); R = validate(t)
    if R.fail: print("Refusing to build: validator FAIL"); [print("  -", x) for x in R.fail]; sys.exit(1)
    os.makedirs(sys.argv[2], exist_ok=True); m = t["meta"]
    path = os.path.join(sys.argv[2], f"{m['test_id']}.pdf")
    ks, kh = key_story(t)
    doc = make_doc(path, m["title"], "Practice test: not an official IELTS test", bool(m.get("selftest")), kh)
    doc.build(question_story(t) + [PageBreak()] + ks); print("Built", path)

if __name__ == "__main__":
    main()
