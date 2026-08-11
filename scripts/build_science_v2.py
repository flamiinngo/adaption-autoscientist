"""Science dataset - real expert answers to applied questions.

The first Science attempt used PubMedQA and classified as Medical 74%. The
content was fine; it was the wrong kind of science. This build takes the hard
and applied sciences from Stack Exchange, where every answer is written by a
practitioner and scored by their peers.

The bias throughout is toward science someone can act on - why a reaction runs
away, how a water treatment step actually works, what a soil or sky observation
means - rather than exam theory. Adaption's whole premise is models adapted to
real objectives, so the data should carry real objectives.

Licence: CC-BY-SA. Every row keeps its source URL, scores and per-post licence.
"""
import os, json, re, time, html, collections
import urllib.request, urllib.parse, gzip
import pandas as pd

OUT = "science_v2_dataset.csv"
ATTRIB = "science_v2_attribution.csv"

# (site, tag, pages). Applied first, theory second. Breadth matters as much as
# depth here: seven disciplines keep the set reading as Science rather than as
# any single field, which is what sank the PubMedQA attempt.
SOURCES = [
    ("chemistry", "everyday-chemistry", 3), ("chemistry", "organic-chemistry", 3),
    ("chemistry", "inorganic-chemistry", 3), ("chemistry", "physical-chemistry", 3),
    ("chemistry", "water", 2), ("chemistry", "acid-base", 2),
    ("chemistry", "electrochemistry", 2), ("chemistry", "analytical-chemistry", 2),

    ("biology", "human-biology", 3), ("biology", "biochemistry", 3),
    ("biology", "genetics", 3), ("biology", "microbiology", 3),
    ("biology", "evolution", 3), ("biology", "botany", 2),
    ("biology", "neuroscience", 2), ("biology", "cell-biology", 2),

    ("physics", "everyday-life", 3), ("physics", "thermodynamics", 3),
    ("physics", "electromagnetism", 3), ("physics", "fluid-dynamics", 2),
    ("physics", "energy", 2), ("physics", "optics", 2),
    ("physics", "electricity", 2),

    ("earthscience", "climate", 3), ("earthscience", "geology", 3),
    ("earthscience", "meteorology", 2), ("earthscience", "oceanography", 2),
    ("earthscience", "atmosphere", 2),

    ("engineering", "materials", 2), ("engineering", "mechanical-engineering", 2),
    ("engineering", "structural-engineering", 2), ("engineering", "electrical-engineering", 2),

    ("sustainability", "energy", 2), ("sustainability", "recycling", 2),
    ("sustainability", "water", 2), ("sustainability", "solar", 2),

    ("astronomy", "observational-astronomy", 2), ("astronomy", "solar-system", 2),
    ("astronomy", "stars", 2),
]
MIN_Q_SCORE = 1
MIN_A_SCORE = 3
MIN_A, MAX_A = 45, 125
QUOTA_FLOOR = 6                      # stop before locking ourselves out

TAG_RE = re.compile(r"<[^>]+>")
PRE = re.compile(r"<pre>[\s\S]*?</pre>", re.I)
CODE = re.compile(r"<code>([\s\S]*?)</code>", re.I)
WS = re.compile(r"\s+")

# An answer that points at something the reader cannot see is incomplete.
IMAGE = re.compile(
    r"\b(like this|as shown|shown (above|below)|see the (image|picture|figure|graph|plot)|"
    r"(image|picture|figure|diagram|graph|table) (above|below)|in the (attached|linked))\b", re.I)

VAGUE = re.compile(r"(\.\.\.|\bi guess\b|\bnot sure\b|\bor something\b|\bsomewhat\b|\bi'?m no expert\b)", re.I)

THROAT = re.compile(
    r"^(great question|good question|i think|in my opinion|it depends|short answer|"
    r"first of all|to be clear|as others have|i agree with|welcome to|yes[,.]|no[,.])\b", re.I)

BROKEN = re.compile(
    r"(:\s*$|\bas follows\b|\bsee (above|below)\b|\b(edit|update)\s*:|"
    r"\blike (this|so)\b\s*:?\s*$|\bthis (link|answer|post)\b)", re.I)

# Homework and pure-theory tells - we want questions with a real-world referent.
HOMEWORK = re.compile(
    r"\b(my (homework|assignment|textbook|exam)|prove that|show that|derive the|"
    r"this is a question from|part \(?[abc]\)?\))\b", re.I)

