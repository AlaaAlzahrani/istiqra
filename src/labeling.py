"""Rule-based labels for each paper. Every label comes from a regex or a Web of Science category rule below, so you
can read and edit it. None of them have been validated against human coders.

annotate(rows) adds to each row:
  scope          core | adjacent | out   (and out_reason, adjacent_type, scope_why)
  domains        education / processing / learning / linguistics   (domain_list, primary)
  areas, area    research areas from AREAS
  branches, branch   fields of study (branches of linguistics) from BRANCHES
  methods, populations"""
import json
import re

import exclusions


def R(pattern):
    return re.compile(pattern, re.I)


# Evidence that a paper studies the Arabic language itself ("core").
CORE = R(r"\b(arabic language|teach\w* arabic|arabic (teachers?|curriculum|textbooks?|instruction|learners?|grammar|reading|writing|vocabulary|skills)|reading|read aloud|word recognition|lexical|orthograph\w*|diacritic\w*|vowel\w*|phonolog\w*|phonetic\w*|morpholog\w*|syntax|syntactic|"
         r"semantic\w*|dialect\w*|diglossi\w*|bilingual\w*|multilingual\w*|code[- ]?switch\w*|vocabulary|grammar|l2|l1|efl|esl|second language|"
         r"foreign language|literacy|spelling|comprehension|acquisition|psycholinguistic\w*|sociolinguistic\w*|pragmatic\w*|language policy|"
         r"language planning|language teaching|language learning|language education|speakers?|learners?|eye[- ]tracking|priming|corpus linguistics|"
         r"discourse analysis|pronunciation|translanguaging|heritage language)\b")
# Language-related but not language science proper ("adjacent").
ADJ = {
 "nlp":        R(r"\b(natural language processing|nlp|machine translation|deep learning|neural network|transformer|bert|large language models?|llms?|sentiment|dialect identification|speech recognition|text classification|named entity|chatbot|generative ai|chatgpt|detection)\b"),
 "religious_text": R(r"\b(qur.?an\w*|koran|tafs[iî]r|hadith|exegesis|quranic|recitation|tajw[iî]d)\b"),
 "translation": R(r"\b(translation|translator|interpreting|interpreter|subtitl\w*)\b"),
 "media_politics": R(r"\b(political|politics|propaganda|media discourse|news|twitter|social media|hamas|palestin\w*|israel\w*|gaza)\b"),
}
# Arabic only as a population, label or place, not as the language under study ("out").
OUT = R(r"\b(psychometric\w*|validation of the arabic|arabic version|arabic[- ]language version|cross[- ]cultural adaptation|translation and validation|"
        r"factor analysis|confirmatory factor|cronbach|reliability and validity|patients?|clinical|depress\w*|anxiety|covid|health|nurs\w*|medical|"
        r"cancer|diabetes|therapy|archaeolog\w*|excavation|medieval|manuscript|caliphate|ottoman|crusad\w*|century|dynasty|travel account|"
        r"jurisprudence|fiqh|islamic law|sharia|theolog\w*|sufi\w*|economics|finance|marketing|consumer|banking|engineering|energy|climate|"
        r"agricultur\w*|geolog\w*|arabic gum|gum arabic)\b")
OUT_CATS = R(r"\b(medicine|nursing|public, environmental|health|oncology|psychiatry|pharmac|surgery|business|economics|management|engineering|"
             r"law|religion|history|archaeology|asian studies|area studies|political science|international relations|geography)\b")
CORE_CATS = R(r"\b(linguistics|language & linguistics|education|educational research|psychology, experimental|psychology, developmental|"
              r"psychology, educational|neurosciences|audiology|speech-language|communication)\b")

# Papers that study literary works (poetry, novels, criticism) are out of scope.
LIT = R(r"\b(poetry|poems?|poets?|poetic|poetics|novels|novelists?|fiction|literary|literature|lyric\w*|qasidas?|ghazal|diwan|maqamat?|playwrights?|"
        r"short stor\w*|belles[- ]lettres|(?:the|this|that|in|of) novel(?! approach| method| framework| model| technique| algorithm))\b")
