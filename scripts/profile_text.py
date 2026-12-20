#!/usr/bin/env python3
"""Measure AGGREGATE style statistics of a reference passage (for calibration only).

  python profile_text.py passage.txt [more.txt ...]      # one passage per file
  python profile_text.py --pdf book.pdf --pages 12-14    # extract text from a PDF page range first

Prints word count, paragraphs, sentence-length mean/sd, Flesch-Kincaid grade, long-word ratio,
type-token ratio and the share of sentences with a subordinate/concessive marker. It prints NUMBERS ONLY:
never store or echo reference text in the skill, the output, or the conversation (copyright).
"""
import re, statistics, sys, argparse
from validate_test import sentences, syllables

MARK = re.compile(r"\b(although|though|whereas|while|despite|however|nevertheless|whether|unless|which|whose|rather than|in spite of)\b", re.I)

def profile(text):
    paras = [p for p in re.split(r"\n\s*\n", text) if p.strip()] or [text]
    words = re.findall(r"[A-Za-z][A-Za-z'-]*", text); sents = sentences(re.sub(r"\s+", " ", text))
    sl = [len(s.split()) for s in sents] or [0]
    fk = 0.39 * statistics.mean(sl) + 11.8 * sum(syllables(w) for w in words) / max(len(words), 1) - 15.59
    return {"words": len(text.split()), "paragraphs": len(paras), "sentences": len(sents), "mean_sentence_words": round(statistics.mean(sl), 1),
            "sd_sentence_words": round(statistics.pstdev(sl), 1), "fk_grade": round(fk, 1),
            "long_word_ratio": round(sum(len(w) >= 9 for w in words) / max(len(words), 1), 3),
            "type_token_ratio": round(len({w.lower() for w in words}) / max(len(words), 1), 3),
            "marked_sentence_share": round(sum(bool(MARK.search(s)) for s in sents) / max(len(sents), 1), 2)}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("files", nargs="*"); ap.add_argument("--pdf"); ap.add_argument("--pages")
    a = ap.parse_args(); texts = []
    if a.pdf:
        import pdfplumber
        lo, hi = (int(x) for x in a.pages.split("-")) if a.pages else (1, 1)
        with pdfplumber.open(a.pdf) as pdf: texts.append(("pdf %d-%d" % (lo, hi), "\n\n".join((pdf.pages[i - 1].extract_text() or "") for i in range(lo, hi + 1))))
    for f in a.files: texts.append((f, open(f, encoding="utf-8", errors="ignore").read()))
    for name, t in texts: print(name, profile(t))
