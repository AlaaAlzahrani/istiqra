"""One runner for everything.   python run.py --help

  Collect (internet + OpenAlex key):  python run.py [from_date]   |  --test  |  --add-fields 28  |  --fresh
  Clean up:       --journals (review page)  --apply-exclusions  --strict on|off
  Read it:        --map  --analyze  --explorer  --site (public website folder)
  AI (Anthropic key): --enrich [--limit N]  --enrich-score FILE  --questions [--limit N]
Keys live in .env:  OPENALEX_API_KEY=...   ANTHROPIC_API_KEY=..."""
import argparse, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")      # Windows consoles default to cp1252
except Exception: pass
os.chdir(HERE); sys.path.insert(0, os.path.join(HERE, "src"))

def need_sklearn(fn):
    """Run fn; if scikit-learn/numpy are missing, say how to install them instead of a traceback."""
    try: return fn()
    except ImportError as e:
        sys.exit("This needs scikit-learn and numpy:  pip install scikit-learn numpy   (" + str(e) + ")")

def build_map(src="output/results.csv", dst="output/map.html"):
    import make_map
    need_sklearn(lambda: make_map.build(src, dst)); print("Open it by double-clicking:  " + os.path.join(HERE, dst))

def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("since", nargs="?", default="2024-01-01", help="collect papers published from this date (default 2024-01-01)")
    p.add_argument("--test", action="store_true", help="quick live test: seed lookups + 100 results, nothing saved")
    p.add_argument("--fresh", action="store_true", help="ignore the checkpoint and start the collection over")
    p.add_argument("--add-fields", metavar="IDS", help="scan only these OpenAlex field ids (e.g. 28) and merge them in")
    p.add_argument("--journals", action="store_true", help="build output/journals_review.html (mark journals Keep/Exclude)")
    p.add_argument("--apply-exclusions", action="store_true", help="remove stop-listed journals from results.csv")
    p.add_argument("--strict", choices=["on", "off"], help="keep only SCIE/SSCI/AHCI journals (needs data/mjl_premium*.csv)")
    p.add_argument("--map", action="store_true", help="rebuild output/map.html")
    p.add_argument("--analyze", action="store_true", help="write output/analysis.md")
    p.add_argument("--explorer", action="store_true", help="rebuild output/explorer.html")
    p.add_argument("--site", action="store_true", help="build the public website into ./site (GitHub Pages)")
    p.add_argument("--enrich", action="store_true", help="AI summary per paper (Anthropic key)")
    p.add_argument("--enrich-score", metavar="CSV", help="score your blind check of the AI summaries")
    p.add_argument("--questions", action="store_true", help="merge papers into questions; write + verify answers")
    p.add_argument("--limit", type=int, help="with --enrich/--questions: only this many")
    return p.parse_args()

def main():
    a = parse_args()
    if a.apply_exclusions:
        import exclusions; exclusions.apply_to_results()
    elif a.strict:
        open("data/strict.txt", "w").write(a.strict); print("strict =", a.strict, "(needs data/mjl_premium*.csv; then --apply-exclusions and --map)")
    elif a.journals:
        import journals; need_sklearn(journals.build)
    elif a.analyze:
        import analyze; need_sklearn(analyze.main)
    elif a.site:
        import website; need_sklearn(website.build)
    elif a.explorer:
        import explorer; need_sklearn(explorer.build)
    elif a.enrich_score:
        import enrich; enrich.score(a.enrich_score)
    elif a.enrich:
        import enrich; need_sklearn(lambda: enrich.run(limit=a.limit)); print("Next: python run.py --questions   then   --explorer")
    elif a.questions:
        import questions, explorer, corpus
        def go():
            questions.run(corpus.kept(corpus.load().rows), limit=a.limit); explorer.build()
        need_sklearn(go)
    elif a.map:
        build_map()
    else:
        import live; live.main(a, build_map)

if __name__ == "__main__":
    main()
