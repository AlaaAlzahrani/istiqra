import json, os, sys, datetime, hashlib
sys.path.insert(0, os.path.dirname(__file__))
import config
from whitelist import load, load_manual, build_index, norm
from oa import OA
from relevance import abstract_text, is_relevant
import exclusions, util
from util import ndoi

def work_issns(w):
    out = []
    for loc in [w.get("primary_location") or {}] + (w.get("locations") or []):
        src = loc.get("source") or {}
        if src.get("type") not in (None, "journal"): continue
        for k in (src.get("issn") or []) + [src.get("issn_l")]:
            if k: out.append(norm(k))
    return [x for x in out if x]

def run(since=None, client=None, outdir="output", max_pages=None, save_state=True, resume=True):
    os.makedirs(outdir, exist_ok=True); os.makedirs("data", exist_ok=True)
    rows = load(config.MJL_CSV); manual = load_manual(config.MANUAL_CSV); idx = build_index(rows + manual)
    state = util.load_json(config.STATE_FILE, {"seen": []})
    seen = set(state["seen"]); today = datetime.date.today().isoformat()
    since = since or config.FROM_DATE
    oa = client or OA()
    log = {"run_date": today, "whitelist_journals": len(rows), "manual_override_journals": len(manual), "whitelist_file": os.path.basename(config.MJL_CSV),
           "from_publication_date": since, "fields": config.FIELDS, "types": config.TYPES,
           "queries": [], "counts": {}}
    flt = f"title_and_abstract.search:{config.SEARCH_TERMS[0]},from_publication_date:{since},type:{config.TYPES},primary_topic.field.id:{config.FIELDS}"
    log["queries"].append(flt)
    if hasattr(oa, "get"):
        try:
            total = oa.get("works", filter=flt, per_page=1)["meta"]["count"]
            print("OpenAlex reports", total, "matching works ->", -(-total // 100), "pages of 100 to scan", flush=True)
            log["openalex_total_matches"] = total
        except Exception as e:
            print("(could not read total count:", str(e)[:60], ")")
    retrieved = kept_wl = kept_rel = 0; out, rejected = [], []
    ckpt = os.path.join("data", "checkpoint_" + hashlib.md5(flt.encode()).hexdigest()[:8] + ".json")
    start = "*"
    if resume and not max_pages and os.path.exists(ckpt):
        ck = util.load_json(ckpt)
        if ck.get("flt") == flt:
            start = ck["cursor"]; out, rejected = ck["out"], ck["rejected"]
            retrieved, kept_wl, kept_rel = ck["retrieved"], ck["kept_wl"], ck["kept_rel"]
            print("RESUMING from checkpoint: %d works already scanned, %d relevant kept (use --fresh to start over)" % (retrieved, kept_rel), flush=True)
    def save_ckpt(cursor, n):
        if max_pages or n % 5: return
        util.save_json(ckpt, {"flt": flt, "cursor": cursor, "out": out, "rejected": rejected, "retrieved": retrieved,
                              "kept_wl": kept_wl, "kept_rel": kept_rel})
    for w in oa.pages("works", filter=flt, max_pages=max_pages, start_cursor=start, on_page=save_ckpt):
        retrieved += 1
        if retrieved % 500 == 0: print("  ...", retrieved, "works scanned,", kept_rel, "relevant so far", flush=True)
        issns = work_issns(w)
        hit = next((idx[i] for i in issns if i in idx), None)
        if not hit: continue
        if exclusions.is_excluded(hit["title"], hit["issn"] or hit["eissn"], issns): continue
        kept_wl += 1
        title = w.get("title") or ""; ab = abstract_text(w)
        ok, why = is_relevant(title, ab)
        if not ok:
            rejected.append({"doi": ndoi(w.get("doi")), "title": title, "reason": why}); continue
        kept_rel += 1
        doi = ndoi(w.get("doi")) or w["id"]
        loc = w.get("best_oa_location") or {}
        out.append({"doi": doi, "title": title,
            "journal": (w.get("primary_location") or {}).get("source", {}).get("display_name") or hit["title"],
            "issn": hit["issn"] or hit["eissn"], "wos_index": hit["wos_index"], "wos_categories": hit["categories"],
            "year": w.get("publication_year"), "pub_date": w.get("publication_date"),
            "abstract": ab,
            "oa_link": loc.get("landing_page_url") or "", "openalex_id": w["id"],
            "new_this_run": "Y" if doi not in seen else ""})
    log["counts"] = {"retrieved_from_openalex": retrieved, "after_wos_whitelist": kept_wl,
                     "after_relevance_filter": kept_rel, "rejected_by_relevance": len(rejected),
                     "new_since_last_run": sum(1 for r in out if r["new_this_run"]), "api_calls": oa.calls}
    out, n_ex = exclusions.filter_rows(out); log["counts"]["excluded_by_journal_blocklist_after_resume"] = n_ex
    dedup = {}
    for r in out: dedup.setdefault(r["doi"], r)
    out = list(dedup.values()); log["counts"]["after_doi_dedup"] = len(out)
    util.write_csv(f"{outdir}/results.csv", out)
    util.save_json(f"{outdir}/rejected_by_relevance.json", rejected, indent=1)
    util.save_json(f"{outdir}/run_log.json", log, indent=1)
    if save_state:
        state["seen"] = sorted(seen | {r["doi"] for r in out}); state["last_run"] = today
        util.save_json(config.STATE_FILE, state)
    if os.path.exists(ckpt) and not max_pages: os.remove(ckpt)      # finished cleanly: nothing left to resume
    return log, out

if __name__ == "__main__":
    log, out = run(since=sys.argv[1] if len(sys.argv) > 1 else None)
    print(json.dumps(log["counts"], indent=1))