LIT_LINGUISTIC_USE = R(r"literary (arabic|language|standard|register|variety|varieties|form|forms)|classical and literary|"
                       r"(systematic|scoping|narrative|integrative|critical|comprehensive|brief|rapid)?\s*literature (review|search|survey|synthesis|base|gap)s?|"
                       r"(review of|existing|previous|prior|current|recent|relevant|extant|scholarly|academic|the) (the )?literature")   # 'Literary Arabic' = a language variety, not literature
EDU_TITLE = R(r"\b(teaching|learning|learners?|instruction\w*|pedagog\w*|classroom\w*|curricul\w*|teachers?|efl|esl|literacy|acquisition|students?|education\w*)\b")   # literature USED for teaching/learning: stays (education)
LING_TITLE = R(r"\b(syntax|syntactic|morpholog\w*|phonolog\w*|phonetic\w*|semantic\w*|pragmatic\w*|grammar\w*|lexical|lexicon|corpus|dialect\w*|discourse|"
               r"bilingual\w*|code[- ]?switch\w*|diglossi\w*|particle|vowel\w*|processing|psycholinguistic\w*|sociolinguistic\w*)\b")  # protects only if the abstract is not saturated with literary terms
TRANS_TITLE = R(r"translat\w*|subtitl\w*|interpret(?:ing|er)")
TECH_TITLE = R(r"\b(machine|neural|automatic|computational|ai|gpt|chatgpt|llms?|mqm|evaluation|detection|classification|annotation)\b")

DOMAINS = {
 "education":  R(r"\b(education\w*|teach\w*|classroom|curricul\w*|pedagog\w*|students?|instruction\w*|school\w*|teacher\w*|assessment|textbooks?|efl|esl|language policy|language planning|syllabus)\b"),
 "processing": R(r"\b(processing|eye[- ]tracking|reaction times?|priming|lexical decision|erp|eeg|fmri|psycholinguistic\w*|word recognition|naming|parsing|cognitive|neural|vowelization|visual similarity|lexical access|attention|memory|n400|fixations?)\b"),
 "learning":   R(r"\b(learn\w*|acquisition|acquir\w*|l2|second language|foreign language|vocabulary|literacy|reading skills?|intervention|children|proficiency|bilingual\w*|dyslexi\w*|development\w*)\b"),
 "linguistics":R(r"\b(syntax|syntactic|morpholog\w*|phonolog\w*|phonetic\w*|semantic\w*|pragmatic\w*|dialect\w*|diglossi\w*|code[- ]?switch\w*|sociolinguistic\w*|grammar\w*|typolog\w*|corpus|discourse|orthograph\w*|lexicon|language contact|stylistic\w*)\b"),
}
CAT_PRIOR = {  # WoS category -> small prior for a domain (journal-level evidence, helps when abstracts are missing)
 "education": ["education & educational research", "education, scientific disciplines", "education, special"],
 "processing": ["psychology, experimental", "neurosciences", "psychology, multidisciplinary", "psychology"],
 "linguistics": ["linguistics", "language & linguistics"],
 "learning": ["psychology, developmental", "psychology, educational"],
}

