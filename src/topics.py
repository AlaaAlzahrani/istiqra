"""Remove whole research topics using keyword groups (data/excluded_topics.txt). Cluster-aware: a cluster whose label matches a group
   is treated as that topic, so its on-topic papers are removed even with a weaker keyword signal."""
import re, os
FILE = "data/excluded_topics.txt"
# a title that is clearly teaching/learning/linguistic research needs a much stronger topic signal before it is removed
PROTECT = re.compile(r"\b(teach\w*|learn\w*|learners?|students?|acquisition|syntax|syntactic|morpholog\w*|phonolog\w*|vocabulary|grammar\w*|dialects?|bilingual\w*|code[- ]?switch\w*|diglossi\w*|curricul\w*|classroom|efl|literacy|corpus)\b", re.I)

def load(path=FILE):
    g = []
    if os.path.exists(path):
        for line in open(path, encoding="utf-8-sig"):
            line = line.strip()
            if not line or line.startswith("#") or ":" not in line: continue
            name, kws = line.split(":", 1)
            strong, generic = [], []
            for k in [k.strip() for k in kws.split(",") if k.strip()]:
                (generic if k.startswith("~") else strong).append(k.lstrip("~"))
            allk = strong + generic
            g.append({"name": name.strip(),
                      "strong": [re.compile(r"\b" + k + r"\b", re.I) for k in strong],
                      "all": [re.compile(r"\b" + k + r"\b", re.I) for k in allk]})
    return g

def apply(rows, cl, labels, path=FILE):
    groups = load(path); n_removed = {}
    for gp in groups:
        flagged = {c for c, lab in enumerate(labels) if sum(bool(p.search(lab.replace("·", " "))) for p in gp["all"]) >= 2}
        for r, c in zip(rows, cl):
            if r.get("scope") == "out": continue
            t, a = r.get("title") or "", r.get("abstract") or ""
            score = 3 * sum(bool(p.search(t)) for p in gp["strong"]) + sum(min(2, len(p.findall(a))) for p in gp["strong"])
            need = 8 if PROTECT.search(t) else 4
            hit = score >= need or (int(c) in flagged and score >= (4 if PROTECT.search(t) else 1))
            if hit:
                r["scope"] = "out"; r["adjacent_type"] = ""; r["out_reason"] = "topic: " + gp["name"]; n_removed[gp["name"]] = n_removed.get(gp["name"], 0) + 1
    if n_removed: print("Topic filter removed:", n_removed)
    return n_removed
