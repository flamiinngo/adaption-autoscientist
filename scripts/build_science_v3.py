"""Science dataset v3 - the concise cut.

v2 aimed for explanatory answers: question = title + 40 words of the asker's
body, answer trimmed to 45-125 words. It won its category, 60 to 40.

But the agriculture model that won 82 to 19 trained on 8-word prompts and
25-word answers, and every run we have says the same thing: on the held-out
test, short beats long. v2's shape is the one variable we never corrected in
Science.

So v3 reshapes the same rows toward the winning profile:

  prompt   49 words -> the question title alone
  answer  113 words -> the substantive opening, whole sentences, <= 40 words

Nothing new is fetched. Every surviving row is one of v2's rows, so the
licence position and the attribution file carry over unchanged.

Licence: CC BY-SA 4.0 (Stack Exchange share-alike), attribution preserved
row-for-row in science_v3_attribution.csv.
"""
import re
import pandas as pd

SRC = "science_v2_dataset.csv"
SRC_ATT = "science_v2_attribution.csv"
OUT = "science_v3_dataset.csv"
OUT_ATT = "science_v3_attribution.csv"

# target shape, taken from the agriculture winner
A_LO, A_HI = 12, 48
Q_HI = 16

WS = re.compile(r"\s+")

# openers that carry no content - v2 stripped these at the front of the answer,
# but trimming to one or two sentences exposes a few more
THROAT = re.compile(
    r"^(great question|good question|i think|in my opinion|it depends|short answer|"
    r"long answer|the short answer is|first of all|firstly|to be clear|to be fair|"
    r"as others have|i agree with|welcome to|this is a (nice|good|great|interesting)|"
    r"interesting question|well[,.]|actually[,.]|basically[,.]|"
    r"there are (several|many|a few)|it'?s worth noting|note that|"
    r"yes[,.]|no[,.]|tl;?dr)\b", re.I)

# a fragment that leaves the reader hanging
BROKEN = re.compile(
    r"(:\s*$|\bas follows\b|\bsee (above|below)\b|\b(edit|update)\s*:|"
    r"\bthe following\b|\bfor example\s*$|\bsuch as\s*$|\blike (this|so)\b\s*:?\s*$)", re.I)

# v2 allowed any of these as evidence the answer explains something. For a
# 23-word answer that is too loose - 'process' or 'when' will happily match a
# sentence that is only setting the scene. v3 requires an actual causal link.
SUBSTANCE = re.compile(
    r"\b(because|therefore|which means|the reason|caused by|results? (in|from)|"
    r"due to|thanks to|so that|this is why|that is why|owing to|"
    r"depends on|determined by|driven by|comes from|leads? to|allows? .{0,20} to)\b", re.I)

# discourse moves - a sentence that announces an explanation instead of being one
META = re.compile(
    r"^(let'?s|let us|consider|imagine|suppose|think of|to understand|"
    r"we (can|need|should|must|will)|you (can|need|should|must|will) (see|think|imagine)|"
    r"here'?s (how|why|what)|the (answer|explanation) (is|lies)|"
    r"first[,.]|second[,.]|next[,.]|finally[,.]|the fact that|as .{0,25} said)\b", re.I)


# an opener that promises a list the trim will cut off
ENUM = re.compile(
    r"^(there are (two|three|four|several|many|a few|multiple)|"
    r"(two|three|four) (things|ways|reasons|factors)|"
    r"the (main|two|three) (reasons?|ways?|factors?)\b)", re.I)

STOP = set("""a an the and or but if of to in on at for with as is are was were be been
being it its this that these those you your we our they their he she his her i me my
what which who how why when where does do did can could would should will not no yes
there here from by about into over under than then so such very much many more most
some any all one two both each other another same""".split())


def sentences(text):
    return re.split(r"(?<=[.!?])\s+", str(text).strip())


# an opener that points back at reasoning the reader never saw
DANGLING = re.compile(
    r"^(therefore|thus|hence|so|however|but|and|also|in contrast|on the other hand|"
    r"conversely|instead|otherwise|moreover|furthermore|besides|then|again|likewise|"
    r"similarly|nevertheless|nonetheless|that said|in (that|this) case|"
    r"for (this|that) reason|in other words|as such|which is why)\b", re.I)

# maths markup that survived the HTML strip and reads as noise in a short answer
LATEX = re.compile(r"(\$|\\ce\{|\\frac|\\text|\\mathrm|\\pu\{|\^\{|_\{)")


def overlaps(answer, question):
    """At least one real content word in common - a crude topicality check."""
    a = {w for w in re.findall(r"[a-z]+", answer.lower()) if w not in STOP and len(w) > 3}
    q = {w for w in re.findall(r"[a-z]+", question.lower()) if w not in STOP and len(w) > 3}
    return bool(a & q)


