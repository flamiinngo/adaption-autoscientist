"""Language adaptation study: how little data makes a model usable in a language?

Frontier models serve roughly 100 languages well. There are about 7,000. You
cannot scale out of that, because the text does not exist - which makes language
the case where adaptation is not merely useful but the only mechanism available.

The question this measures:

    How many rows does it take to move a model in a language it currently
    handles badly, and does that number depend on how badly it handles it?

Design. Three languages chosen to span base-model competence, four dataset sizes
each, everything else held constant:

    Plateau Malagasy   ~25M speakers, very low resource, Latin script
    Sinhala            ~17M speakers, low resource, own script
    Turkish            ~85M speakers, reasonably well served - the control

    250 / 500 / 1000 / 2000 rows

Twelve datasets, twelve runs, one variable moving at a time. If the curve climbs
steeply for Malagasy and stays flat for Turkish, that is the headroom finding
from HR versus agriculture, reproduced on a different axis and quantified.

Source: CohereForAI/aya_dataset - human-written prompts and completions, not
machine translation, Apache-2.0.

Shape target is taken from the agriculture run that won 82-19: short prompts,
short answers. Rows are drawn to that shape first, then subsampled to each size,
so the size bins differ only in count.
"""
import os
import pandas as pd
from huggingface_hub import hf_hub_download

LANGS = {
    "malagasy": "Plateau Malagasy",
    "sinhala": "Sinhala",
    "turkish": "Turkish",
}
SIZES = [250, 500, 1000, 2000]

A_LO, A_HI = 12, 60
Q_LO, Q_HI = 3, 20
SEED = 17
OUTDIR = "language_study"


def main():
    tok = open(os.path.expanduser("~/hf_token.txt")).read().strip()
    path = hf_hub_download("CohereForAI/aya_dataset",
                           "data/train-00000-of-00001.parquet",
                           repo_type="dataset", token=tok)
    d = pd.read_parquet(path)
    d["question"] = d.inputs.astype(str).str.strip()
    d["answer"] = d.targets.astype(str).str.strip()
    d["aw"] = d.answer.str.split().str.len()
    d["pw"] = d.question.str.split().str.len()

    os.makedirs(OUTDIR, exist_ok=True)
    manifest = []

    for slug, lang in LANGS.items():
        pool = d[(d.language == lang)
                 & d.aw.between(A_LO, A_HI)
                 & d.pw.between(Q_LO, Q_HI)
                 & (d.answer.str.len() > 0)].copy()

        # human originals ahead of re-annotations, then deduplicate on question
        pool["orig"] = (pool.annotation_type == "original-annotations").astype(int)
        pool = (pool.sort_values("orig", ascending=False)
                    .drop_duplicates(subset=["question"])
                    .reset_index(drop=True))

        # one shuffled ordering per language, so each size bin is a strict
        # subset of the next - the bins differ in count and nothing else
        pool = pool.sample(frac=1, random_state=SEED).reset_index(drop=True)

        print(f"\n{lang}: {len(pool):,} usable rows "
              f"(prompt {pool.pw.median():.0f}w, answer {pool.aw.median():.0f}w, "
              f"{pool.orig.mean()*100:.0f}% original)")

        for n in SIZES:
            if len(pool) < n:
                print(f"   {n:>5} rows - SKIPPED, only {len(pool)} available")
                continue
            sub = pool.head(n)[["question", "answer"]]
            fn = f"{OUTDIR}/{slug}_{n}.csv"
            sub.to_csv(fn, index=False, encoding="utf-8")
            manifest.append({"language": lang, "slug": slug, "rows": n, "file": fn,
                             "prompt_median": int(sub.question.str.split().str.len().median()),
                             "answer_median": int(sub.answer.str.split().str.len().median())})
            print(f"   {n:>5} rows -> {fn}")

    m = pd.DataFrame(manifest)
    m["base_score"] = ""      # fill in from the dashboard after each run
    m["adapted_score"] = ""
    m["margin"] = ""
    m["model"] = ""
    m.to_csv(f"{OUTDIR}/RESULTS.csv", index=False)

    print("\n" + "=" * 58)
    print(f"{len(m)} datasets written to {OUTDIR}/")
    print(f"Record each run in {OUTDIR}/RESULTS.csv as the scores come back.")
    print("=" * 58)
    print(m[["language", "rows", "prompt_median", "answer_median"]].to_string(index=False))


if __name__ == "__main__":
    main()
