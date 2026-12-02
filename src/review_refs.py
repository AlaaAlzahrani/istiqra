"""Build an independent recall set: references of published reviews that are 2024 or later, in a WoS journal,
and pass the same relevance rule. Needs OPENALEX_API_KEY.
Usage: python src/review_refs.py out.txt <review DOI> [<review DOI> ...]   then   python src/checks.py review out.txt"""
import sys

import config
import whitelist
from openalex import OpenAlex, WORK_FIELDS, abstract_text, work_issns
from relevance import is_relevant
from util import norm_doi


def main(out_path, review_dois):
    client = OpenAlex()
    index = whitelist.build_index(whitelist.load(config.MJL_CSV))
    keep = {}
    for review_doi in review_dois:
        review = client.get("works/doi:" + norm_doi(review_doi), select="id,referenced_works")
        refs = [r.rsplit("/", 1)[-1] for r in review.get("referenced_works", [])]
        for i in range(0, len(refs), 50):                      # OpenAlex accepts up to 50 ids per filter
            batch = client.get("works", filter="openalex:" + "|".join(refs[i:i + 50]), per_page=50, select=WORK_FIELDS)
            for work in batch["results"]:
                if (work.get("publication_year") or 0) < 2024 or not work.get("doi"):
                    continue
                if not any(issn in index for issn in work_issns(work)):
                    continue
                if not is_relevant(work.get("title") or "", abstract_text(work))[0]:
                    continue
                keep[norm_doi(work["doi"])] = work.get("title")
    with open(out_path, "w") as f:
        f.write("\n".join(keep))
    print(len(keep), "qualifying references ->", out_path)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
