"""Science dataset v4 - real answers that are already short.

v2 asked the Stack Exchange API for explanatory answers, 45-125 words, and
spliced the question title together with 40 words of the asker's body. It won
Science 60 to 40.

v3 tried to shorten v2 by trimming. That was the wrong instrument: cutting a
113-word explanation down to 25 words throws away most rows and leaves the
survivors reading like fragments. 345 usable rows out of 2,472.

v4 goes back to the source and asks a different question: give me the answers
that were *already* short. Stack Exchange has plenty - a chemist answering
'why does bleach smell' in two sentences is not writing an essay, and the
community still scores it. Those answers are authentic at 25 words because
they were written at 25 words.

Shape target, taken from the agriculture model that won 82 to 19:

  prompt    the question title alone          (winner: 8 words)
  answer    the whole answer, 12-45 words     (winner: 25 words)

Licence: CC BY-SA. Every row keeps its source URL, scores and per-post licence
in science_v4_attribution.csv, row-for-row.
"""
import os, json, re, time, html, collections
import urllib.request, urllib.parse, gzip
import pandas as pd

OUT = "science_v4_dataset.csv"
ATTRIB = "science_v4_attribution.csv"

# Wider than v2: short answers are rarer per page, so we need more pages and
# more tags to reach volume. Breadth also keeps the set reading as Science
# rather than as chemistry with garnish.
SOURCES = [
    ("chemistry", "everyday-chemistry", 4), ("chemistry", "organic-chemistry", 3),
    ("chemistry", "inorganic-chemistry", 3), ("chemistry", "physical-chemistry", 3),
    ("chemistry", "water", 3), ("chemistry", "acid-base", 3),
    ("chemistry", "electrochemistry", 2), ("chemistry", "analytical-chemistry", 2),
    ("chemistry", "solutions", 2), ("chemistry", "thermodynamics", 2),
    ("chemistry", "polymers", 2), ("chemistry", "materials", 2),

    ("biology", "human-biology", 4), ("biology", "biochemistry", 3),
    ("biology", "genetics", 3), ("biology", "microbiology", 3),
    ("biology", "evolution", 3), ("biology", "botany", 3),
    ("biology", "neuroscience", 2), ("biology", "cell-biology", 2),
    ("biology", "physiology", 2), ("biology", "zoology", 2),

    ("physics", "everyday-life", 4), ("physics", "thermodynamics", 3),
    ("physics", "electromagnetism", 3), ("physics", "fluid-dynamics", 2),
    ("physics", "energy", 2), ("physics", "optics", 3),
    ("physics", "electricity", 2), ("physics", "acoustics", 2),
    ("physics", "material-science", 2),

    ("earthscience", "climate", 3), ("earthscience", "geology", 3),
    ("earthscience", "meteorology", 3), ("earthscience", "oceanography", 2),
    ("earthscience", "atmosphere", 2), ("earthscience", "water", 2),

    ("engineering", "materials", 2), ("engineering", "mechanical-engineering", 2),
    ("engineering", "structural-engineering", 2), ("engineering", "electrical-engineering", 2),
    ("engineering", "civil-engineering", 2),

    ("sustainability", "energy", 2), ("sustainability", "recycling", 2),
    ("sustainability", "water", 2), ("sustainability", "solar", 2),

    ("astronomy", "observational-astronomy", 2), ("astronomy", "solar-system", 2),
    ("astronomy", "stars", 2), ("astronomy", "earth", 2),
]

MIN_Q_SCORE = 1
MIN_A_SCORE = 2          # v2 used 3; short answers score lower simply for being short
MIN_A, MAX_A = 12, 45    # the whole point of v4
Q_MIN, Q_MAX = 4, 16
QUOTA_FLOOR = 6

TAG_RE = re.compile(r"<[^>]+>")
PRE = re.compile(r"<pre>[\s\S]*?</pre>", re.I)
CODE = re.compile(r"<code>([\s\S]*?)</code>", re.I)
WS = re.compile(r"\s+")

IMAGE = re.compile(
    r"\b(like this|as shown|shown (above|below)|see the (image|picture|figure|graph|plot)|"
    r"(image|picture|figure|diagram|graph|table) (above|below)|in the (attached|linked))\b", re.I)
VAGUE = re.compile(r"(\.\.\.|\bi guess\b|\bnot sure\b|\bor something\b|\bi'?m no expert\b|"
                   r"\bprobably\b|\bmaybe\b)", re.I)
