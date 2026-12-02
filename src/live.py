"""Everything that needs the internet and an OpenAlex key: quick test, full run, add fields. Imported lazily by run.py."""
import os, sys, json, socket, time, traceback
import envkeys, util

REVIEWS = ["10.3389/feduc.2025.1518728", "10.3389/feduc.2024.1371955", "10.1007/s10936-026-10297-y", "10.1016/j.ssaho.2025.102281"]

def step(title, fn):
    print("\n=== " + title + " ===")
    try: fn()
    except Exception:
        traceback.print_exc(); print("(step failed; continuing)")

def preflight():
    print("Checking network...")
    for attempt in range(4):                       # connections can flicker: retry before giving up
        bad = []
        for host in ("api.openalex.org", "www.google.com"):
            try: socket.getaddrinfo(host, 443); print("  OK   can resolve " + host)
            except OSError as e: bad.append(host); print("  FAIL cannot resolve " + host + "  (" + str(e) + ")")
        if not bad: return
        if attempt < 3: print("  retrying in 10 s (%d/3)..." % (attempt + 1)); time.sleep(10)
    sys.exit("\nYour computer lost its internet/DNS connection. Check Wi-Fi / VPN, then run again.\n"
             "If www.google.com resolved but api.openalex.org did not: a VPN, firewall, antivirus web-shield or DNS filter. Behind a proxy, set HTTPS_PROXY first.")

def https_test():
    import requests
    print("Testing HTTPS...")
    for url in ("https://www.google.com", "https://api.openalex.org/works?per_page=1"):
        try:
            r = requests.get(url, timeout=30); print("  OK   HTTPS %s -> status %s" % (url.split("/")[2], r.status_code))
        except Exception as e:
            print("  FAIL HTTPS %s -> %s" % (url.split("/")[2], type(e).__name__))
            if "openalex" in url:
                sys.exit("\nThe connection to OpenAlex is closed after the name lookup works. Likely: antivirus 'HTTPS scanning', a firewall, a VPN, or network filtering.\n"
                         "Try: open https://api.openalex.org/works?per_page=1 in your browser; pause antivirus web protection; or use a phone hotspot.")

def seed_test(pipeline, config):
    """Fast live test: look up each seed DOI and push it through the same whitelist / relevance / label logic."""
    import labeling
    from whitelist import load, load_manual, build_index
    from oa import OA
    from relevance import abstract_text, is_relevant
    idx = build_index(load(os.environ["MJL_CSV"]) + load_manual(config.MANUAL_CSV)); oa = OA(); ok = 0
    seeds = util.load_json("data/seeds.json")
    for s in seeds:
        try: w = oa.get("works/doi:" + s["doi"], select="id,doi,title,publication_year,primary_location,locations,abstract_inverted_index")
        except Exception as e: print("  ERROR", s["doi"], str(e)[:80]); continue
        hit = next((idx[i] for i in pipeline.work_issns(w) if i in idx), None)
        title, ab = w.get("title") or "", abstract_text(w); rel, why = is_relevant(title, ab)
        row = {"title": title, "abstract": ab, "wos_categories": hit["categories"] if hit else "", "doi": s["doi"]}; labeling.annotate([row])
        good = bool(hit) and rel; ok += good
        print(("  PASS " if good else "  FAIL ") + s["doi"] + " | whitelist=" + (hit["wos_index"][:14] if hit else "NO") + " | relevant=" + str(rel)
              + (" (" + why + ")" if not rel else "") + " | scope=" + row["scope"] + " | domains=" + row["domains"])
    print("Seed test: %d/%d passed" % (ok, len(seeds)))

def add_fields(pipeline, config, fields, since, fresh):
    """Scan ONLY these OpenAlex field ids (e.g. 28 = Neuroscience) and merge new papers into output/results.csv."""
    import shutil
    config.FIELDS = fields
    log, extra = pipeline.run(since=since, outdir="output_extra", save_state=False, resume=not fresh)
    path = "output/results.csv"; old = util.read_csv(path); have = {r["doi"] for r in old}
    add = [r for r in extra if r["doi"] not in have]
    shutil.copyfile(path, "output/results_before_add_fields.csv")
    util.write_csv(path, old + add, list(old[0].keys()) if old else None)
    print("Field(s) %s: scanned %s works, added %d new papers. results.csv now has %d (backup: output/results_before_add_fields.csv)"
          % (fields, log["counts"]["retrieved_from_openalex"], len(add), len(old) + len(add)))

def main(args, build_map):
    key = envkeys.get("OPENALEX_API_KEY", "openalex.org -> your account -> API key")
    os.environ["OPENALEX_API_KEY"] = key; os.environ.setdefault("MJL_CSV", "data/mjl.csv")
    import config, pipeline, checks, review_refs
    preflight(); https_test()
    if args.test:
        print("\n=== QUICK TEST (seed lookups + first 100 results; nothing saved to state) ===")
        step("SEED LOOKUPS", lambda: seed_test(pipeline, config))
        log, _ = pipeline.run(since=args.since, outdir="output_test", max_pages=1, save_state=False)
        print(json.dumps(log["counts"], indent=1))
        step("MAP (from the sample)", lambda: build_map("output_test/results.csv", "output_test/map.html"))
        print("Sample in output_test\\. If it looks right, run:  python run.py"); return
    try:
        if args.add_fields:
            add_fields(pipeline, config, args.add_fields, args.since, args.fresh)
            step("SEED RECALL", checks.seeds); step("INTERACTIVE MAP", build_map); return
        log, _ = pipeline.run(since=args.since, resume=not args.fresh)
    except KeyboardInterrupt:
        print("\nStopped. Progress is checkpointed every 5 pages (about 500 works); run the same command again to resume."); return
    print("\n=== PIPELINE COUNTS ===\n" + json.dumps(log["counts"], indent=1)); print("Results written to output\\results.csv")
    step("SEED RECALL", checks.seeds); step("WHITELIST COMPLIANCE", checks.compliance)
    step("REVIEW REFERENCE RECALL", lambda: (review_refs.main("data/review_refs.txt", REVIEWS), checks.review("data/review_refs.txt")))
    step("INTERACTIVE MAP", build_map)
    print("\nDone. Paste this whole output back to me if anything looks wrong.")
