"""Collection: OpenAlex search -> Web of Science journal whitelist -> journal stop-list -> relevance rule -> results.csv.

Progress is checkpointed every 5 pages, so an interrupted run resumes where it stopped.
Run through run.py, or directly:  python src/pipeline.py [from_date]"""
import datetime
import hashlib
import json
import os
import sys

import config
import exclusions
import util
import whitelist
from openalex import OpenAlex, abstract_text, work_issns
from relevance import is_relevant
from util import norm_doi

CHECKPOINT_EVERY = 5      # pages


def search_filter(since):
    return ("title_and_abstract.search:%s,from_publication_date:%s,type:%s,primary_topic.field.id:%s"
            % (config.SEARCH_TERM, since, config.TYPES, config.FIELDS))


def checkpoint_path(flt):
    """One checkpoint per distinct search, so changing the search never resumes the wrong run."""
    return os.path.join(config.CHECKPOINT_DIR, "checkpoint_" + hashlib.md5(flt.encode()).hexdigest()[:8] + ".json")


def paper_row(work, journal, abstract, seen):
    doi = norm_doi(work.get("doi")) or work["id"]
    source = (work.get("primary_location") or {}).get("source") or {}
    return {"doi": doi,
            "title": work.get("title") or "",
            "journal": source.get("display_name") or journal["title"],
            "issn": journal["issn"] or journal["eissn"],
            "wos_index": journal["wos_index"],
            "wos_categories": journal["categories"],
            "year": work.get("publication_year"),
            "pub_date": work.get("publication_date"),
            "abstract": abstract,
            "oa_link": (work.get("best_oa_location") or {}).get("landing_page_url") or "",
            "openalex_id": work["id"],
            "new_this_run": "" if doi in seen else "Y"}


def report_total(client, flt, log):
    try:
        total = client.get("works", filter=flt, per_page=1)["meta"]["count"]
    except Exception as e:
        print("(could not read total count:", str(e)[:60], ")")
        return
    print("OpenAlex reports", total, "matching works ->", -(-total // 100), "pages of 100 to scan", flush=True)
    log["openalex_total_matches"] = total


def run(since=None, client=None, outdir="output", max_pages=None, save_state=True, resume=True):
    """Returns (log, rows). max_pages is for quick tests: no checkpoint is read or written then."""
    since = since or config.FROM_DATE
    os.makedirs(outdir, exist_ok=True)
    os.makedirs(config.CHECKPOINT_DIR, exist_ok=True)
    mjl = whitelist.load(config.MJL_CSV)
    manual = whitelist.load_manual(config.MANUAL_CSV)
    index = whitelist.build_index(mjl + manual)
    state = util.load_json(config.STATE_FILE, {"seen": []})
    seen = set(state["seen"])
    today = datetime.date.today().isoformat()
    client = client or OpenAlex()

    flt = search_filter(since)
    log = {"run_date": today, "whitelist_journals": len(mjl), "manual_override_journals": len(manual),
           "whitelist_file": os.path.basename(config.MJL_CSV), "from_publication_date": since,
           "fields": config.FIELDS, "types": config.TYPES, "queries": [flt], "counts": {}}
    if hasattr(client, "get"):
        report_total(client, flt, log)

    ckpt = checkpoint_path(flt)
    progress = {"flt": flt, "cursor": "*", "out": [], "rejected": [], "retrieved": 0, "kept_wl": 0, "kept_rel": 0}
    saved = util.load_json(ckpt) if resume and not max_pages else None
    if saved and saved.get("flt") == flt:
        progress = saved
        print("RESUMING from checkpoint: %d works already scanned, %d relevant kept (use --fresh to start over)"
              % (progress["retrieved"], progress["kept_rel"]), flush=True)

    def save_checkpoint(next_cursor, page):
        if max_pages or page % CHECKPOINT_EVERY:
            return
        progress["cursor"] = next_cursor
        util.save_json(ckpt, progress)

    for work in client.pages("works", filter=flt, max_pages=max_pages, start_cursor=progress["cursor"],
                             on_page=save_checkpoint):
        progress["retrieved"] += 1
        if progress["retrieved"] % 500 == 0:
            print("  ...", progress["retrieved"], "works scanned,", progress["kept_rel"], "relevant so far", flush=True)
        issns = work_issns(work)
        journal = next((index[i] for i in issns if i in index), None)
        if not journal:
            continue
        if exclusions.is_excluded(journal["title"], journal["issn"] or journal["eissn"], issns):
            continue
        progress["kept_wl"] += 1
        title, abstract = work.get("title") or "", abstract_text(work)
        relevant, reason = is_relevant(title, abstract)
        if not relevant:
            progress["rejected"].append({"doi": norm_doi(work.get("doi")), "title": title, "reason": reason})
            continue
        progress["kept_rel"] += 1
        progress["out"].append(paper_row(work, journal, abstract, seen))

    out, rejected = progress["out"], progress["rejected"]
    log["counts"] = {"retrieved_from_openalex": progress["retrieved"], "after_wos_whitelist": progress["kept_wl"],
                     "after_relevance_filter": progress["kept_rel"], "rejected_by_relevance": len(rejected),
                     "new_since_last_run": sum(1 for r in out if r["new_this_run"]), "api_calls": client.calls}
    # The stop-list may have grown since a resumed checkpoint was written.
    out, removed = exclusions.filter_rows(out)
    log["counts"]["excluded_by_journal_blocklist_after_resume"] = removed
    unique = {}
    for r in out:
        unique.setdefault(r["doi"], r)
    out = list(unique.values())
    log["counts"]["after_doi_dedup"] = len(out)

    util.write_csv(os.path.join(outdir, "results.csv"), out)
    util.save_json(os.path.join(outdir, "rejected_by_relevance.json"), rejected, indent=1)
    util.save_json(os.path.join(outdir, "run_log.json"), log, indent=1)
    if save_state:
        state["seen"] = sorted(seen | {r["doi"] for r in out})
        state["last_run"] = today
        util.save_json(config.STATE_FILE, state)
    if os.path.exists(ckpt) and not max_pages:
        os.remove(ckpt)          # finished cleanly: nothing left to resume
    return log, out


if __name__ == "__main__":
    log, _ = run(since=sys.argv[1] if len(sys.argv) > 1 else None)
    print(json.dumps(log["counts"], indent=1))
