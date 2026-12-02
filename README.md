# Istiqra (استقراء)

استقراء: تتبّع الجزئيات للوصول إلى القاعدة العامة. (Istiqra is Arabic for induction: following the particulars to reach the general rule.)

Collects recent papers on the Arabic language from Web of Science journals and a hand-built journal list, sorts them into research areas, writes a plain-language summary of each, groups papers that ask the same question, and publishes the result as a website in English and Arabic. The Arabic pages (`docs/ar/`) translate the page text and area names; paper titles, questions and summaries stay in English. Their text lives in `src/arabic.py`.

Website: https://alaaalzahrani.github.io/istiqra/ (Arabic: https://alaaalzahrani.github.io/istiqra/ar/)

## Setup

Python 3.7 or later.

```
pip install -r requirements.txt
```

Put your keys in a `.env` file in this folder (it is git-ignored):

```
OPENALEX_API_KEY=...      # free, from openalex.org
ANTHROPIC_API_KEY=...     # for the AI steps, from console.anthropic.com
```

Download Clarivate's Master Journal List as CSV and save it as `data/mjl.csv`. It may not be redistributed, so it is not in the repo.

## Weekly update

```
python run.py              # collect new papers into output/results.csv
python run.py --enrich     # AI summaries for new papers
python run.py --questions  # group papers into questions, write and check answers
python run.py --site       # build the website into docs/
```

Then commit and push `docs/` and `data/first_seen.json`. The first-seen file records when each paper first appeared, and What's new is built from it. AI results are cached in `data/`, so a rerun only pays for new papers. Any long step can be stopped with Ctrl+C and resumed by running it again.

## Other commands

| Command | What it does |
|---|---|
| `python run.py --test` | 2-minute live check, nothing saved |
| `python run.py --journals` | review page for marking journals Keep or Exclude |
| `python run.py --apply-exclusions` | drop the excluded journals from `results.csv` |
| `python run.py --enrich --limit 50` | summarise only 50 papers, as a cheap trial |
| `python run.py --map`, `--explorer`, `--analyze` | private pages with abstracts, and `output/analysis.md` |
| `python run.py --fresh` | start the collection over, ignoring the checkpoint |

`python run.py --help` lists the rest.

## What you can change

These files are in `data/`:

- `excluded_journals.txt`: journals to drop (the review page writes it)
- `excluded_areas.txt`, `excluded_topics.txt`: areas and keyword groups to drop
- `manual_journals.csv`: trusted journals missing from the Master Journal List
- `seeds.json`: papers the collection must find

The keyword rules for scope, areas, methods and populations are in `src/labeling.py`.

## Publishing

GitHub Pages serves `docs/` from the `main` branch (Settings > Pages > Deploy from a branch > `main`, `/docs`).

## Tests

```
python -m unittest discover -s tests
```

The tests need no keys, network or journal list.

## Limits

- Indexing is checked per journal by ISSN. The Master Journal List does not name the index, so journals only in the Emerging Sources Citation Index can pass; `--strict on` keeps only SCIE/SSCI/AHCI journals (needs `data/mjl_premium*.csv`).
- Keyword rules assign the labels and have not been tested against human coders. `--map` writes a blind sample to `output/label_sample.csv`, and `python src/checks.py scope <file>` scores the rules against your labels.
- The AI reads only abstracts. "Verified" means a second model found every claim in the papers; no person checked it.
- The public site never republishes abstracts.

Paper data: OpenAlex (CC0). Journal list: Clarivate. Code: MIT licence.
