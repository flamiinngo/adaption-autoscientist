# Language adaptation study — protocol

**Aim.** Not a leaderboard score. Two things: understand how adaptation behaves
when you push it at languages, and produce specific, evidenced feedback for
Adaption Labs. Every run is an observation about the platform as well as about
the language.

**Why languages.** Frontier models serve roughly 100 languages well. There are
about 7,000. That gap cannot be closed by scaling, because the training text does
not exist — which makes language the case where adaptation is not merely useful
but the only mechanism available. If adaptation is going to matter in real life,
this is where it matters most.

---

## The hypotheses

Written down before the runs, so the result can disagree with us.

**H1 — Headroom carries over to languages.**
The gain will be larger for Malagasy than for Turkish, because the base model is
weaker in Malagasy. This is the HR-versus-agriculture finding on a new axis. If
it holds, "check the base model first" generalises beyond subject matter.

**H2 — The gain saturates, and the knee is low.**
Win rate will climb from 250 to some point and then flatten. Where the knee sits
is the useful number: it tells anyone building for an underserved language whether
this is a weekend of collection or a year. Prior evidence says low — 1,914 rows
beat 28,066 in earlier runs.

**H3 — Language identification fails on Latin-script low-resource languages.**
Sinhala has its own script and should be identified correctly. Malagasy is Latin
script and may be misread, the way Hausa was reported as Italian and Igbo as
Hungarian. If it is, non-English users cannot be routed or evaluated properly,
which is a serious gap for a platform aimed at global reach.

**H4 — Non-English data will not map to an evaluable category.**
Expect an on-data win rate and no category chart. If so, the platform can train
on these languages but cannot tell you whether the result is any good — which
matters more than it sounds.

**H5 — The quality grade will not predict the win rate.**
Already suspected from earlier runs. Twelve more datapoints turns a suspicion
into a measured relationship.

---

## The recipe — identical every run

No exceptions. The comparison is the whole point.

1. Upload the CSV
2. Confirm `question` → prompt, `answer` → completion
3. Recipe: **Prompt Deduplication only**
4. Blueprint: **skip**
5. Expansion: **skip**
6. AutoScientist → columns: **Original**
7. Model: **All Sizes**

If you deviate on any run, record it in `notes` or the run is not comparable.

---

## What to record for each run

Fill `RESULTS.csv`. The win rate is one column out of many on purpose — the
platform's own reporting is the feedback material.

| Column | Where it comes from | What it is for |
|---|---|---|
| `quality_before` / `quality_after` | evaluate step | H5 |
| `grade_before` / `grade_after` | evaluate step | H5 |
| `percentile_after` | evaluate step | H5 |
| `detected_domain` | evaluate step | H4 |
| `detected_language` | evaluate step | **H3 — record exactly what it says, even when wrong** |
| `model_chosen` | AutoScientist config | which base "All Sizes" selected |
| `credits` | recipe step | cost per experiment |
| `ondata_base` / `ondata_adapted` | Win Rates, left chart | H1, H2 |
| `category_base` / `category_adapted` | Win Rates, right chart | blank if absent — that is H4 evidence |
| `notes` | you | anything surprising, any deviation |

**Record failures and blanks.** A missing category chart is data. A wrong language
label is data. Those are the observations that turn into feedback nobody else can
give them, because nobody else is pushing non-English data through at volume.

---

## Reading it afterwards

**The curve.** Win rate against rows, one line per language. Steep for Malagasy,
flat for Turkish confirms H1. Where each line flattens answers H2.

**The efficiency number.** Rows needed to reach the knee. That is the sentence
people will quote: *"about N rows to make a model usable in a new language."*

**The transfer question, if the first twelve are worth extending.** Adapt on one
language, test on a related one. If related languages lift each other, the cost
per language collapses and the whole problem changes shape.

**The feedback.** Anywhere the platform misidentified, refused to classify, or
declined to evaluate. Written up with the exact dataset and what it reported.

---

## Order to run them

`malagasy_250` and `malagasy_2000` first. If those two differ meaningfully there
is a curve worth completing. If they are identical, the size axis is flat and the
design should change before spending ten more runs.

Then the rest of Malagasy, then Sinhala, then Turkish as the control.
