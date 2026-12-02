"""The one way every command loads the papers, so the map, explorer, analysis and questions always agree:
results.csv -> journal stop-list -> labels -> map layout and topic clusters -> topic filter."""
import collections

import config
import exclusions
import labeling
import topics
import util

Corpus = collections.namedtuple("Corpus", "rows xy clusters cluster_labels layout vectors")


def load(path=config.RESULTS, verbose=True):
    """Removed papers stay in rows with scope 'out' (see out_reason), so you can audit them. kept() drops them."""
    import embedding
    rows, removed = exclusions.filter_rows(util.read_csv(path))
    if removed and verbose:
        print("Journal stop-list removed", removed, "papers")
    labeling.annotate(rows)
    xy, clusters, cluster_labels, layout, vectors = embedding.embed(rows)
    topics.apply(rows, clusters, cluster_labels)
    return Corpus(rows, xy, clusters, cluster_labels, layout, vectors)


def kept(rows):
    return [r for r in rows if r["scope"] != "out"]
