"""Small shared helpers (CSV/JSON I/O with UTF-8, DOI normalisation)."""
import csv, json, os, re

def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f: return list(csv.DictReader(f))

def write_csv(path, rows, cols=None):
    """rows: list of dicts (cols defaults to the first row's keys) -> UTF-8 with BOM so Excel shows Arabic and diacritics."""
    d = os.path.dirname(path)
    if d: os.makedirs(d, exist_ok=True)
    cols = cols or (list(rows[0].keys()) if rows else ["doi"])
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)

def load_json(path, default=None):
    if not os.path.exists(path): return default
    with open(path, encoding="utf-8") as f: return json.load(f)

def save_json(path, obj, **kw):
    """Atomic write: a crash or Ctrl+C never leaves a half-written file."""
    d = os.path.dirname(path)
    if d: os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(obj, f, ensure_ascii=False, **kw)
    os.replace(tmp, path)

def ndoi(d):
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", (d or "").strip().lower())
