"""Journal review page:  python run.py --journals  ->  output/journals_review.html (+ .csv)

Open the page and mark journals Keep or Exclude (your marks are remembered in the browser). Then press
"Download excluded_journals.txt", save it as data/excluded_journals.txt (it keeps your earlier exclusions),
and run  --apply-exclusions,  --map  and  --explorer."""
import collections

import config
import corpus
import exclusions
import util
from util import norm_issn


def journal_summary(name, issn, papers, premium_issns):
    years = sorted({r["year"] for r in papers if r["year"]})
    examples = [r["title"][:110] for r in sorted(papers, key=lambda r: r["scope"] != "core")[:3]]   # core first
    return {"name": name, "issn": issn, "n": len(papers),
            "core": sum(r["scope"] == "core" for r in papers),
            "cats": (papers[0].get("wos_categories") or "")[:70],
            "years": "-".join([years[0], years[-1]]) if years else "",
            "ex": examples,
            "areas": [a for a, _ in collections.Counter(r["area"] for r in papers).most_common(2)],
            "tier": ("premium" if norm_issn(issn) in premium_issns else "other") if premium_issns else ""}


def build(path=config.RESULTS, out_html="output/journals_review.html"):
    rows = corpus.kept(corpus.load(path).rows)
    by_journal = collections.defaultdict(list)
    for r in rows:
        by_journal[(r["journal"], r["issn"])].append(r)
    premium_issns, _ = exclusions.premium()
    journals = [journal_summary(name, issn, papers, premium_issns) for (name, issn), papers in by_journal.items()]
    journals.sort(key=lambda j: -j["n"])

    already_excluded = util.read_list(exclusions.JOURNALS_FILE)
    page = util.template("journals.html").replace("__DATA__", util.json_for_html(journals))
    util.write_text(out_html, page.replace("__OLD__", util.json_for_html(already_excluded)))
    util.write_csv(out_html.replace(".html", ".csv"),
                   [{"journal": j["name"], "issn": j["issn"], "papers": j["n"], "core": j["core"], "tier": j["tier"],
                     "wos_categories": j["cats"]} for j in journals])
    print("%d journals (%d papers) -> %s" % (len(journals), len(rows), out_html))


if __name__ == "__main__":
    build()