def restates(answer, question):
    """True if the answer is mostly the question read back."""
    a = {w for w in re.findall(r"[a-z]+", answer.lower()) if w not in STOP and len(w) > 3}
    q = {w for w in re.findall(r"[a-z]+", question.lower()) if w not in STOP and len(w) > 3}
    if not a:
        return True
    return len(a & q) / len(a) > 0.6


def short_answer(text):
    """Take the sentences that carry the explanation, not the run-up.

    v2 kept the answer's opening. On Stack Exchange the opening is often
    scene-setting - 'Heating water on a hot plate is safe' - and the actual
    mechanism arrives a sentence or two later. So we start at the first
    sentence that carries a causal marker, provided it is near the top, and
    take whole sentences from there up to the budget.
    """
    sents = [s for s in sentences(text) if s.strip()]
    while sents and THROAT.match(sents[0]):
        sents.pop(0)
    if not sents:
        return None

    # a bare rhetorical question as the opener is a fragment of a longer arc
    while sents and sents[0].rstrip().endswith("?") and len(sents[0].split()) < 8:
        sents.pop(0)
    if not sents or ENUM.match(sents[0]):
        return None

    start = None
    for i, s in enumerate(sents[:5]):
        if SUBSTANCE.search(s) and not META.match(s) and not DANGLING.match(s):
            start = i
            break
    if start is None:
        return None

    out, n = [], 0
    for s in sents[start:]:
        w = len(s.split())
        if out and n + w > A_HI:
            break
        out.append(s)
        n += w
        if n >= A_LO:
            break
    r = WS.sub(" ", " ".join(out)).strip()
    if not (A_LO <= len(r.split()) <= A_HI):
        return None
    if not r.endswith((".", "!", "?")):
        return None
    if BROKEN.search(r) or ENUM.match(r) or DANGLING.match(r) or LATEX.search(r):
        return None
    if not SUBSTANCE.search(r):
        return None
    return r


def title_only(question):
    """v2 stored 'title + first 40 words of body' with no delimiter.

    Titles on these sites are overwhelmingly questions, so the first '?' is a
    reliable cut. Otherwise fall back to the first sentence, then to a hard
    word cap.
    """
    q = WS.sub(" ", str(question).strip())
    m = re.search(r"^(.{10,140}?\?)", q)
    if not m:
        # No question mark near the front means we cannot tell where the title
        # ends and the asker's body begins. Splicing the two produced garbage
        # prompts in the first pass, so drop the row instead of guessing.
        return None
    t = m.group(1).strip()
    if len(t.split()) > Q_HI:
        return None
    return t


def main():
    src = pd.read_csv(SRC)
    att = pd.read_csv(SRC_ATT)
    if len(src) != len(att):
        raise SystemExit(f"row mismatch: {len(src)} data vs {len(att)} attribution")

    keep_q, keep_a, keep_i = [], [], []
    drop = {"answer": 0, "title": 0, "restate": 0}
    for i, row in src.iterrows():
        a = short_answer(row["answer"])
        if not a:
            drop["answer"] += 1
            continue
        q = title_only(row["question"])
        if not q or not (4 <= len(q.split()) <= Q_HI):
            drop["title"] += 1
            continue
        if restates(a, q) or not overlaps(a, q):
            drop["restate"] += 1
            continue
        keep_q.append(q)
        keep_a.append(a)
        keep_i.append(i)

    out = pd.DataFrame({"question": keep_q, "answer": keep_a})
    out_att = att.loc[keep_i].reset_index(drop=True)

    before = len(out)
    dupe_mask = ~out.duplicated(subset=["question"])
    out = out[dupe_mask].reset_index(drop=True)
    out_att = out_att[dupe_mask.values].reset_index(drop=True)

    out.to_csv(OUT, index=False, encoding="utf-8")
    out_att.to_csv(OUT_ATT, index=False, encoding="utf-8")

    qw = out["question"].str.split().str.len()
    aw = out["answer"].str.split().str.len()
    print("=" * 58)
    print(f"kept            : {len(out):,} of {len(src):,}  ({len(out)/len(src):.0%})")
    print(f"dropped         : {drop['answer']} no clean short answer, "
          f"{drop['title']} unusable title, {drop['restate']} restated the question, "
          f"{before - len(out)} duplicate")
    print(f"question words  : median {qw.median():.0f}  mean {qw.mean():.1f}  max {qw.max()}")
    print(f"answer words    : median {aw.median():.0f}  mean {aw.mean():.1f}  max {aw.max()}")
    print(f"distinct answers: {out.answer.nunique():,} ({out.answer.nunique()/len(out):.0%})")
    print(f"nulls           : {out.isna().sum().sum()}")
    print(out_att.site.value_counts().to_string())
    print(f"-> {OUT}  /  {OUT_ATT}")
    print("=" * 58)
    print("\ncompare - agriculture winner was 8-word prompts, 25-word answers\n")
    for _, r in out.head(6).iterrows():
        print("  Q:", r["question"])
        print("  A:", r["answer"], "\n")


if __name__ == "__main__":
    main()
