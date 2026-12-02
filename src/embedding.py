"""Text -> 2-D layout (UMAP or t-SNE) + K-means topic clusters with readable labels (c-TF-IDF). Needs scikit-learn + numpy."""
import labeling

STOP_EXTRA = {"arabic", "study", "studies", "language", "languages", "paper", "results", "using", "based", "research",
              "article", "analysis", "findings", "participants", "data", "review", "effect", "effects", "use", "used",
              "examined", "investigated", "investigates", "examines", "present", "provides", "show", "shows", "two",
              "one", "also", "ibn", "bin", "abu", "however", "different", "speakers", "native", "found", "suggest", "suggests", "evidence"}

TOKEN = r"(?u)\b[^\W\d_]{3,}\b"

def embed(rows):
    """Returns XY (0..1), cluster ids, cluster labels, layout name, SVD vectors."""
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer, CountVectorizer, ENGLISH_STOP_WORDS
    from sklearn.decomposition import TruncatedSVD
    from sklearn.cluster import KMeans
    n = len(rows)
    texts = [labeling._norm((r["title"] + " ") * 2 + (r.get("abstract") or "")) for r in rows]
    stop = list(ENGLISH_STOP_WORDS | STOP_EXTRA)
    vec = TfidfVectorizer(stop_words=stop, token_pattern=TOKEN, max_features=6000, ngram_range=(1, 2), min_df=2 if n > 40 else 1, sublinear_tf=True)
    X = vec.fit_transform(texts)
    k_svd = max(2, min(60, X.shape[1] - 1, n - 1))
    Z = TruncatedSVD(k_svd, random_state=0).fit_transform(X)
    Z = Z / (np.linalg.norm(Z, axis=1, keepdims=True) + 1e-9)
    try:
        import umap
        XY = umap.UMAP(n_neighbors=min(15, n - 1), min_dist=0.15, metric="cosine", random_state=0).fit_transform(Z)
        how = "UMAP"
    except Exception:
        from sklearn.manifold import TSNE
        try:
            XY = TSNE(2, perplexity=max(2, min(30, (n - 1) / 3)), init="pca", random_state=0, learning_rate="auto").fit_transform(Z)
        except Exception:          # older scikit-learn (Python 3.7) has no learning_rate="auto"
            XY = TSNE(2, perplexity=max(2, min(30, (n - 1) / 3)), init="pca", random_state=0, learning_rate=200.0).fit_transform(Z)
        how = "t-SNE"
    XY = (XY - XY.min(0)) / (np.ptp(XY, axis=0) + 1e-9)
    k = int(max(4, min(14, round((n / 2) ** 0.5)))) if n >= 12 else max(1, n // 3)
    km = KMeans(k, n_init=10, random_state=0).fit(Z)
    # class-based TF-IDF (c-TF-IDF): terms that are frequent in THIS cluster and rare in the others
    cv = CountVectorizer(stop_words=stop, token_pattern=TOKEN, ngram_range=(1, 2), min_df=2 if n > 40 else 1)
    C = cv.fit_transform(texts)
    terms = np.array(cv.get_feature_names_out())
    cls = np.vstack([np.asarray(C[km.labels_ == c].sum(axis=0)).ravel() for c in range(k)]).astype(float)
    tf = cls / (cls.sum(axis=1, keepdims=True) + 1e-9)
    idf = np.log(1 + cls.sum() / k / (cls.sum(axis=0) + 1e-9))
    labels = []
    for c in range(k):
        if (km.labels_ == c).sum() == 0: labels.append("-"); continue
        order = (tf[c] * idf).argsort()[::-1][:40]
        picked = []
        for t in terms[order]:
            if any(t in p or p in t for p in picked): continue
            picked.append(t)
            if len(picked) == 3: break
        labels.append(" · ".join(picked))
    return XY, km.labels_, labels, how, Z