# Research areas: what a paper is about. Score = regex hits, with the title counted three times.
AREAS = {
 "Teaching & learning Arabic (L2/foreign, curriculum, teachers)": R(r"\b(second language|foreign language|l2|aal2|non[- ]native|learners? of arabic|teaching arabic|arabic (teachers?|curriculum|textbooks?|instruction|classroom)|"
        r"curricul\w*|pedagog\w*|classroom\w*|teachers?|efl|esl|instruction\w*|language education|syllabus|educational|e[- ]learning|gamification|mobile[- ]assisted|vocabulary (size|knowledge|test|levels?)|proficiency|language skills?|assessment|test development|language test\w*)\b"),
 "Reading, literacy & writing development": R(r"\b(reading|literacy|dyslexi\w*|spelling|decoding|reading comprehension|writing (skills?|development|performance)|vowelization|vowelized|diacritic\w*|orthograph\w*|"
        r"phonological awareness|kindergarten|emergent literacy|handwriting|text simplification|readability)\b"),
 "Psycholinguistics & language processing": R(r"\b(eye[- ]tracking|erps?|eeg|fmri|n400|lexical decision|priming|reaction times?|word recognition|lexical access|sentence processing|garden[- ]path|"
        r"psycholinguistic\w*|neurolinguistic\w*|visual word|self[- ]paced|fixations?|cognitive processing|brain|neural (basis|correlates))\b"),
 "Bilingualism, code-switching & multilingualism": R(r"\b(bilingual\w*|code[- ]?switch\w*|code[- ]?mix\w*|multilingual\w*|trilingual\w*|translanguaging|heritage (language|speakers?)|language contact|language mixing|language maintenance|language shift|language use|maintain\w* arabic|mother tongue|home language|family language)\b"),
 "Dialects, diglossia & sociolinguistic variation": R(r"\b(dialect\w*|diglossi\w*|colloquial|vernacular|sociolinguistic\w*|language variation|variation|register|egyptian arabic|gulf arabic|levantine|moroccan arabic|jordanian|hijazi|najdi|"
        r"standard arabic|modern standard|msa|code of speech|accommodation)\b"),
 "Grammar & meaning (syntax, morphology, phonology, semantics, pragmatics)": R(r"\b(syntax|syntactic|morpholog\w*|phonolog\w*|phonetic\w*|semantic\w*|pragmatic\w*|grammar\w*|lexicon|lexical|verb\w*|noun\w*|clause\w*|particle|tense|aspect|"
        r"word order|agreement|negation|root[- ]and[- ]pattern|speech acts?|politeness|metaphor\w*|metonymy|typolog\w*)\b"),
 "Language policy, planning, attitudes & identity": R(r"\b(language polic\w*|language planning|language attitudes?|language ideolog\w*|standardi[sz]ation|official language|national language|language rights|linguistic identity|"
        r"vision 2030|medium of instruction|arabicization|arabization|language status|linguistic landscape)\b"),
 "Translation & interpreting": R(r"\b(translat\w*|interpret(?:ing|ation|er)s?|subtitl\w*|localization|dubbing|rendering)\b"),
 "Arabic NLP & language technology": R(r"\b(nlp|natural language processing|machine learning|deep learning|neural network|transformer|bert|llms?|large language models?|chatgpt|generative ai|speech recognition|"
        r"text classification|sentiment|named entity|dialect identification|annotation|dataset|chatbot|ocr|lemmati[sz]\w*|tokeni[sz]\w*)\b"),
 "Discourse, media & political language": R(r"\b(discourse|media|news|political|propaganda|social media|twitter|conflict|gaza|palestin\w*|genocide|ideolog\w*|rhetoric\w*|persuasi\w*|framing|critical discourse)\b"),
 "Qur'an, religious texts & classical Arabic scholarship": R(r"\b(qur.?an\w*|tafs[iî]r|hadith|exegesis|islamic|sibawayh|classical arabic|grammarians?|nahw|balagh\w*|tajw[iî]d|recitation|religious (text|discourse|language))\b"),
 "Clinical & speech-language (disorders, hearing, aphasia)": R(r"\b(language disorders?|developmental language|aphasia|stuttering|stammering|cochlear|hearing (loss|impair\w*)|speech therapy|speech[- ]language|sli\b|autism|dysarthria|voice disorders?|apraxia|specific language impairment|intellectual disabilit\w*)\b"),
}