# Some sign the answer is grounded in a mechanism or a measurable thing.
SUBSTANCE = re.compile(
    r"\b(because|therefore|which means|the reason|caused by|results? (in|from)|"
    r"due to|mechanism|reaction|energy|temperature|pressure|concentration|"
    r"process|occurs|produces?|depends on|effect)\b", re.I)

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


def core(text, lo=MIN_A, hi=MAX_A):
    """Drop empty openers, then take whole sentences up to the budget."""
    sents = re.split(r"(?<=[.!?])\s+", text)
    while sents and THROAT.match(sents[0]):
        sents.pop(0)
    out, n = [], 0
    for s in sents:
        w = len(s.split())
        if n + w > hi and out:
            break
        out.append(s)
        n += w
    r = " ".join(out).strip()
    return r if lo <= len(r.split()) <= hi else None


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
            answers = by_q.get(x["question_id"], [])
            if answers:
                best = max(answers, key=lambda z: (z.get("is_accepted", False), z.get("score", 0)))
                got.append((site, x, best))
        print(f"    {site}/{tag} p{page}: +{len(items):<4} quota {QUOTA['left']}", flush=True)
        if not d.get("has_more"):
            break
        time.sleep(0.35)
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

    rows, attrib, seen = [], [], set()
    for site, q, a in raw:
        key = (site, q["question_id"])
        if key in seen:
            continue
        seen.add(key)

        if a.get("score", 0) < MIN_A_SCORE:
            continue

        title, body = clean(q.get("title", "")), clean(q.get("body", ""))
        ans = clean(a.get("body", ""))
        if not title or not ans or HOMEWORK.search(body) or HOMEWORK.search(title):
            continue

        ans = core(ans)
        if not ans:
            continue
        if IMAGE.search(ans) or VAGUE.search(ans) or BROKEN.search(ans):
            continue
        if not SUBSTANCE.search(ans):                # must explain, not just assert
            continue
        if not ans.rstrip().endswith((".", "!", "?")):
            continue

        question = WS.sub(" ", f"{title} {' '.join(body.split()[:40])}".strip())
        if len(question.split()) < 8:
            continue

        rows.append({"question": question, "answer": ans})
        attrib.append({"question_url": q.get("link", ""), "answer_id": a.get("answer_id"),
                       "question_score": q.get("score"), "answer_score": a.get("score"),
                       "site": site, "license": a.get("content_license", "CC BY-SA")})

    out, att = pd.DataFrame(rows), pd.DataFrame(attrib)

    # Accumulate across runs: the API quota is a daily budget, so a build may
    # have to be finished tomorrow. Earlier rows are kept and deduped.
    if os.path.exists(OUT) and os.path.exists(ATTRIB):
        prev_o, prev_a = pd.read_csv(OUT), pd.read_csv(ATTRIB)
        print(f"  merging {len(prev_o):,} rows from the previous run")
        out = pd.concat([prev_o, out], ignore_index=True)
        att = pd.concat([prev_a, att], ignore_index=True)

    out = out.drop_duplicates(subset=["question"])
    att = att.loc[out.index].reset_index(drop=True)
    out = out.reset_index(drop=True)
    out.to_csv(OUT, index=False, encoding="utf-8")
    att.to_csv(ATTRIB, index=False, encoding="utf-8")

    aw = out["answer"].str.split().str.len()
    print(f"\n{'='*52}")
    print(f"rows            : {len(out):,}   quota left {QUOTA['left']}")
    print(att.site.value_counts().to_string())
    print(f"answer words    : median {aw.median():.0f}  mean {aw.mean():.1f}")
    print(f"answer score    : median {att.answer_score.median():.0f}  min {att.answer_score.min()}")
    print(f"distinct answers: {out.answer.nunique():,} ({out.answer.nunique()/len(out):.0%})")
    print(f"nulls {out.isna().sum().sum()}  non-ascii "
          f"{sum(any(ord(c) > 127 for c in str(v)) for v in out.values.ravel())}")
    print(f"-> {OUT}\n")
    for _, r in out.head(3).iterrows():
        print("  Q:", r["question"][:120])
        print("  A:", r["answer"][:210], "\n")


if __name__ == "__main__":
    main()
