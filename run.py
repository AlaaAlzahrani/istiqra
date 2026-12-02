"""Istiqra (Arabic language research monitor). One entry point for every step:

  Collect (internet + OpenAlex key):  python run.py [from_date]  |  --test  |  --add-fields 28  |  --fresh
  Clean up:     --journals (review page)   --apply-exclusions   --strict on|off
  Read it:      --map   --analyze   --explorer   --site (public website in docs/)
  AI steps (Anthropic key):  --enrich [--limit N]   --enrich-score FILE   --questions [--limit N]

Keys live in .env:  OPENALEX_API_KEY=...   ANTHROPIC_API_KEY=..."""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)                                   # every path in the project is relative to this folder
sys.path.insert(0, os.path.join(HERE, "src"))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")      # Windows consoles default to cp1252
except Exception:
    pass


def needs_sklearn(fn):
    """Run fn, turning a missing scikit-learn or numpy into an install hint instead of a traceback."""
    try:
        return fn()
    except ImportError as e:
        sys.exit("This needs scikit-learn and numpy:  pip install scikit-learn numpy   (%s)" % e)


def build_map(src="output/results.csv", dst="output/map.html"):
    import make_map
    needs_sklearn(lambda: make_map.build(src, dst))
    print("Open it by double-clicking:  " + os.path.join(HERE, dst))


def parse_args():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("since", nargs="?", default="2024-01-01", help="collect papers published from this date")
    p.add_argument("--test", action="store_true", help="quick live test: seed lookups + 100 results, nothing saved")
    p.add_argument("--fresh", action="store_true", help="ignore the checkpoint and start the collection over")
    p.add_argument("--add-fields", metavar="IDS", help="scan only these OpenAlex field ids (e.g. 28) and merge them in")
    p.add_argument("--journals", action="store_true", help="build output/journals_review.html (mark journals Keep/Exclude)")
    p.add_argument("--apply-exclusions", action="store_true", help="remove stop-listed journals from results.csv")
    p.add_argument("--strict", choices=["on", "off"], help="keep only SCIE/SSCI/AHCI journals (needs data/mjl_premium*.csv)")
    p.add_argument("--map", action="store_true", help="rebuild output/map.html")
    p.add_argument("--analyze", action="store_true", help="write output/analysis.md")
    p.add_argument("--explorer", action="store_true", help="rebuild output/explorer.html")
    p.add_argument("--site", action="store_true", help="build the public website into docs/ (GitHub Pages)")
    p.add_argument("--enrich", action="store_true", help="AI summary per paper (Anthropic key)")
    p.add_argument("--enrich-score", metavar="CSV", help="score your blind check of the AI summaries")
    p.add_argument("--questions", action="store_true", help="group papers into questions; write and check answers")
    p.add_argument("--limit", type=int, help="with --enrich/--questions: only this many")
    return p.parse_args()


def set_strict(value):
    import exclusions
    with open(exclusions.STRICT_FILE, "w") as f:
        f.write(value)
    print("strict =", value, "(needs data/mjl_premium*.csv; then run --apply-exclusions and --map)")


def questions_and_explorer(limit):
    import corpus
    import explorer
    import questions
    questions.run(corpus.kept(corpus.load().rows), limit=limit)
    explorer.build()


def main():
    args = parse_args()
    if args.apply_exclusions:
        import exclusions
        exclusions.apply_to_results()
    elif args.strict:
        set_strict(args.strict)
    elif args.journals:
        import journals
        needs_sklearn(journals.build)
    elif args.analyze:
        import analyze
        needs_sklearn(analyze.main)
    elif args.site:
        import website
        needs_sklearn(website.build)
    elif args.explorer:
        import explorer
        needs_sklearn(explorer.build)
    elif args.enrich_score:
        import enrich
        enrich.score(args.enrich_score)
    elif args.enrich:
        import enrich
        needs_sklearn(lambda: enrich.run(limit=args.limit))
        print("Next: python run.py --questions")
    elif args.questions:
        needs_sklearn(lambda: questions_and_explorer(args.limit))
    elif args.map:
        build_map()
    else:
        import live
        live.main(args, build_map)


if __name__ == "__main__":
    main()
