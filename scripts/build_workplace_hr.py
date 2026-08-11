import py7zr, os, html, re, csv, xml.etree.ElementTree as ET

# 1) Extract Posts.xml only
if not os.path.exists("Posts.xml"):
    print("extracting Posts.xml ...")
    with py7zr.SevenZipFile("workplace.7z","r") as z:
        z.extract(targets=["Posts.xml"])
print("Posts.xml size:", round(os.path.getsize("Posts.xml")/1e6,1),"MB")

# HR / workplace-practice relevant tags (Workplace SE is broadly HR, but focus on the HR-core)
HR_TAGS = {
    "management","hr","hiring","interviewing","job-search","salary","compensation",
    "performance","performance-reviews","promotion","termination","firing","layoff",
    "onboarding","new-job","resignation","career-development","professional-development",
    "colleagues","team","teamwork","communication","conflict","professionalism",
    "work-environment","company-culture","remote-work","work-life-balance","benefits",
    "contract","employment","recruitment","references","feedback","managing","leadership",
    "harassment","discrimination","workplace-bullying","ethics","motivation","training",
}

TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"[ \t]+")
NL_RE = re.compile(r"\n{3,}")
TAGSPLIT = re.compile(r"<([^>]+)>")

def clean(t):
    t = html.unescape(t or "")
    t = re.sub(r"</p\s*>","\n\n",t,flags=re.I)
    t = re.sub(r"<br\s*/?>","\n",t,flags=re.I)
    t = re.sub(r"</li\s*>","\n",t,flags=re.I)
    t = re.sub(r"<li\s*>","- ",t,flags=re.I)
    t = re.sub(r"</?h[1-6][^>]*>","\n",t,flags=re.I)
    t = TAG_RE.sub("",t)
    t = (t.replace("’","'").replace("‘","'").replace("“",'"')
           .replace("”",'"').replace("–","-").replace("—","-")
           .replace("…","...").replace(" "," "))
    t = WS_RE.sub(" ",t); t = NL_RE.sub("\n\n",t)
    return t.strip()

questions = {}   # id -> (title, tagset, score)
answers = {}     # parentid -> (best_score, body)

n=0
for event, el in ET.iterparse("Posts.xml", events=("end",)):
    if el.tag != "row":
        el.clear(); continue
    n += 1
    pt = el.get("PostTypeId")
    if pt == "1":  # question
        tags = set(t for t in (el.get("Tags","") or "").split("|") if t)
        questions[el.get("Id")] = (el.get("Title","") or "", tags, int(el.get("Score",0) or 0))
    elif pt == "2":  # answer
        pid = el.get("ParentId")
        sc = int(el.get("Score",0) or 0)
        prev = answers.get(pid)
        if prev is None or sc > prev[0]:
            answers[pid] = (sc, el.get("Body","") or "")
    el.clear()
    if n % 100000 == 0:
        print(f"  parsed {n} posts ...")
print("total posts:", n, "| questions:", len(questions), "| answered:", len(answers))

# Workplace SE is entirely HR/workplace-practice, so accept ALL well-answered questions.
# Use the HR_TAGS set only to pick a readable category label.
rows=[]
for qid,(title,tags,qscore) in questions.items():
    ans = answers.get(qid)
    if not ans:
        continue
    ascore, body = ans
    if ascore < 5:          # require a solidly upvoted expert answer
        continue
    q = clean(title); a = clean(body)
    if len(q) < 12 or len(a) < 100:
        continue
    if len(a) > 3000:
        a = a[:3000].rsplit(" ",1)[0]+" ..."
    label = ",".join(sorted(tags & HR_TAGS)) or (sorted(tags)[0] if tags else "workplace")
    rows.append((label, q, a, ascore))

# sort by answer score (best content first), dedupe by question
rows.sort(key=lambda r: -r[3])
seen=set(); out=[]
for tg,q,a,sc in rows:
    k=q.lower()[:120]
    if k in seen: continue
    seen.add(k); out.append((tg,q,a))

with open("workplace_hr_qa.csv","w",newline="",encoding="utf-8") as f:
    w=csv.writer(f); w.writerow(["category","question","answer"])
    w.writerows(out)

print("kept HR/workplace Q&A pairs:", len(out))
bad=sum(1 for _,q,a in out if "�" in q+a)
print("encoding-error rows:", bad)
print("\n--- SAMPLES ---")
for tg,q,a in out[:3]:
    print("Q:", q[:110])
    print("A:", a[:240].replace("\n"," "),"...")
    print("tags:", tg,"\n")
