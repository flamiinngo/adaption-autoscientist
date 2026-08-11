import urllib.request, urllib.parse, json, html, re, csv, time, sys

DATASET = "ymoslem/Law-StackExchange"
BASE = "https://datasets-server.huggingface.co/rows"
CONFIG = "default"
SPLIT = "train"
CHUNK = 100
SCAN_LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else 5000  # how many rows to scan

# Employment / HR-relevant Law-SE tags
EMP_TAGS = {
    "employment","labor-law","labour-law","employment-contract","wages","salary",
    "overtime","discrimination","harassment","sexual-harassment","termination",
    "wrongful-termination","at-will-employment","non-compete","non-disclosure",
    "unemployment","workplace","working-time","independent-contractor","minimum-wage",
    "employee","employer","hiring","fmla","ada","disability","retaliation","whistleblower",
    "severance","benefits","pension","unions","collective-bargaining","hostile-work-environment",
}

TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"[ \t]+")
NL_RE = re.compile(r"\n{3,}")

def clean(t):
    t = html.unescape(t or "")
    t = t.replace("</p>", "\n\n").replace("<br>", "\n").replace("<br/>", "\n").replace("<br />", "\n")
    t = re.sub(r"</li>", "\n", t)
    t = re.sub(r"<li>", "- ", t)
    t = TAG_RE.sub("", t)
    t = WS_RE.sub(" ", t)
    t = NL_RE.sub("\n\n", t)
    return t.strip()

def fetch(offset, length, tries=4):
    url = f"{BASE}?dataset={urllib.parse.quote(DATASET)}&config={CONFIG}&split={SPLIT}&offset={offset}&length={length}"
    for a in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent":"data-builder"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            if a == tries-1:
                print(f"  [warn] offset {offset} failed: {e}")
                return None
            time.sleep(2*(a+1))

rows_out = []
scanned = 0
offset = 0
while scanned < SCAN_LIMIT:
    length = min(CHUNK, SCAN_LIMIT - scanned)
    data = fetch(offset, length)
    if not data or not data.get("rows"):
        break
    for item in data["rows"]:
        row = item["row"]
        tags = set(t.lower() for t in (row.get("tags") or []))
        if not (tags & EMP_TAGS):
            continue
        answers = row.get("answers") or []
        if not answers:
            continue
        best = max(answers, key=lambda a: a.get("score", 0))
        if best.get("score", 0) < 1:  # require a positively-scored expert answer
            continue
        q = clean(row.get("question_title",""))
        a = clean(best.get("body",""))
        if len(q) < 10 or len(a) < 60:
            continue
        if len(a) > 3500:  # trim extremely long answers
            a = a[:3500].rsplit(" ",1)[0] + " ..."
        rows_out.append((q, a, ",".join(sorted(tags & EMP_TAGS))))
    scanned += len(data["rows"])
    offset += len(data["rows"])
    if len(data["rows"]) < length:
        break
    time.sleep(0.3)
    if scanned % 1000 == 0:
        print(f"  scanned {scanned}, kept {len(rows_out)} ...")

# dedupe by question
seen=set(); dedup=[]
for q,a,t in rows_out:
    k=q.lower()[:120]
    if k in seen: continue
    seen.add(k); dedup.append((q,a,t))

out = "real_hr_employment_qa.csv"
with open(out, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["question","answer","tags"])
    for q,a,t in dedup:
        w.writerow([q,a,t])

print(f"\nScanned {scanned} rows. Kept {len(dedup)} real employment/HR Q&A pairs -> {out}")
if dedup:
    print("\n--- SAMPLE 1 ---")
    print("Q:", dedup[0][0])
    print("A:", dedup[0][1][:400], "...")
    print("tags:", dedup[0][2])
