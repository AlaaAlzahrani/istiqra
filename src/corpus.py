"""The ONE way every command loads the corpus: results.csv -> journal stop-list -> labels (scope, area, method...) -> layout + clusters -> topic filter.
Used by the map, analysis, explorer and questions so they can never disagree about what is in or out."""
import collections, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import util, exclusions, labeling, topics

Corpus = collections.namedtuple("Corpus", "rows XY cl labels how Z")

def load(path="output/results.csv", verbose=True):
    """rows carry scope == 'out' when removed (kept in the list so you can audit out_reason); use kept() for the papers that remain."""
    import embedding
    rows, n = exclusions.filter_rows(util.read_csv(path))
    if n and verbose: print("Journal stop-list removed", n, "papers")
    labeling.annotate(rows)
    XY, cl, labels, how, Z = embedding.embed(rows)
    topics.apply(rows, cl, labels)
    return Corpus(rows, XY, cl, labels, how, Z)

def kept(rows): return [r for r in rows if r["scope"] != "out"]
