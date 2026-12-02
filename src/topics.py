"""Remove whole topics (politics, history, health, ...) using the keyword groups in data/excluded_topics.txt.

File format, one group per line:   name: keyword, keyword, ~generic keyword
Keywords are regex fragments. A '~' keyword only helps recognise a topic cluster; it never counts against a single paper.
A paper is removed when its own text hits the group's keywords strongly, or when it sits in a topic cluster whose
label matches the group and it hits at least one keyword."""
import re

import util

FILE = "data/excluded_topics.txt"

# Titles that are clearly about teaching, learning or linguistics need a much stronger topic signal to be removed.
PROTECT = re.compile(r"\b(teach\w*|learn\w*|learners?|students?|acquisition|syntax|syntactic|morpholog\w*|phonolog\w*|"
                     r"vocabulary|grammar\w*|dialects?|bilingual\w*|code[- ]?switch\w*|diglossi\w*|curricul\w*|"
                     r"classroom|efl|literacy|corpus)\b", re.I)


def word(keyword):
    return re.compile(r"\b" + keyword + r"\b", re.I)


def load(path=None):
    groups = []
    for line in util.read_list(path or FILE):
        if ":" not in line:
            continue
        name, keywords = line.split(":", 1)
        keywords = [k.strip() for k in keywords.split(",") if k.strip()]
        strong = [k for k in keywords if not k.startswith("~")]
        generic = [k.lstrip("~") for k in keywords if k.startswith("~")]
        groups.append({"name": name.strip(),
                       "strong": [word(k) for k in strong],
                       "all": [word(k) for k in strong + generic]})
    return groups


def score(group, title, abstract):
    """A title hit counts 3, each abstract hit 1 (at most 2 per keyword)."""
    return (3 * sum(bool(p.search(title)) for p in group["strong"])
            + sum(min(2, len(p.findall(abstract))) for p in group["strong"]))


def apply(rows, clusters, cluster_labels, path=None):
    """Marks removed papers with scope 'out'. Returns {group name: papers removed}."""
    removed = {}
    for group in load(path):
        topic_clusters = {c for c, label in enumerate(cluster_labels)
                          if sum(bool(p.search(label.replace("·", " "))) for p in group["all"]) >= 2}
        for row, cluster in zip(rows, clusters):
            if row.get("scope") == "out":
                continue
            title = row.get("title") or ""
            s = score(group, title, row.get("abstract") or "")
            protected = bool(PROTECT.search(title))
            if s >= (8 if protected else 4) or (int(cluster) in topic_clusters and s >= (4 if protected else 1)):
                row["scope"] = "out"
                row["adjacent_type"] = ""
                row["out_reason"] = "topic: " + group["name"]
                removed[group["name"]] = removed.get(group["name"], 0) + 1
    if removed:
        print("Topic filter removed:", removed)
    return removed
