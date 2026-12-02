import os
OPENALEX = "https://api.openalex.org"
API_KEY = os.environ.get("OPENALEX_API_KEY", "")   # never hard-code or log the key
MJL_CSV = os.environ.get("MJL_CSV", "data/mjl.csv")
FROM_DATE = os.environ.get("FROM_DATE", "2024-01-01")
# OpenAlex fields (primary_topic.field). 28=Neuroscience was MISSING in v1 and dropped 2 of 6 seed papers. Language research sits in
# Psychology(32), Social Sciences(33), Arts & Humanities(12). Add 17 (Computer Science) for NLP.
FIELDS = os.environ.get("FIELDS", "32|33|12|28")
TYPES = "article|review"
SEARCH_TERMS = ["Arabic"]          # recall layer; dialect names all contain 'Arabic'
STATE_FILE = "data/state.json"
MANUAL_CSV = os.environ.get("MANUAL_CSV", "data/manual_journals.csv")
