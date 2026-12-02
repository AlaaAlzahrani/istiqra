"""Build the independent recall set: references of review papers that are 2024+, in the WoS whitelist, and pass the
same relevance rule. Usage: python review_refs.py out.txt <review DOI> [<review DOI> ...]
Needs OPENALEX_API_KEY. Then: python checks.py review out.txt"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import config
from oa import OA
from whitelist import load, build_index
from pipeline import work_issns, ndoi
from relevance import abstract_text, is_relevant

def main(out, dois):
    oa, idx, keep = OA(), build_index(load(config.MJL_CSV)), {}
    for d in dois:
        rev = oa.get(f"works/doi:{ndoi(d)}", select="id,referenced_works")
        refs = [r.rsplit("/", 1)[-1] for r in rev.get("referenced_works", [])]
        for i in range(0, len(refs), 50):
            for w in oa.get("works", filter="openalex:" + "|".join(refs[i:i+50]), per_page=50, select="id,doi,title,publication_year,primary_location,locations,abstract_inverted_index")["results"]:
                if (w.get("publication_year") or 0) < 2024 or not w.get("doi"): continue
                if not any(k in idx for k in work_issns(w)): continue
                if not is_relevant(w.get("title") or "", abstract_text(w))[0]: continue
                keep[ndoi(w["doi"])] = w.get("title")
    open(out, "w").write("\n".join(keep)); print(len(keep), "qualifying references ->", out)

if __name__ == "__main__": main(sys.argv[1], sys.argv[2:])
