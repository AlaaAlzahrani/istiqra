"""Layer-2 relevance filter (is this paper about Arabic language?). Rule-based, deterministic, auditable. Domains/areas/scope live in labeling.py."""
import re

def abstract_text(w):
    inv = w.get("abstract_inverted_index")
    if not inv: return ""
    pos = {}
    for word, idxs in inv.items():
        for i in idxs: pos[i] = word
    return " ".join(pos[i] for i in sorted(pos))

ARABIC = re.compile(r"\barabic\b|\barabic[- ]script|\bperso[- ]arabic|\barabic[- ]derived|\bالعربية", re.I)
LANG_CONTEXT = re.compile(
    r"\b(language|linguistic\w*|reading|read|speakers?|learners?|l1|l2|efl|esl|dialects?|diglossi\w*|orthograph\w*|"
    r"script|vowel\w*|diacritic\w*|morpholog\w*|syntax|syntactic|phonolog\w*|lexic\w*|word|words|bilingual\w*|"
    r"code[- ]?switch\w*|literacy|vocabulary|grammar|translat\w*|pragmatic\w*|discourse|semantic\w*|"
    r"acquisition|teaching|curriculum|spelling|writing|comprehension|eye[- ]tracking|priming|processing|"
    r"language policy|language planning|multilingual\w*|sociolinguistic\w*|pronunciation|heritage)\b", re.I)
EXCLUDE = re.compile(r"\barabic gum\b|\bgum arabic\b|\barabic numerals?\b|\bhindu[- ]arabic\b", re.I)

def is_relevant(title, abstract):
    text = f"{title} {abstract}"
    if not ARABIC.search(text): return False, "no_arabic_language_term"
    if EXCLUDE.search(text) and len(ARABIC.findall(EXCLUDE.sub("", text))) == 0:
        return False, "excluded_pattern"
    if not LANG_CONTEXT.search(text): return False, "no_language_context"
    return True, "ok"
