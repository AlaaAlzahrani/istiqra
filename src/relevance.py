"""Is this paper about the Arabic language? A deterministic keyword rule applied during collection.
Finer labels (scope, research area, method) are in labeling.py."""
import re

ARABIC = re.compile(r"\barabic\b|\barabic[- ]script|\bperso[- ]arabic|\barabic[- ]derived|\bالعربية", re.I)

LANG_CONTEXT = re.compile(
    r"\b(language|linguistic\w*|reading|read|speakers?|learners?|l1|l2|efl|esl|dialects?|diglossi\w*|orthograph\w*|"
    r"script|vowel\w*|diacritic\w*|morpholog\w*|syntax|syntactic|phonolog\w*|lexic\w*|word|words|bilingual\w*|"
    r"code[- ]?switch\w*|literacy|vocabulary|grammar|translat\w*|pragmatic\w*|discourse|semantic\w*|"
    r"acquisition|teaching|curriculum|spelling|writing|comprehension|eye[- ]tracking|priming|processing|"
    r"language policy|language planning|multilingual\w*|sociolinguistic\w*|pronunciation|heritage)\b", re.I)

# "Arabic" that is not about language
NOT_LANGUAGE = re.compile(r"\barabic gum\b|\bgum arabic\b|\barabic numerals?\b|\bhindu[- ]arabic\b", re.I)


def is_relevant(title, abstract):
    """Returns (True/False, reason)."""
    text = "%s %s" % (title, abstract)
    if not ARABIC.search(text):
        return False, "no_arabic_language_term"
    if NOT_LANGUAGE.search(text) and not ARABIC.search(NOT_LANGUAGE.sub("", text)):
        return False, "excluded_pattern"
    if not LANG_CONTEXT.search(text):
        return False, "no_language_context"
    return True, "ok"