METHODS = {
 "eye-tracking": R(r"eye[- ]?track\w*|fixation durations?|saccade"), "EEG / ERP / fMRI": R(r"\berps?\b|\beeg\b|fmri|n400|neuroimag\w*|event[- ]related"),
 "reaction-time experiment": R(r"lexical decision|reaction times?|priming|self[- ]paced|masked|naming task|visual world"),
 "survey / questionnaire": R(r"survey|questionnaire|likert|self[- ]report"), "interview / qualitative": R(r"interviews?|focus groups?|thematic analysis|qualitative|ethnograph\w*|case study|narrative inquiry"),
 "classroom intervention": R(r"quasi[- ]experiment\w*|intervention|randomi[sz]ed|pre[- ]?test|post[- ]?test|control group|experimental group"),
 "corpus study": R(r"corpus|corpora|treebank|concordanc\w*|frequency analysis"), "systematic review / meta-analysis": R(r"systematic review|meta[- ]analy\w*|scoping review|literature review|prisma"),
 "computational / NLP": R(r"machine learning|deep learning|neural|nlp|bert|large language model|llm|classifier|model performance"),
 "theoretical / conceptual": R(r"\bwe argue|theoretical|conceptual|framework|account of|proposal"),
}
POPS = {
 "children (L1)": R(r"\bchildren\b|\bkindergarten\b|primary school|preschool|grade \d|\bpupils?\b|\bdyslexi\w*"),
 "L2 / foreign learners": R(r"l2 learners|second language|foreign language|non[- ]native|learners of arabic|efl|esl|aal2|arabic as a (second|foreign)"),
 "bilinguals / heritage": R(r"bilingual\w*|heritage|code[- ]?switch\w*|multilingual\w*|translanguaging"),
 "university students": R(r"university students|undergraduate|college students|higher education"),
 "teachers": R(r"\bteachers?\b|teacher education|pre[- ]service"),
 "adults (L1)": R(r"native (arabic )?speakers|adult readers|adults\b"),
}

