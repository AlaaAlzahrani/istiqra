# Arabic language research monitor

Finds recent research on Arabic (education, learning, processing, linguistics, translation, technology) in **Web of Science–indexed journals**, filters it, and turns it into a readable website: areas → shared questions with verified answers → papers with plain-language summaries, plus an interactive map.

Live site: https://alaaalzahrani.github.io/ · Code: this repository.

## Quick start (Windows PowerShell or any shell)
```
pip install -r requirements.txt
```
1. Put keys in a file named `.env` in this folder (git-ignored):
   ```
   OPENALEX_API_KEY=...        # free, openalex.org
   ANTHROPIC_API_KEY=...       # only for the AI steps, console.anthropic.com
   ```
2. Download the Clarivate **Master Journal List** as CSV to `data/mjl.csv` (not redistributed here).
3. Run, in order (every long step can be stopped with Ctrl+C and resumed by running it again):

| command | what it does |
|---|---|
| `python run.py --test` | 2-minute live check: seed papers + 100 results |
| `python run.py` | collect from OpenAlex, keep WoS journals, filter by relevance → `output/results.csv` |
| `python run.py --journals` | `output/journals_review.html`: mark journals Keep/Exclude, save the download as `data/excluded_journals.txt` |
| `python run.py --apply-exclusions` | drop excluded journals from `results.csv` |
| `python run.py --enrich --limit 50` then `--enrich` | AI question/summary/5-year-old version per paper (cached) |
| `python run.py --questions` | merge papers into questions; write and verify answers (cached) |
| `python run.py --map` / `--analyze` / `--explorer` | private map, `analysis.md`, explorer page |
| `python run.py --site` | public website folder `site/` (no abstracts) |

Other options: `--add-fields 28` (add an OpenAlex field without rescanning), `--fresh` (ignore checkpoint), `--strict on` (only SCIE/SSCI/AHCI journals; needs `data/mjl_premium*.csv`), `--help`.

## What you can edit (plain text, in `data/`)
`excluded_journals.txt` · `excluded_areas.txt` · `excluded_topics.txt` (keyword groups, e.g. politics/health) · `seeds.json` (papers that must be found) · `manual_journals.csv` (journals to trust that are not in the MJL file).

## How it is organised
```
run.py            thin command-line entry (argparse)
src/live.py       everything that needs internet + the OpenAlex key
src/pipeline.py   collect -> whitelist -> relevance -> results.csv (checkpointed)
src/corpus.py     the ONE loader every reader uses: stop-list -> labels -> layout -> topic filter
src/labeling.py   scope (core/adjacent/out), research area, method, population  (keyword rules)
src/topics.py     removes topic groups by keyword + cluster;  src/exclusions.py  journal stop-list + strict WoS rule
src/embedding.py  TF-IDF -> SVD -> UMAP/t-SNE -> K-means with readable labels
src/enrich.py     per-paper AI fields;  src/questions.py  merge, answer, verify;  src/llm.py  the API call
src/make_map.py · explorer.py · journals.py · website.py · analyze.py   outputs
src/util.py · envkeys.py · config.py · whitelist.py · oa.py · relevance.py · checks.py · review_refs.py
tests_*.py        offline tests (no network, no keys): python tests_offline.py, tests_resume.py, tests_enrich.py
```

## Method and limits
- WoS indexing is judged **per journal** (ISSN match against the Master Journal List). That file does not say which index a journal is in, so ESCI-only journals can pass; use the review page or `--strict`.
- Scope, area and topic labels are keyword rules, **not validated** against human coders (`output/label_sample.csv` is a blind sample for you to label; `python src/checks.py scope <file>` scores it).
- AI summaries use only each abstract. "Verified" means a second model checked each claim against the papers, not a person.
- The public site never republishes abstracts.

Paper metadata: OpenAlex (CC0). Journal list: Clarivate. Licence: MIT (see LICENSE).
