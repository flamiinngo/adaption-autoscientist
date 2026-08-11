import duckdb, csv, re, statistics
from collections import Counter

c = duckdb.connect()
rows = c.execute("SELECT question, answers FROM 'agri.parquet'").fetchall()

WS = re.compile(r"[ \t]+"); NL = re.compile(r"\n{3,}")
def clean(t):
    t = (t or "").strip()
    t = (t.replace("’","'").replace("‘","'").replace("“",'"').replace("”",'"')
           .replace("–","-").replace("—","-").replace("…","..."))
    t = WS.sub(" ", t); t = NL.sub("\n\n", t)
    return t.strip()

out=[]
for q,a in rows:
    q=clean(q); a=clean(a)
    if chr(0xfffd) in q+a: continue   # drop encoding-error rows
    if len(q) < 10: continue
    if len(a) < 25: continue          # drop only ultra-terse stubs, keep more volume
    if len(a.split()) < 5: continue   # answer must be a real sentence, not a 1-3 word label
    if len(a) > 2000: a = a[:2000].rsplit(" ",1)[0] + " ..."
    out.append((q,a))

# dedupe by question
seen=set(); ded=[]
for q,a in out:
    k=q.lower()[:120]
    if k in seen: continue
    seen.add(k); ded.append((q,a))

with open("agriculture_dataset.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["question","answer"]); w.writerows(ded)

alen=[len(a.split()) for _,a in ded]
print(f"kept {len(ded)} substantive real ag Q&A -> agriculture_dataset.csv")
print(f"answer words: min {min(alen)}, median {int(statistics.median(alen))}, max {max(alen)}")
print("empty:", any(not q or not a for q,a in ded))
bad=sum(1 for q,a in ded if chr(0xfffd) in q+a); print("encoding errors:", bad)
print("\n--- SAMPLES ---")
for q,a in ded[:4]:
    print("Q:", q[:100]); print("A:", a[:200],"\n")
