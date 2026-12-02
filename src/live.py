"""Commands that need the internet and an OpenAlex key: the quick test, the full collection, adding fields."""
import json
import os
import shutil
import socket
import sys
import time
import traceback

import config
import envkeys
import util

# Published reviews of Arabic language research. Their reference lists are an independent check of recall.
REVIEW_DOIS = ["10.3389/feduc.2025.1518728", "10.3389/feduc.2024.1371955",
               "10.1007/s10936-026-10297-y", "10.1016/j.ssaho.2025.102281"]
REVIEW_REFS = "data/review_refs.txt"


def step(title, fn):
    """Run one check; a failure is printed and the run goes on."""
    print("\n=== " + title + " ===")
    try:
        fn()
    except Exception:
        traceback.print_exc()
        print("(step failed; continuing)")


def check_dns():
    print("Checking network...")
    for attempt in range(4):                       # connections can flicker, so retry before giving up
        failed = []
        for host in ("api.openalex.org", "www.google.com"):
            try:
                socket.getaddrinfo(host, 443)
                print("  OK   can resolve " + host)
            except OSError as e:
                failed.append(host)
                print("  FAIL cannot resolve %s  (%s)" % (host, e))
        if not failed:
            return
        if attempt < 3:
            print("  retrying in 10 s (%d/3)..." % (attempt + 1))
            time.sleep(10)
    sys.exit("\nYour computer lost its internet/DNS connection. Check Wi-Fi / VPN, then run again.\n"
             "If www.google.com resolved but api.openalex.org did not: a VPN, firewall, antivirus web-shield "
             "or DNS filter. Behind a proxy, set HTTPS_PROXY first.")


def check_https():
    import requests
    print("Testing HTTPS...")
    for url in ("https://www.google.com", "https://api.openalex.org/works?per_page=1"):
        host = url.split("/")[2]
        try:
            r = requests.get(url, timeout=30)
            print("  OK   HTTPS %s -> status %s" % (host, r.status_code))
        except Exception as e:
            print("  FAIL HTTPS %s -> %s" % (host, type(e).__name__))
            if "openalex" in url:
                sys.exit("\nThe connection to OpenAlex closes after the name lookup works. Likely causes: antivirus "
                         "'HTTPS scanning', a firewall, a VPN, or network filtering.\nTry: open "
                         "https://api.openalex.org/works?per_page=1 in your browser; pause antivirus web protection; "
                         "or use a phone hotspot.")


def seed_test():
    """Look up each seed DOI and push it through the same whitelist, relevance and label rules."""
    import labeling
    import whitelist
    from openalex import OpenAlex, WORK_FIELDS, abstract_text, work_issns
    from relevance import is_relevant
    index = whitelist.load_index()
    client = OpenAlex()
    seeds = util.load_json(config.SEEDS)
    passed = 0
    for seed in seeds:
        try:
            work = client.get("works/doi:" + seed["doi"], select=WORK_FIELDS)
        except Exception as e:
            print("  ERROR", seed["doi"], str(e)[:80])
            continue
        journal = next((index[i] for i in work_issns(work) if i in index), None)
        title, abstract = work.get("title") or "", abstract_text(work)
        relevant, reason = is_relevant(title, abstract)
        row = {"title": title, "abstract": abstract, "doi": seed["doi"],
               "wos_categories": journal["categories"] if journal else ""}
        labeling.annotate([row])
        ok = bool(journal) and relevant
        passed += ok
        print("  %s %s | whitelist=%s | relevant=%s%s | scope=%s | domains=%s" % (
            "PASS" if ok else "FAIL", seed["doi"], journal["wos_index"][:14] if journal else "NO",
            relevant, "" if relevant else " (%s)" % reason, row["scope"], row["domains"]))
    print("Seed test: %d/%d passed" % (passed, len(seeds)))


def add_fields(fields, since, fresh):
    """Scan only these OpenAlex field ids (for example 28 = Neuroscience) and merge new papers into results.csv."""
    import pipeline
    config.FIELDS = fields
    log, extra = pipeline.run(since=since, outdir="output_extra", save_state=False, resume=not fresh)
    old = util.read_csv(config.RESULTS)
    have = {r["doi"] for r in old}
    new = [r for r in extra if r["doi"] not in have]
    backup = "output/results_before_add_fields.csv"
    shutil.copyfile(config.RESULTS, backup)
    util.write_csv(config.RESULTS, old + new, list(old[0].keys()) if old else None)
    print("Field(s) %s: scanned %s works, added %d new papers. results.csv now has %d (backup: %s)"
          % (fields, log["counts"]["retrieved_from_openalex"], len(new), len(old) + len(new), backup))


def main(args, build_map):
    key = envkeys.get("OPENALEX_API_KEY", "openalex.org -> your account -> API key")
    os.environ["OPENALEX_API_KEY"] = key
    import checks
    import pipeline
    import review_refs
    check_dns()
    check_https()

    if args.test:
        print("\n=== QUICK TEST (seed lookups + first 100 results; nothing saved to state) ===")
        step("SEED LOOKUPS", seed_test)
        log, _ = pipeline.run(since=args.since, outdir="output_test", max_pages=1, save_state=False)
        print(json.dumps(log["counts"], indent=1))
        step("MAP (from the sample)", lambda: build_map("output_test/results.csv", "output_test/map.html"))
        print("Sample in output_test. If it looks right, run:  python run.py")
        return

    try:
        if args.add_fields:
            add_fields(args.add_fields, args.since, args.fresh)
            step("SEED RECALL", checks.seeds)
            step("INTERACTIVE MAP", build_map)
            return
        log, _ = pipeline.run(since=args.since, resume=not args.fresh)
    except KeyboardInterrupt:
        print("\nStopped. Progress is saved every %d pages (about 500 works); run the same command again to resume."
              % pipeline.CHECKPOINT_EVERY)
        return

    print("\n=== PIPELINE COUNTS ===\n" + json.dumps(log["counts"], indent=1))
    print("Results written to " + config.RESULTS)
    step("SEED RECALL", checks.seeds)
    step("WHITELIST COMPLIANCE", checks.compliance)
    step("REVIEW REFERENCE RECALL", lambda: (review_refs.main(REVIEW_REFS, REVIEW_DOIS), checks.review(REVIEW_REFS)))
    step("INTERACTIVE MAP", build_map)
    print("\nDone.")
