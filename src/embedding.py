"""Text -> 2-D map layout (UMAP, or t-SNE if umap-learn is not installed) + K-means topic clusters.
Cluster labels are the 3 terms most specific to each cluster (class-based TF-IDF). Needs scikit-learn and numpy."""
import labeling

STOP_EXTRA = {"arabic", "study", "studies", "language", "languages", "paper", "results", "using", "based", "research",
              "article", "analysis", "findings", "participants", "data", "review", "effect", "effects", "use", "used",
              "examined", "investigated", "investigates", "examines", "present", "provides", "show", "shows", "two",
              "one", "also", "ibn", "bin", "abu", "however", "different", "speakers", "native", "found", "suggest",
              "suggests", "evidence"}

TOKEN = r"(?u)\b[^\W\d_]{3,}\b"      # words of 3+ letters, any script


def layout_2d(vectors):
    """Returns (xy, method name)."""
    n = len(vectors)
    try:
        import umap
        xy = umap.UMAP(n_neighbors=min(15, n - 1), min_dist=0.15, metric="cosine", random_state=0).fit_transform(vectors)
        return xy, "UMAP"
    except Exception:
        from sklearn.manifold import TSNE
        perplexity = max(2, min(30, (n - 1) / 3))
        try:
            tsne = TSNE(2, perplexity=perplexity, init="pca", random_state=0, learning_rate="auto")
            return tsne.fit_transform(vectors), "t-SNE"
        except Exception:          # scikit-learn before 1.0 has no learning_rate="auto"
            tsne = TSNE(2, perplexity=perplexity, init="pca", random_state=0, learning_rate=200.0)
            return tsne.fit_transform(vectors), "t-SNE"


def cluster_labels(texts, assignments, k, stop, min_df):
    """For each cluster, the 3 terms frequent in it and rare in the others (no term inside another)."""
    import numpy as np
    from sklearn.feature_extraction.text import CountVectorizer
    vectorizer = CountVectorizer(stop_words=stop, token_pattern=TOKEN, ngram_range=(1, 2), min_df=min_df)
    counts = vectorizer.fit_transform(texts)
    terms = np.array(vectorizer.get_feature_names_out())
    per_cluster = np.vstack([np.asarray(counts[assignments == c].sum(axis=0)).ravel() for c in range(k)]).astype(float)
    tf = per_cluster / (per_cluster.sum(axis=1, keepdims=True) + 1e-9)
    idf = np.log(1 + per_cluster.sum() / k / (per_cluster.sum(axis=0) + 1e-9))
    labels = []
    for c in range(k):
        if (assignments == c).sum() == 0:
            labels.append("-")
            continue
        picked = []
        for term in terms[(tf[c] * idf).argsort()[::-1][:40]]:
            if any(term in p or p in term for p in picked):
                continue
            picked.append(term)
            if len(picked) == 3:
                break
        labels.append(" · ".join(picked))
    return labels


def embed(rows):
    """Returns (xy scaled to 0..1, cluster id per row, cluster labels, layout name, SVD vectors)."""
    import numpy as np
    from sklearn.cluster import KMeans
    from sklearn.decomposition import TruncatedSVD
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
    n = len(rows)
    texts = [labeling.norm_text((r["title"] + " ") * 2 + (r.get("abstract") or "")) for r in rows]
    stop = list(ENGLISH_STOP_WORDS | STOP_EXTRA)
    min_df = 2 if n > 40 else 1

    tfidf = TfidfVectorizer(stop_words=stop, token_pattern=TOKEN, max_features=6000, ngram_range=(1, 2),
                            min_df=min_df, sublinear_tf=True).fit_transform(texts)
    vectors = TruncatedSVD(max(2, min(60, tfidf.shape[1] - 1, n - 1)), random_state=0).fit_transform(tfidf)
    vectors = vectors / (np.linalg.norm(vectors, axis=1, keepdims=True) + 1e-9)

    xy, how = layout_2d(vectors)
    xy = (xy - xy.min(0)) / (np.ptp(xy, axis=0) + 1e-9)

    k = int(max(4, min(14, round((n / 2) ** 0.5)))) if n >= 12 else max(1, n // 3)
    kmeans = KMeans(k, n_init=10, random_state=0).fit(vectors)
    labels = cluster_labels(texts, kmeans.labels_, k, stop, min_df)
    return xy, kmeans.labels_, labels, how, vectors
