# Adapting five languages: what we found

**Five languages, 250 rows each, one source, identical settings. Three runs beat their
base model by +23 to +39. Two lost. The split tracks the configuration the platform
chose automatically — not the language, the script, the resource level, or the data.**

Run by flamiinngo, August 2026, on Adaption Labs' AutoScientist and Adaptive Data.
Every claim below carries a dataset ID and a model ID. Raw record: `RESULTS.csv`.

---

## Why languages

Frontier models serve roughly 100 languages well. There are about 7,000. That gap
cannot be closed by scaling, because the training text does not exist — which makes
language the case where adaptation is not merely useful but the only available
mechanism. If adaptation matters anywhere, it matters most here.

## Method

Source: `CohereForAI/aya_dataset` — human-written prompts and completions, Apache-2.0,
no machine translation.

Five languages spanning resource levels, filtered identically to a short-answer shape,
250 rows each:

| Language | Resource level | Script | Prompt | Answer |
|---|---|---|---|---|
| Portuguese | very high | Latin | 10w | 30w |
| Turkish | high | Latin | 6w | 34w |
| Sinhala | low | own abugida | 7w | 31w |
| Plateau Malagasy | very low | Latin | 11w | 21w |
| Somali | very low | Latin | 9w | 24w |

Identical path for every run: no translation, no blueprint, Prompt Deduplication only,
Original columns, All Sizes. Hypotheses were written down before the runs (`PROTOCOL.md`)
so results could disagree with us. Two of them did.

---

## The headline result

| Language | Resource | Model assigned | Recipe assigned | On-data | General | Margin |
|---|---|---|---|---|---|---|
| Sinhala | low | Scout-17B | 3ep r60 4 layers | 44→56 | 31→70 | **+39** |
| Turkish | high | Scout-17B | 3ep r64 10 layers | 36→64 | 34→67 | **+33** |
| Malagasy | very low | Scout-17B | 3ep r64 4 layers | 45→55 | 39→62 | **+23** |
| Portuguese | very high | 70B | 1ep r8 2 layers | 55→**45** | 50→50 | **0** |
| Somali | very low | 70B | 1ep r8 2 layers | 54→**46** | 55→**45** | **−10** |

Every run on Llama-4-Scout-17B won. Both runs on Llama-3.3-70B failed. Portuguese — the
best-resourced language in the study — went **backwards on its own data**.

The user does not choose the model or the recipe, is not told they differ between runs,
and cannot reliably override them.

**Why this matters commercially.** Somebody arriving with Somali data sees −10 and
concludes adaptation does not work for their language. It was not their language and
not their data: Sinhala, a comparably low-resource language, got +39 through the
identical pipeline. They have no way to discover that.

### The limitation, stated plainly

Model and recipe are confounded. Both failures got 1 epoch, rank 8, two target layers —
barely any adaptation. This may be "the 70B resists adaptation" or "those runs were
under-trained". Five runs cannot separate them, and we do not claim to.

Either reading supports the same conclusion: **automatic configuration decided the
outcome, and it was wrong in two runs out of five.**

---

## Findings that hold

### 1. Language identification degrades with resource level on Latin script

| Language | Script | Identified as |
|---|---|---|
| Sinhala | own | **Sinhala 100%** |
| Turkish | Latin | Turkish 96% · English 2% · **Hungarian 2%** |
| Portuguese | Latin | Portuguese · Galician · Spanish |
| Malagasy | Latin | Malagasy 68% · English 10% · **Esperanto 6%** |
| Somali | Latin | **Somali 38%** · English 26% · Turkish 4% |
| Hausa (earlier run) | Latin | reported as **Italian** |
| Igbo (earlier run) | Latin | reported as **Hungarian** |

A distinctive script is identified perfectly regardless of resource level. Latin-script
accuracy falls with resource level, to 38% for Somali — where the system is more unsure
than sure about the language it is about to grade, route and train on.

Where the classifier is confident, its errors are plausible neighbours (Galician,
Spanish). Where it is not, they are arbitrary — Esperanto, Hungarian. Hungarian recurs
as a false positive across unrelated languages.

**On the same Somali screen, the auto-generated description states confidently that the
data is "in the Somali language"** while the classifier reports 38%. Two components of
the same system disagree about the same file, and the weaker one drives routing.

### 2. The quality grade tracks language resource level, not data quality

Same source, same filter, same shape. Only the language differs.

| Language | Resource | Quality before → after | Grade | Relative gain |
|---|---|---|---|---|
| Portuguese | very high | 6.0 → 7.1 | C → **B** | +18% |
| Turkish | high | 5.0 → 7.1 | C → **B** | +42% |
| Malagasy | very low | 5.0 → 6.9 | C → C | +38% |
| Sinhala | low | 5.0 → 6.8 | D → C | +36% |
| Somali | very low | 5.0 → 6.6 | D → C | +32% |

The two well-resourced languages reach B. The three low-resource ones cap at C. Final
scores order almost exactly by resource level.

Portuguese makes it sharper: **the smallest improvement in the study, and the best
grade**, because it alone started at 6.0 while every other dataset was pinned at exactly
5.0. The grade rewards where your language starts, not what your data does.

A developer working in Malagasy sees a permanent C and concludes their data is poor. It
is not. The same classifier that read their file as 68% Malagasy with a side of
Esperanto is grading its quality.

