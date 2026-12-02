# Arabic language research monitor

Collects recent papers about the Arabic language from Web of Science journals, sorts them into research areas, writes a plain-language summary of each, groups papers that ask the same question, and publishes the result as a small website.

Website: https://alaaalzahrani.github.io/arabic-research-monitor/

The site has four pages: a guide (`index.html`), what's new (`new.html`: papers added by each update, and papers by month of publication, grouped by area), an explorer of the shared questions and their checked answers (`explorer.html`), and a map where every paper is a dot placed near papers on similar topics (`map.html`). It also offers `papers.csv` and `questions.json` for download.

## Setup

Python 3.7 or later.

```
pip install -r requirements.txt
```

1. Create a file named `.env` in this folder (it is git-ignored) with your keys:
   ```
   OPENALEX_API_KEY=...      # free, from openalex.org
   ANTHROPIC_API_KEY=...     # only for the AI steps, from console.anthropic.com
   ```
2. Download Clarivate's Master Journal List as CSV and save it as `data/mjl.csv`. It is not included here because it may not be redistributed.

## Running it

Every step goes through `run.py`. Long steps can be stopped with Ctrl+C and resumed by running the same command again.

| Command | What it does |
|---|---|
| `python run.py --test` | 2-minute live check: looks up the seed papers and scans 100 results |
| `python run.py` | collects from OpenAlex, keeps journals on the WoS list or in `data/manual_journals.csv`, applies the relevance rule, writes `output/results.csv` |
| `python run.py --journals` | writes `output/journals_review.html`, where you mark journals Keep or Exclude |
| `python run.py --apply-exclusions` | removes the excluded journals from `results.csv` |
| `python run.py --enrich --limit 50` | AI summary for 50 papers (a cheap trial); drop `--limit` for all |
| `python run.py --questions` | groups papers into questions, writes an answer for each and checks every claim |
| `python run.py --site` | builds the website into `docs/` |
| `python run.py --map`, `--explorer`, `--analyze` | private versions with abstracts, and `output/analysis.md` |

Other options: `--add-fields 28` adds an OpenAlex field without rescanning, `--fresh` ignores the checkpoint, `--strict on` keeps only SCIE/SSCI/AHCI journals (needs `data/mjl_premium*.csv`). See `python run.py --help`.

The AI results are cached in `data/enrich_cache.json` and `data/questions_cache.json`, so a rerun only pays for papers that are new.

To update the site each week: `python run.py`, `--enrich`, `--questions`, `--site`, then commit and push. `data/first_seen.json` records the date each paper first appeared on the site; commit it, because the "Added in recent updates" list on `new.html` is built from it.

## Publishing the website

GitHub Pages serves the `docs/` folder. After `python run.py --site`, commit and push `docs/`. To set it up once: on GitHub open Settings > Pages, choose "Deploy from a branch", branch `main`, folder `/docs`.

## What you can change

Plain-text files in `data/`:

- `excluded_journals.txt`: journals to drop, one name or ISSN per line (the journal review page writes it for you)
- `excluded_areas.txt`: research areas to drop
- `excluded_topics.txt`: keyword groups to drop, such as politics or health (the file explains its format)
- `seeds.json`: papers the collection must find
- `manual_journals.csv`: journals you trust that are missing from the Master Journal List (now the SCImago Linguistics and Language category and Google Scholar's top venues)

The keyword rules for scope, areas, methods and populations are in `src/labeling.py`.

## How the code is organised

```
run.py              command line: one flag per step
src/
  config.py         settings and file locations
  live.py           steps that need the internet (test, collect, add fields)
  pipeline.py       collect -> journal whitelist -> relevance rule -> results.csv, with checkpoints
  openalex.py       OpenAlex client and helpers for its records
  whitelist.py      the Master Journal List, looked up by ISSN
  relevance.py      the rule for "is this paper about the Arabic language?"
  corpus.py         loads results.csv the same way for every page: stop-list, labels, layout, topic filter
  labeling.py       keyword rules: scope, research area, method, population
  exclusions.py     your journal and area stop-lists, strict mode
  topics.py         removes topic groups (politics, history, ...)
  embedding.py      TF-IDF -> SVD -> UMAP or t-SNE layout, K-means clusters with readable labels
  enrich.py         AI fields per paper;  questions.py  grouping, answers and claim checks;  llm.py  the API call
  make_map.py, explorer.py, journals.py, analyze.py, website.py   the pages and the report
  checks.py, review_refs.py   recall and labelling checks
  templates/        the HTML pages, filled with data by the scripts above
tests/              offline tests with a small journal-list fixture
```

## Tests

```
python -m unittest discover -s tests
```

The tests need no keys, no network and no Master Journal List. They cover the collection filters, resuming after Ctrl+C, and the AI step against a fake API.

## Method and limits

- Web of Science indexing is judged per journal, by matching ISSNs against the Master Journal List. That file does not say which index a journal is in, so journals indexed only in the Emerging Sources Citation Index can pass. The journal review page and `--strict` are there for that.
- Scope, area and topic labels come from keyword rules and have not been validated against human coders. `python run.py --map` writes `output/label_sample.csv`, a blind sample for you to label; `python src/checks.py scope <file>` scores the rules against your labels.
- The AI summaries use only each paper's abstract. "Verified" means a second model found every claim of an answer in the papers; no person checked it.
- The public site never republishes abstracts.

Paper metadata: OpenAlex (CC0). Journal list: Clarivate. Code licence: MIT (see LICENSE).