THROAT = re.compile(
    r"^(great question|good question|i think|in my opinion|it depends|short answer|"
    r"long answer|first of all|firstly|to be clear|as others have|i agree with|"
    r"welcome to|this is a (nice|good|great|interesting)|interesting question|tl;?dr)\b", re.I)
BROKEN = re.compile(
    r"(:\s*$|\bas follows\b|\bsee (above|below)\b|\b(edit|update)\s*:|"
    r"\bthe following\b|\bfor example\s*$|\bsuch as\s*$|\blike (this|so)\b\s*:?\s*$|"
    r"\bthis (link|answer|post)\b)", re.I)
HOMEWORK = re.compile(
    r"\b(my (homework|assignment|textbook|exam)|prove that|show that|derive the|"
    r"this is a question from|part \(?[abc]\)?\))\b", re.I)
DANGLING = re.compile(
    r"^(therefore|thus|hence|so|however|but|and|also|in contrast|on the other hand|"
    r"conversely|instead|otherwise|moreover|furthermore|besides|then|again|likewise|"
    r"similarly|nevertheless|nonetheless|that said|in (that|this) case|"
    r"for (this|that) reason|in other words|as such|which is why)\b", re.I)
META = re.compile(
    r"^(let'?s|let us|consider|imagine|suppose|think of|to understand|"
    r"we (can|need|should|must|will)|here'?s (how|why|what)|"
    r"the (answer|explanation) (is|lies)|first[,.]|the fact that)\b", re.I)
LATEX = re.compile(r"(\$|\\ce\{|\\frac|\\text|\\mathrm|\\pu\{|\^\{|_\{)")
SUBSTANCE = re.compile(
    r"\b(because|therefore|which means|the reason|caused by|results? (in|from)|"
    r"due to|thanks to|so that|this is why|that is why|owing to|depends on|"
    r"determined by|driven by|comes from|leads? to|allows? .{0,20} to|"
    r"in order to|by .{0,15}ing)\b", re.I)

STOP = set("""a an the and or but if of to in on at for with as is are was were be been
being it its this that these those you your we our they their he she his her i me my
what which who how why when where does do did can could would should will not no yes
there here from by about into over under than then so such very much many more most
some any all one two both each other another same""".split())

QUOTA = {"left": 10 ** 9}


def get(url, tries=3):
    for i in range(tries):
        try:
            r = urllib.request.Request(url, headers={"User-Agent": "research"})
            d = urllib.request.urlopen(r, timeout=60).read()
            try:
                d = gzip.decompress(d)
            except Exception:
                pass
            j = json.loads(d)
            if "quota_remaining" in j:
                QUOTA["left"] = j["quota_remaining"]
            return j
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(2 * (i + 1))


def clean(s):
    s = str(s)
    s = PRE.sub(" ", s)
    s = CODE.sub(lambda m: " " + TAG_RE.sub("", m.group(1)).strip() + " ", s)
    s = TAG_RE.sub(" ", s)
    s = html.unescape(s)
    s = "".join(c if ord(c) < 128 else " " for c in s)
    return WS.sub(" ", s).strip()


def whole_short_answer(text):
    """Keep the answer as written, if it was written short.

    Whole sentences only, throat-clearing removed. If what remains still fits
    the budget we keep it - this is a real answer at its real length, not a
    truncation.
    """
    sents = [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s.strip()]
    while sents and THROAT.match(sents[0]):
        sents.pop(0)
    if not sents:
        return None

    out, n = [], 0
    for s in sents:
        w = len(s.split())
        if out and n + w > MAX_A:
            return None          # the answer was longer than short - let it go
        out.append(s)
        n += w
    r = WS.sub(" ", " ".join(out)).strip()

    if not (MIN_A <= len(r.split()) <= MAX_A):
        return None
    if not r.endswith((".", "!", "?")):
        return None
    if (IMAGE.search(r) or VAGUE.search(r) or BROKEN.search(r)
            or DANGLING.match(r) or META.match(r) or LATEX.search(r)):
        return None
    if not SUBSTANCE.search(r):
        return None
    return r


def content(s):
    return {w for w in re.findall(r"[a-z]+", s.lower()) if w not in STOP and len(w) > 3}


