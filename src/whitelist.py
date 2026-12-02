"""Parse WoS MJL CSV into a whitelist keyed by normalized ISSN/eISSN."""
import csv, sys, json, re

def norm(s):
    s = (s or "").strip().upper().replace("-", "")
    return s if re.fullmatch(r"\d{7}[\dX]", s) else ""

def load(path):
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            rows.append({
                "title": r["Journal title"].strip(),
                "issn": norm(r["ISSN"]), "eissn": norm(r["eISSN"]),
                "publisher": r["Publisher name"].strip(),
                "languages": r["Languages"].strip(),
                "categories": r["Web of Science Categories"].strip(),
                "wos_index": "UNKNOWN(not in file)",
            })
    return rows

def load_manual(path):
    """User-added journals that are NOT in the MJL. Flagged so they are never mistaken for verified WoS journals."""
    import os
    if not os.path.exists(path): return []
    out = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            out.append({"title": r["Journal title"].strip(), "issn": norm(r["ISSN"]), "eissn": norm(r["eISSN"]),
                        "publisher": "", "languages": "", "categories": r.get("Note", ""),
                        "wos_index": "MANUAL_OVERRIDE(WoS status unverified)"})
    return out

def build_index(rows):
    idx = {}
    for r in rows:
        for k in (r["issn"], r["eissn"]):
            if k: idx.setdefault(k, r)
    return idx

if __name__ == "__main__":
    rows = load(sys.argv[1]); idx = build_index(rows)
    print("journals:", len(rows), "| distinct ISSN keys:", len(idx),
          "| no ISSN at all:", sum(1 for r in rows if not r["issn"] and not r["eissn"]))
    json.dump(rows, open(sys.argv[2], "w"))
