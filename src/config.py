"""Settings and file locations. MJL_CSV, MANUAL_CSV, FROM_DATE and FIELDS can be overridden by environment variables."""
import os

OPENALEX = "https://api.openalex.org"

MJL_CSV = os.environ.get("MJL_CSV", "data/mjl.csv")                      # Clarivate Master Journal List, not redistributed
MANUAL_CSV = os.environ.get("MANUAL_CSV", "data/manual_journals.csv")    # journals you trust that are missing from the MJL
FROM_DATE = os.environ.get("FROM_DATE", "2022-01-01")

# OpenAlex field ids (primary_topic.field): 32 Psychology, 33 Social Sciences, 12 Arts & Humanities, 28 Neuroscience.
# 17 Computer Science brings in Arabic NLP. Leaving out 28 lost 2 of the 6 seed papers.
FIELDS = os.environ.get("FIELDS", "32|33|12|28|17")
TYPES = "article|review"
SEARCH_TERM = "Arabic"          # dialect names all contain "Arabic"

RESULTS = "output/results.csv"
STATE_FILE = "data/state.json"  # DOIs seen in earlier runs, to mark new papers
CHECKPOINT_DIR = "data"
SEEDS = "data/seeds.json"       # papers the collection must find
