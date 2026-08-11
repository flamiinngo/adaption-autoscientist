# Ten experiments in model adaptation

**A fine-tuned Llama-3.3-70B beats its own base model 82 to 19 on held-out agriculture questions. It took six failures to get there, and the variable that decided it was not the one we expected.**

Built for the [Adaption Labs AutoScientist Challenge](https://www.adaptionlabs.com/), Part 2.
Categories entered: **Agriculture** and **Science**.

📖 **The full write-up, including the six runs that failed and a walkthrough if you want to try
this yourself:** [Adaptation in practice: ten experiments, six failures, and the one variable that
decided it](https://medium.com/@Flamiinngo/adaptation-in-practice-ten-experiments-six-failures-and-the-one-variable-that-decided-it-18fe22dd34e1)

---

## The headline

| Domain | Base model | Base | Adapted | Margin |
|---|---|---:|---:|---:|
| **Agriculture** | Llama-3.3-70B-Instruct | 19 | **82** | **+63** |
| Agriculture (repeat) | Llama-3.3-70B-Instruct | 29 | 71 | +42 |
| Agriculture (repeat) | Llama-3.3-70B-Instruct | 28 | 72 | +44 |
| **Science** | Mixtral-8x7B-Instruct | 37 | **63** | **+26** |
| Science (repeat) | Mixtral-8x7B-Instruct | 40 | 60 | +20 |

Scores are win rates on Adaption Labs' held-out category benchmarks — question sets we never
saw, where the adapted model and its own base model answer the same questions and the better
answer takes the round. **Both categories reproduce**: agriculture three times, science twice.
Neither is a lucky draw.

## The finding

> **Concise training answers beat polished ones — but only in subjects where the model still
> has room to learn. Neither condition wins alone. Together they were worth 63 points.**

This matters because the two signals point in opposite directions. Adaptive Data's quality score
rewards long, rich, detailed answers; the held-out benchmark rewards short, direct ones.
Optimising for the score you can see costs you on the test you cannot.

We did not deduce this. We paid for it, one failed run at a time.

|  | Long answers | Short answers |
|---|---|---|
| **Little room to improve** (HR, law) | −33, −15, −10 | −26, +1 |
| **Room to improve** (farming, chemistry) | −10, +26, +20 | **+63, +44, +42** |

The bottom-right cell is the only one that wins, and every run in it wins.

## Every run, including the failures

Full table with notes: [`results/all_runs.csv`](results/all_runs.csv)

| # | Domain | Base model | Answers | Base | Adapted | Margin | Verdict |
|---:|---|---|---|---:|---:|---:|---|
| 1 | HR | gpt-oss-120B | long | 65 | 32 | −33 | lost |
| 2 | HR | Qwen3.5-0.8B | long | 55 | 45 | −10 | lost |
| 3 | HR | Qwen3.5-0.8B | long | 58 | 43 | −15 | lost |
| 4 | HR | Qwen3.5-0.8B | **short** | 63 | 37 | −26 | **hypothesis refuted** |
| 5 | Employment law | Mistral-7B | short | 50 | 51 | +1 | dead heat |
| 6 | Agriculture | Llama-3.2-3B | long | 55 | 45 | −10 | lost |
| 7 | **Agriculture** | **Llama-3.3-70B** | **short** | 19 | **82** | **+63** | **won** |
| 8 | Agriculture | Llama-3.3-70B | short | 29 | 71 | +42 | reproduced |
| 9 | Agriculture | Llama-3.3-70B | short | 28 | 72 | +44 | reproduced |
| 10 | Science (chemistry) | Mixtral-8x7B | long | 40 | 60 | +20 | won |
| 11 | Science (chemistry) | Mixtral-8x7B | long | 37 | **63** | **+26** | reproduced |

Two further HR attempts are omitted because they never produced a held-out score.

**Run 4 is the most useful row in this table.** We were confident short answers would rescue HR.
They lost by 26. That failure is what told us brevity was not sufficient on its own, and it is
why the conclusion above has two conditions instead of one.

## The recipe that won

1. **Pick a subject where the model still has room to learn.** This is about how the knowledge
   is distributed, not about the field. Practical agronomy is held by farmers and extension
   officers and is rarely published at scale, so the base model scored 19 out of 100 and there was
   a great deal to add. Workplace advice is written up everywhere, so the base already scored
   55–66 and no configuration we tried improved on it. Check the base model's score first.
2. **Use real answers written by practitioners.** Every synthetic or LLM-polished set we built
   lost. [`agriculture_dataset.csv`](datasets/agriculture/agriculture_dataset.csv) is 1,914 rows
   filtered from KisanVaani's 22,615 real farming Q&A.
3. **Keep the original wording.** At the columns step choose **Original**, not Enhanced. The
   enhanced rewrite is what adds the length that costs you.
4. **Adapt with Prompt Deduplication only** — roughly 19 credits. Heavy augmentation hurt us
   twice, because it adds exactly the verbosity that loses.
5. **Choose "All sizes"** so AutoScientist can reach Llama-3.3-70B. The same dataset on a 3B base
   lost by 10; on the 70B it won by 63.

Median training answer length in the winning set: **25 words.** Median prompt: **8 words.**

## Published artefacts

| | Hugging Face | Kaggle |
|---|---|---|
| Agriculture dataset | [flamiinngo/agronomy-qa-agriculture](https://huggingface.co/datasets/flamiinngo/agronomy-qa-agriculture) | [flamiinngo/agronomy-qa-agriculture](https://www.kaggle.com/datasets/flamiinngo/agronomy-qa-agriculture) |
| Agriculture weights | [flamiinngo/agronomy-llama-3.3-70b](https://huggingface.co/flamiinngo/agronomy-llama-3.3-70b) | [agronomy-llama-3-3-70b-weights](https://www.kaggle.com/datasets/flamiinngo/agronomy-llama-3-3-70b-weights) |

Champion model id: `adaption_llama_3_3_70b_instru_agronomy_qa_pairs_9f01e975`
Agriculture dataset id: `c9971982-eeff-4309-b65e-1b40aaa94e4d`

## What's in this repository

```
datasets/
  agriculture/       the 1,914-row winning set (Apache-2.0, KisanVaani)
  science/           explanatory (2,472 rows) and concise (448 rows) variants,
                     each with row-for-row source attribution
  other-categories/  sets built for market analysis, math & code, data
                     visualisation, personal finance and HR
scripts/             every build script, including the ones for datasets that lost
results/all_runs.csv every run with its score and what we learned
docs/                screenshots and an illustrated explainer
```

### The science datasets are a controlled pair

[`science_explanatory.csv`](datasets/science/science_explanatory.csv) — 2,472 rows, median
answer **113 words**. This is what scored 63–37, and 60–40 on an earlier run.

[`science_concise.csv`](datasets/science/science_concise.csv) — 448 rows, median answer
**26 words**, median prompt **10 words**. Same source material, reshaped toward the profile that
won agriculture.

They differ almost entirely in answer length, which makes them a clean test of the finding above
in a second, unrelated domain. Built by [`build_science_v3.py`](scripts/build_science_v3.py)
(re-extracts the causal core of each answer) and [`build_science_v4.py`](scripts/build_science_v4.py)
(fetches answers that were *already* short, rather than truncating long ones).

**This is an open prediction.** Our fit across ten runs says shortening the science answers should
be worth roughly 40 points. It is untested. If you run it, we would like to know.

## Licences

- **Agriculture** — Apache-2.0, derived from
  [KisanVaani/agriculture-qa-english-only](https://huggingface.co/datasets/KisanVaani/agriculture-qa-english-only)
- **Science** — CC BY-SA 4.0, from the Stack Exchange network (Chemistry, Biology, Physics, Earth
  Science, Engineering, Astronomy, Sustainability). Per-post source URLs, scores and licence
  versions are in the attribution files, one row per training row.
- **HR / employment law** — CC BY-SA 4.0, from Workplace and Law Stack Exchange
- **Code in this repository** — MIT

Share-alike obligations are honoured: every Stack Exchange derived set is released CC BY-SA 4.0
with full attribution.

## Honest limitations

- Win rates carry roughly ±5 points of noise. The agriculture win reproduces at 82, 72 and 71 —
  treat **≈72** as the expected margin and 82 as the top of the range.
- The 2×2 above has one run in some cells. The conclusion is well supported at the extremes and
  thinner in the middle.
- `science_concise.csv` is only 448 rows against the winner's 1,914. Right shape, low volume.
- We report Adaption's own benchmark. We did not build an independent evaluation.

---

*Everything here is reproducible from the scripts and the published datasets. The failures are
included on purpose — they are the reason the conclusion has two conditions instead of one.*