def fetch(site, tag, pages):
    got = []
    for page in range(1, pages + 1):
        if QUOTA["left"] < QUOTA_FLOOR:
            print("    quota floor reached, stopping")
            break
        q = ("https://api.stackexchange.com/2.3/questions?order=desc&sort=votes"
             f"&tagged={urllib.parse.quote(tag)}&site={site}&pagesize=100&page={page}"
             "&filter=withbody")
        d = get(q)
        items = [x for x in d.get("items", [])
                 if x.get("answer_count", 0) > 0 and x.get("score", 0) >= MIN_Q_SCORE]
        if not items:
            break
        ids = ";".join(str(x["question_id"]) for x in items)
        a = (f"https://api.stackexchange.com/2.3/questions/{ids}/answers?order=desc"
             f"&sort=votes&site={site}&pagesize=100&filter=withbody")
        by_q = collections.defaultdict(list)
        for ans in get(a).get("items", []):
            by_q[ans["question_id"]].append(ans)
        for x in items:
            # v2 took only the single best answer. A short good answer often
            # sits below a long accepted one, so consider every answer that
            # cleared the score bar and prefer the shortest that survives.
            for ans in sorted(by_q.get(x["question_id"], []),
                              key=lambda z: -z.get("score", 0))[:4]:
                got.append((site, x, ans))
        print(f"    {site}/{tag} p{page}: +{len(items):<4} quota {QUOTA['left']}", flush=True)
        if not d.get("has_more"):
            break
        time.sleep(0.3)
    return got


def main():
    raw = []
    for site, tag, pages in SOURCES:
        if QUOTA["left"] < QUOTA_FLOOR:
            print(f"    skipping {site}/{tag} - quota")
            continue
        try:
            raw += fetch(site, tag, pages)
        except Exception as e:
            print(f"    ! {site}/{tag}: {type(e).__name__}")

    best = {}
    for site, q, a in raw:
        if a.get("score", 0) < MIN_A_SCORE:
            continue
        title = clean(q.get("title", ""))
        body = clean(q.get("body", ""))
        if not title or HOMEWORK.search(body) or HOMEWORK.search(title):
            continue
        if not title.endswith("?") or not (Q_MIN <= len(title.split()) <= Q_MAX):
            continue

        ans = whole_short_answer(clean(a.get("body", "")))
        if not ans:
            continue

        ca, cq = content(ans), content(title)
        if not ca or not (ca & cq):                       # must be on topic
            continue
        if len(ca & cq) / len(ca) > 0.6:                  # must not parrot the title
            continue

        key = (site, q["question_id"])
        cand = (len(ans.split()), site, q, a, ans)
        if key not in best or cand[0] < best[key][0]:     # prefer the shortest survivor
            best[key] = cand

    rows, attrib = [], []
    for _, (_, site, q, a, ans) in best.items():
        rows.append({"question": clean(q.get("title", "")), "answer": ans})
        attrib.append({"question_url": q.get("link", ""), "answer_id": a.get("answer_id"),
                       "question_score": q.get("score"), "answer_score": a.get("score"),
                       "site": site, "license": a.get("content_license", "CC BY-SA")})

    out, att = pd.DataFrame(rows), pd.DataFrame(attrib)

    if os.path.exists(OUT) and os.path.exists(ATTRIB):
        prev_o, prev_a = pd.read_csv(OUT), pd.read_csv(ATTRIB)
        print(f"  merging {len(prev_o):,} rows from a previous run")
        out = pd.concat([prev_o, out], ignore_index=True)
        att = pd.concat([prev_a, att], ignore_index=True)

    keep = ~out.duplicated(subset=["question"])
    out = out[keep].reset_index(drop=True)
    att = att[keep.values].reset_index(drop=True)
    out.to_csv(OUT, index=False, encoding="utf-8")
    att.to_csv(ATTRIB, index=False, encoding="utf-8")

    qw = out["question"].str.split().str.len()
    aw = out["answer"].str.split().str.len()
    print("\n" + "=" * 56)
    print(f"rows            : {len(out):,}   quota left {QUOTA['left']}")
    print(att.site.value_counts().to_string())
    print(f"question words  : median {qw.median():.0f}  mean {qw.mean():.1f}")
    print(f"answer words    : median {aw.median():.0f}  mean {aw.mean():.1f}  max {aw.max()}")
    print(f"answer score    : median {att.answer_score.median():.0f}  min {att.answer_score.min()}")
    print(f"distinct answers: {out.answer.nunique():,} ({out.answer.nunique()/len(out):.0%})")
    print(f"nulls {out.isna().sum().sum()}")
    print(f"-> {OUT}  /  {ATTRIB}")
    print("=" * 56 + "\n")
    for _, r in out.head(8).iterrows():
        print("  Q:", r["question"])
        print("  A:", r["answer"], "\n")


if __name__ == "__main__":
    main()