# Fields of study: branches of linguistics, in alphabetical order. A paper gets up to two; none -> OTHER_BRANCH.
# Teaching and reading research counts as Language Acquisition. Historical Linguistics is language change, not history
# topics.
BRANCHES = {
 "Dialectology": R(r"\b(dialect\w*|colloquial|vernacular|diglossi\w*|regional variet\w*|varieties of arabic|arabic variet\w*|egyptian arabic|levantine|gulf arabic|moroccan arabic|darija|algerian arabic|tunisian arabic|libyan arabic|"
        r"jordanian arabic|syrian arabic|lebanese arabic|palestinian arabic|iraqi arabic|yemeni arabic|sudanese arabic|saudi arabic|hijazi|najdi|emirati|kuwaiti|omani arabic|bedouin|maltese)\b"),
 "Discourse Analysis": R(r"\b(discourse\w*|critical discourse|rhetoric\w*|persuasi\w*|framing|argumentat\w*|genre analysis|move analysis|metadiscours\w*|hedg\w*|cohesi\w*|coherence|text linguistics|"
        r"narrative structure|conversation analysis|news reports?|editorials?)\b"),
 "Historical Linguistics": R(r"\b(historical linguistics?|diachron\w*|language change|sound change|semantic change|etymolog\w*|grammaticali[sz]ation|proto[- ]semitic|semitic languages|comparative semitic|old arabic|"
        r"pre[- ]islamic arabic|epigraph\w*|inscriptions?|loanwords?|lexical borrowing|historical development of (the )?arabic|evolution of (the )?arabic)\b"),
 "Language Acquisition": R(r"\b(acquisition|acquir\w*|second language|foreign language|l1|l2|efl|esl|aal2|learners?|(?<!machine )(?<!deep )(?<!transfer )learning|teach\w*|classroom\w*|curricul\w*|pedagog\w*|"
        r"instruction\w*|syllab(us|i|uses)|textbooks?|students?|proficiency|vocabulary|literacy|reading|spelling|writing skills?|dyslexi\w*|child language|language development|language education|e[- ]learning)\b"),
 "Morphology": R(r"\b(morpholog\w*|morphem\w*|root[- ]and[- ]pattern|roots? and patterns?|templatic|broken plurals?|plurals?|inflection\w*|derivation\w*|word formation|affix\w*|suffix\w*|prefix\w*|clitics?|"
        r"verb forms?|nominal patterns?|morphosyntax|morpho[- ]?syntactic)\b"),
 "NLP": R(r"\b(nlp|natural language processing|machine learning|deep learning|neural networks?|transformers?|bert|arabert|llms?|large language models?|language models?|chatgpt|gpt[- ]?\d?|generative ai|"
        r"speech recognition|asr|text classification|sentiment\w*|named entit\w*|dialect identification|tokeni[sz]\w*|lemmati[sz]\w*|ocr|datasets?|classifiers?|machine translation|word embeddings?)\b"),
 "Phonetics": R(r"\b(phonetic\w*|acoustic\w*|articulator\w*|formants?|voice onset time|vot|spectral|pharyngeal\w*|emphatics?|emphasis spread|vowel (duration|quality|space)|fundamental frequency|f0|"
        r"speech perception|speech production|pronunciation|accent|accents|accented|consonants?)\b"),
 "Phonology": R(r"\b(phonolog\w*|phonem\w*|syllables?|syllabic|syllabification|word stress|stress (assignment|patterns?)|prosod\w*|intonation\w*|assimilation|gemination|geminates?|optimality theory|"
        r"vowel harmony|epenthe\w*|phonotactic\w*|segmental|suprasegmental)\b"),
 "Pragmatics": R(r"\b(pragmatic\w*|speech acts?|politeness|impoliteness|implicatures?|apolog\w*|requests?|compliments?|refusals?|greetings?|deixis|deictic|presupposition\w*|discourse markers?|address terms?|"
        r"terms of address|face[- ]threatening|humou?r|irony|sarcasm)\b"),
 "Psycholinguistics": R(r"\b(psycholinguistic\w*|neurolinguistic\w*|eye[- ]?tracking|eye movements?|fixations?|erps?|eeg|fmri|n400|p600|priming|primed|lexical decision|reaction times?|response times?|"
        r"word recognition|visual word|lexical access|lexical processing|(?<!social )(?<!cultural )(?<!gender )(?<!sociocultural )norms|normative data|sentence processing|self[- ]paced|masked|naming task|working memory|cognitive processing)\b"),
 "Semantics": R(r"\b(semantic\w*|meanings?|metaphor\w*|metonym\w*|polysem\w*|synonym\w*|antonym\w*|lexical relations?|lexicograph\w*|dictionar\w*|lexicon|conceptual\w*|cognitive linguistics|"
        r"frame semantics|idioms?|idiomatic|collocations?|connotation\w*|euphemism\w*)\b"),
 "Sociolinguistics": R(r"\b(sociolinguistic\w*|language attitudes?|attitudes towards? (arabic|languages?)|language ideolog\w*|linguistic identity|language and identity|identity|code[- ]?switch\w*|code[- ]?mix\w*|"
        r"bilingual\w*|multilingual\w*|translanguaging|language polic\w*|language planning|linguistic landscapes?|language variation|language contact|language maintenance|language shift|"
        r"heritage language|language use|prestige|language vitality)\b"),
 "Syntax": R(r"\b(syntax|syntactic\w*|word order|clauses?|clausal|subject[- ]verb agreement|gender agreement|agreement (patterns?|morphology|features?)|negation|case marking|complementi[sz]ers?|"
        r"wh[- ]questions?|minimalis\w*|generative grammar|phrase structure|null subjects?|verbless|nominal sentences?|verbal sentences?|ellipsis|passive (voice|constructions?|sentences?)|construct state|idafa|sluicing|stranding|wh[- ]phrases?|wh[- ]movement|resumpti\w*|islands?|coordination|c[- ]command)\b"),
 "Translation": R(r"\b(translat\w*|interpreting|interpreters?|subtitl\w*|dubbing|audiovisual translation|locali[sz]ation|transcreation)\b"),
}
OTHER_BRANCH = "Other / applied"
BRANCH_NAMES = list(BRANCHES) + [OTHER_BRANCH]


def norm_text(text):
    """Drop apostrophes so "Qur'an" and "Qur’an" match the same patterns."""
    return text.replace("’", "").replace("'", "")


def count(pattern, text):
    return len(pattern.findall(text))


