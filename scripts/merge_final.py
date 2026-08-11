import csv

rows = []  # (category, question, answer)

# 1) Original concise HR-practice seed (covers onboarding, performance, comp, employee relations)
with open("hr_seed_dataset.csv", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        q = (r.get("question") or "").strip()
        a = (r.get("answer") or "").strip()
        cat = (r.get("category") or "HR Practice").strip()
        if q and a:
            rows.append((cat, q, a))
seed_n = len(rows)

# 2) Real expert employment/HR Q&A from Law-StackExchange (real legal depth)
with open("real_hr_employment_qa.csv", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        q = (r.get("question") or "").strip()
        a = (r.get("answer") or "").strip()
        if len(q) < 12 or len(a) < 80:
            continue
        rows.append(("Employment Law", q, a))
real_n = len(rows) - seed_n

# dedupe by question
seen=set(); out=[]
for cat,q,a in rows:
    k=q.lower()[:120]
    if k in seen: continue
    seen.add(k); out.append((cat,q,a))

with open("hr_winning_dataset.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["category","question","answer"])
    w.writerows(out)

# stats
import statistics
alen = [len(a.split()) for _,_,a in out]
print(f"seed (concise HR practice): {seed_n}")
print(f"real (Law-SE employment):   {real_n}")
print(f"final combined (deduped):   {len(out)} rows -> hr_winning_dataset.csv")
print(f"answer length words: min {min(alen)}, median {int(statistics.median(alen))}, max {max(alen)}")
