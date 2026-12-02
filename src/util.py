"""Small shared helpers: UTF-8 files, DOI and ISSN normalisation, HTML templates."""
import csv
import json
import os
import re

TEMPLATES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")


def ensure_parent(path):
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, cols=None):
    """UTF-8 with a BOM so Excel shows Arabic script and diacritics correctly."""
    ensure_parent(path)
    cols = cols or (list(rows[0].keys()) if rows else ["doi"])
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path, obj, **kw):
    """Write to a temp file first, so Ctrl+C never leaves a half-written file."""
    ensure_parent(path)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, **kw)
    os.replace(tmp, path)


def write_text(path, text):
    ensure_parent(path)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def read_list(path):
    """Lines of a plain-text settings file, without blanks and # comments. Missing file: []."""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig") as f:
        lines = [line.strip() for line in f]
    return [line for line in lines if line and not line.startswith("#")]


def template(name):
    with open(os.path.join(TEMPLATES, name), encoding="utf-8", newline="") as f:
        return f.read()


def json_for_html(obj):
    """JSON that is safe to paste inside a <script> block."""
    return json.dumps(obj, ensure_ascii=False).replace("</", "<\\/")


def norm_doi(doi):
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", (doi or "").strip().lower())


def norm_issn(issn):
    """'0090-6905' -> '00906905'. Returns '' for anything that is not a valid-looking ISSN."""
    s = (issn or "").strip().upper().replace("-", "")
    return s if re.fullmatch(r"\d{7}[\dX]", s) else ""