def scope_of(title, abstract, text, categories):
    """Returns (scope, adjacent_type, out_reason, why) for one paper."""
    n_core = count(CORE, text)
    n_out = count(OUT, norm_text(title + " " + abstract))
    adjacent = {kind: count(p, text) for kind, p in ADJ.items()}
    best_adjacent = max(adjacent, key=adjacent.get) if max(adjacent.values()) >= 2 else ""
    category_out = bool(OUT_CATS.search(categories)) and not CORE_CATS.search(categories)

    lit_title = count(LIT, LIT_LINGUISTIC_USE.sub("", norm_text(title)))
    lit_abstract = count(LIT, LIT_LINGUISTIC_USE.sub("", norm_text(abstract)))
    protected = bool(EDU_TITLE.search(title)) or (bool(LING_TITLE.search(title)) and lit_abstract < 4)
    machine_translation = TRANS_TITLE.search(title) and TECH_TITLE.search(title)
    is_literature = (lit_title >= 1 or (lit_abstract >= 4 and n_core < 8)) and not protected and not machine_translation

    if is_literature:
        return "out", "", "literature",             "literature: title_hits=%d abstract_hits=%d core_terms=%d" % (lit_title, lit_abstract, n_core)
    if (n_out >= 3 and n_out >= n_core) or (category_out and n_out >= 1 and n_core < 4):
        return "out", "", "non-language topic", "out-of-scope terms=%d cat_out=%s" % (n_out, category_out)
    if best_adjacent and n_core < 5 + adjacent[best_adjacent]:
        return "adjacent", best_adjacent, "", "adjacent:%s core_terms=%d" % (best_adjacent, n_core)
    if n_core >= 3 or (CORE_CATS.search(categories) and n_core >= 2):
        return "core", "", "", "core_terms=%d" % n_core
    return "adjacent", best_adjacent or "weak language signal", "", "core_terms=%d (weak)" % n_core


def domains_of(text, categories):
    """Returns (scores, labels). The journal's WoS category adds 2 to its domain."""
    scores = {d: count(p, text) for d, p in DOMAINS.items()}
    for domain, cats in CAT_PRIOR.items():
        if any(c in categories for c in cats):
            scores[domain] += 2
    labels = [d for d, v in scores.items() if v >= 2]
    if not labels and max(scores.values()) >= 1:
        labels = [max(scores, key=scores.get)]
    return scores, labels


def areas_of(text):
    """Up to two areas that score at least 3 and at least 60% of the best area."""
    scores = {area: count(p, text) for area, p in AREAS.items()}
    top = max(scores.values())
    if top < 3:
        return []
    ranked = sorted(scores, key=scores.get, reverse=True)
    return [a for a in ranked if scores[a] >= max(3, 0.6 * top)][:2]


def branches_of(text):
    """Up to two branches of linguistics, strongest first. A branch needs a score of at least 2 (one title hit, or two
    abstract hits); a second branch also needs at least 40% of the first one's score."""
    scores = {b: count(p, text) for b, p in BRANCHES.items()}
    ranked = [b for b in sorted(scores, key=scores.get, reverse=True) if scores[b] >= 2]
    if not ranked:
        return [OTHER_BRANCH]
    top = scores[ranked[0]]
    return [b for b in ranked if scores[b] >= 0.4 * top][:2]


def annotate(rows):
    excluded = exclusions.excluded_areas()
    for r in rows:
        title, abstract = r.get("title") or "", r.get("abstract") or ""
        text = norm_text((title + " ") * 3 + abstract)          # title counts three times
        categories = (r.get("wos_categories") or "").lower()

        scope, adjacent_type, out_reason, why = scope_of(title, abstract, text, categories)
        scores, labels = domains_of(text, categories)
        r["domain_scores"] = json.dumps(scores)
        r["domain_list"] = labels
        r["domains"] = "|".join(labels)
        r["primary"] = max(scores, key=scores.get) if labels else "unlabeled"
        r["methods"] = [m for m, p in METHODS.items() if p.search(text)]
        r["populations"] = [m for m, p in POPS.items() if p.search(text)]
        r["areas"] = areas_of(text)
        r["area"] = r["areas"][0] if r["areas"] else "Unclassified"
        r["branches"] = branches_of(text)
        r["branch"] = r["branches"][0]

        why = [why]
        if scope != "out" and any(exclusions.name_key(r["area"]).startswith(e) for e in excluded):
            scope, adjacent_type, out_reason = "out", "", "excluded area: " + r["area"]
            why.append("area excluded by you")
        r["scope"] = scope
        r["adjacent_type"] = adjacent_type
        r["out_reason"] = out_reason
        r["scope_why"] = "; ".join(why)
    return rows
