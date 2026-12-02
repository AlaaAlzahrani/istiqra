"""Independent checks of the collection and the labels.
Usage: python src/checks.py seeds | compliance | branches | review <dois.txt> | labels <labels.csv> | scope <label_sample.csv>"""
import sys

import config
import labeling
import util
import whitelist
from util import norm_doi, norm_issn


def results():
    return util.read_csv(config.RESULTS)


def seeds():
    """Did the collection find every seed paper?"""
    found = {r["doi"] for r in results()}
    for seed in util.load_json(config.SEEDS):
        print(seed["doi"], "RETRIEVED" if seed["doi"] in found else "MISSED", "|", seed["journal"])


def compliance():
    """Is every output journal in the MJL file (or in your manual list)?"""
    mjl = whitelist.build_index(whitelist.load(config.MJL_CSV))
    manual = whitelist.build_index(whitelist.load_manual(config.MANUAL_CSV))
    rows = results()
    bad = [r["doi"] for r in rows if norm_issn(r["issn"]) not in mjl and norm_issn(r["issn"]) not in manual]
    manual_only = [r["doi"] for r in rows if norm_issn(r["issn"]) not in mjl and norm_issn(r["issn"]) in manual]
    print("%d/%d output ISSNs found in MJL file" % (len(rows) - len(bad) - len(manual_only), len(rows)))
    print("%d from MANUAL_OVERRIDE journals (not verified as WoS): %s" % (len(manual_only), manual_only))
    print("violations:", bad)


def review(path):
    """Recall against a list of DOIs from independent reviews (see review_refs.py)."""
    found = {r["doi"] for r in results()}
    with open(path) as f:
        refs = [norm_doi(line) for line in f if line.strip()]
    hits = [d for d in refs if d in found]
    print("recall %d/%d = %.1f%%" % (len(hits), len(refs), 100.0 * len(hits) / max(1, len(refs))))
    print("missed:", [d for d in refs if d not in found])


def kappa(a, b):
    """Cohen's kappa for two equal-length label lists."""
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b)) / n
    expected = sum((a.count(c) / n) * (b.count(c) / n) for c in set(a) | set(b))
    return (observed - expected) / (1 - expected) if expected < 1 else 1.0


def labels(path):
    """Domain labels against yours. path: CSV with doi and 0/1 columns education, processing, learning, linguistics."""
    rows = results()
    labeling.annotate(rows)
    predicted = {r["doi"]: set(r["domains"].split("|")) for r in rows}
    human = [h for h in util.read_csv(path) if norm_doi(h["doi"]) in predicted]
    for domain in ["education", "processing", "learning", "linguistics"]:
        a = [int(h[domain]) for h in human]
        b = [int(domain in predicted[norm_doi(h["doi"])]) for h in human]
        print(domain, "n=", len(a), "kappa=", round(kappa(a, b), 3))


def scope(path):
    """Scope rules against your blind labels in label_sample.csv. Needs output/results_labeled.csv."""
    column = "my_scope(core/adjacent/out)"
    predicted = {norm_doi(r["doi"]): r["scope"] for r in util.read_csv("output/results_labeled.csv")}
    human = [r for r in util.read_csv(path) if r.get(column, "").strip()]
    a = [r[column].strip().lower() for r in human]
    b = [predicted.get(norm_doi(r["doi"]), "?") for r in human]
    agreement = sum(x == y for x, y in zip(a, b)) / max(1, len(human))
    print("labelled:", len(human), "| agreement: %.1f%%" % (100 * agreement), "| kappa:", round(kappa(a, b), 3))
    for s in ("core", "adjacent", "out"):
        both = sum(1 for x, y in zip(a, b) if x == s and y == s)
        said, truth = b.count(s), a.count(s)
        print("  %-9s precision %d/%d = %.0f%%   recall %d/%d = %.0f%%"
              % (s, both, said, 100.0 * both / max(1, said), both, truth, 100.0 * both / max(1, truth)))
    print("  (target: core precision >= 90%; also check core recall: papers you call core that the rules moved)")


def branches(samples=8):
    """Papers per branch of linguistics (kept papers only) and a few random titles from each, to judge the rules."""
    import random
    import corpus
    rows = corpus.kept(corpus.load(verbose=False).rows)
    random.seed(1)
    print("%d kept papers. Columns: papers with this as first branch | papers with it as either branch" % len(rows))
    for name in labeling.BRANCH_NAMES:
        first = [r for r in rows if r["branch"] == name]
        either = [r for r in rows if name in r["branches"]]
        print("\n%-24s %5d | %5d" % (name, len(first), len(either)))
        for r in random.sample(either, min(samples, len(either))):
            print("   -", r["title"][:110], "  [" + " + ".join(r["branches"]) + "]")


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")      # Windows consoles default to cp1252
    except Exception:
        pass
    command = sys.argv[1]
    if command in ("seeds", "compliance", "branches"):
        globals()[command]()
    elif command in ("review", "labels", "scope"):
        globals()[command](sys.argv[2])
    else:
        sys.exit(__doc__)