### 3. Enhancement fabricates content in low-resource languages

From `malagasy_250`, dataset `b14b8914-36bc-4d9f-b120-10478a1a87e0`, columns step:

**Question:** *Inona izany totoim-bitana?*

**Original answer:** a person who is accident-prone, who keeps meeting misfortune.

**Enhanced answer:** an explanation of **binary digits** — 0s and 1s, `01000001`,
processors, digital storage.

Not an embellishment. A confident, well-formatted explanation of something else
entirely. In the same dataset, a four-sentence note on preparing ravintsara became a
full article with dosages, contraindications for pregnant women and infants, and a
warning section — **medical guidance nobody wrote and nobody checked**, generated into
a language with few reviewers able to catch it.

The enhanced version is graded higher.

### 4. Augmentation cannot be set to zero

At the AutoScientist augmentation step the sliders could not be reduced to zero, so a
250-row run could not stay at 250 rows. This makes controlled small-data experiments
impossible — awkward for a platform whose own guidance concerns data-volume thresholds,
and it invalidated the size axis of this study.

Worth noting the platform's stated claim — 20,000+ datapoints gives +16 win rate — did
not hold in earlier work by the same author: a 28,066-row dataset lost by 33; a
1,914-row dataset won by 63.

### 5. Model and recipe change silently between runs

Five runs, two base models, four distinct recipes:

- Portuguese, Somali: **Llama-3.3-70B**, 1 epoch, rank 8, `q_proj,v_proj`
- Malagasy, Sinhala: **Llama-4-Scout-17B**, 3 epochs, rank 60–64, 4 layers
- Turkish: **Llama-4-Scout-17B**, 3 epochs, rank 64, **10 layers** including MoE and
  feed-forward

Nothing on screen indicates the configuration has changed from a previous run. Two runs
a user would naturally compare can differ in model family, parameter count, epochs, rank
and target layers.

Ranks of 60 and alphas of 119 suggest values computed per dataset rather than selected
from presets, so no two runs are ever quite identical.

### 6. Domain assignment is unstable

One source dataset, five languages, four different domains:

Malagasy → **Language 40%** · Sinhala → **History 18%** · Turkish → **Medical 16%** ·
Somali → **Religion 38%** · Portuguese → **History 26%**

Top-domain confidence ranges from 16% to 40%. Nothing flags that the assignment is
low-confidence.

---

## Hypotheses that were refuted

Recorded because they constrain what can be claimed.

**Recipe allocation favours well-resourced languages.** Refuted. Turkish received ten
target layers and Malagasy four, which looked like a resource-level effect. Portuguese —
the best-resourced language in the study — then received the lightest recipe of all: two
layers, rank 8, one epoch. Recipe tracks dataset size, not language.

**Domain misassignment sends you to the wrong benchmark.** Refuted. Despite domains being
reported as Medical, Religion, History and Language, **all five runs were evaluated on
General**. The instability in finding 6 is real; the harm we predicted from it is not.

**Adaptation gain scales with headroom, in languages.** Not supported. Gains showed no
clean relationship with resource level. With model and recipe varying underneath, the
language comparison is not interpretable — which is the study's main limitation.

---

## Suggestions

1. **Show the configuration, and flag when it changes.** A user comparing two runs cannot
   currently see that the base model changed. This is the single cheapest fix with the
   largest effect on trust.
2. **Warn on low-confidence language identification.** Below some threshold — 38% Somali
   is well below any sensible one — say so rather than proceeding silently.
3. **Do not offer enhancement or augmentation where identification confidence is low.**
   Generating 19,872 rows into a language the system cannot reliably identify is how the
   Malagasy fabrication scales.
4. **Calibrate quality grades within language, or state that they are not comparable
   across languages.** As it stands the grade tells a low-resource developer their data
   is bad when it is not.
5. **Allow augmentation to be set to zero.**
6. **Surface the base model's score before the user builds a dataset.** The most useful
   number in any of this work has consistently been how well the base already does.

---

## Reproducing this

`build_language_study.py` regenerates all five datasets from Aya with a fixed seed.
`PROTOCOL.md` has the pre-registered hypotheses and the exact click path.
`RESULTS.csv` has every recorded field, including the runs that failed.

| Language | Dataset ID | Model ID |
|---|---|---|
| Malagasy | `b14b8914-36bc-4d9f-b120-10478a1a87e0` | `adaption_llama_4_scout_17b_16_malagasy_qa_pairs_da75b53d` |
| Sinhala | `c91928b7-3fd0-4d1f-96ff-d0289ec14ecc` | `adaption_llama_4_scout_17b_16_sinhala_qa_pairs_02d8d262` |
| Turkish | `5778a2b6-ef73-4e36-b260-18d5534388c9` | `adaption_llama_4_scout_17b_16_turkish_qa_pairs_61ee344e` |
| Portuguese | `bd374833-79ae-4a05-9576-3a93e15aef42` | `adaption_llama_3_3_70b_instru_pt_br_qa_pairs_efa5bd49` |
| Somali | `b9bb442b-2474-4050-bfa8-876623d819f6` | `adaption_llama_3_3_70b_instru_somali_qa_pairs_a9c2f41d` |

Data: `CohereForAI/aya_dataset`, Apache-2.0. Derived datasets released under the same terms.
