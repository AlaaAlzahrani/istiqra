"""Transparent rule-based labels. Every label comes from a regex or a WoS-category rule you can read and edit.
annotate(rows) adds: scope (core|adjacent|out), adjacent_type, domain_list, primary, methods, populations, why."""
import re, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exclusions

def R(p): return re.compile(p, re.I)

# ---- language-science evidence (what makes a paper "core Arabic language research")
CORE = R(r"\b(arabic language|teach\w* arabic|arabic (teachers?|curriculum|textbooks?|instruction|learners?|grammar|reading|writing|vocabulary|skills)|reading|read aloud|word recognition|lexical|orthograph\w*|diacritic\w*|vowel\w*|phonolog\w*|phonetic\w*|morpholog\w*|syntax|syntactic|"
         r"semantic\w*|dialect\w*|diglossi\w*|bilingual\w*|multilingual\w*|code[- ]?switch\w*|vocabulary|grammar|l2|l1|efl|esl|second language|"
         r"foreign language|literacy|spelling|comprehension|acquisition|psycholinguistic\w*|sociolinguistic\w*|pragmatic\w*|language policy|"
         r"language planning|language teaching|language learning|language education|speakers?|learners?|eye[- ]tracking|priming|corpus linguistics|"
         r"discourse analysis|pronunciation|translanguaging|heritage language)\b")
# ---- adjacent types: language-related but not language science proper
ADJ = {
 "nlp":        R(r"\b(natural language processing|nlp|machine translation|deep learning|neural network|transformer|bert|large language models?|llms?|sentiment|dialect identification|speech recognition|text classification|named entity|chatbot|generative ai|chatgpt|detection)\b"),
 "religious_text": R(r"\b(qur.?an\w*|koran|tafs[iî]r|hadith|exegesis|quranic|recitation|tajw[iî]d)\b"),
 "translation": R(r"\b(translation|translator|interpreting|interpreter|subtitl\w*)\b"),
 "media_politics": R(r"\b(political|politics|propaganda|media discourse|news|twitter|social media|hamas|palestin\w*|israel\w*|gaza)\b"),
}
# ---- out of scope: Arabic only as a population/label/place, not as language under study
OUT = R(r"\b(psychometric\w*|validation of the arabic|arabic version|arabic[- ]language version|cross[- ]cultural adaptation|translation and validation|"
        r"factor analysis|confirmatory factor|cronbach|reliability and validity|patients?|clinical|depress\w*|anxiety|covid|health|nurs\w*|medical|"
        r"cancer|diabetes|therapy|archaeolog\w*|excavation|medieval|manuscript|caliphate|ottoman|crusad\w*|century|dynasty|travel account|"
        r"jurisprudence|fiqh|islamic law|sharia|theolog\w*|sufi\w*|economics|finance|marketing|consumer|banking|engineering|energy|climate|"
        r"agricultur\w*|geolog\w*|arabic gum|gum arabic)\b")
OUT_CATS = R(r"\b(medicine|nursing|public, environmental|health|oncology|psychiatry|pharmac|surgery|business|economics|management|engineering|"
             r"law|religion|history|archaeology|asian studies|area studies|political science|international relations|geography)\b")
CORE_CATS = R(r"\b(linguistics|language & linguistics|education|educational research|psychology, experimental|psychology, developmental|"
              r"psychology, educational|neurosciences|audiology|speech-language|communication)\b")


# ---- literature: papers whose OBJECT of study is literary works (poetry, novels, criticism). Removed from scope.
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

# ---- research AREAS (what the paper is about). Scores = regex hits, title counted 3x. Edit freely.
AREAS = {
 "Teaching & learning Arabic (L2/foreign, curriculum, teachers)": R(r"\b(second language|foreign language|l2|aal2|non[- ]native|learners? of arabic|teaching arabic|arabic (teachers?|curriculum|textbooks?|instruction|classroom)|"
        r"curricul\w*|pedagog\w*|classroom\w*|teachers?|efl|esl|instruction\w*|language education|syllabus|educational|e[- ]learning|gamification|mobile[- ]assisted|vocabulary (size|knowledge|test|levels?)|proficiency|language skills?|assessment|test development|language test\\w*)\b"),
 "Reading, literacy & writing development": R(r"\b(reading|literacy|dyslexi\w*|spelling|decoding|reading comprehension|writing (skills?|development|performance)|vowelization|vowelized|diacritic\w*|orthograph\w*|"
        r"phonological awareness|kindergarten|emergent literacy|handwriting|text simplification|readability)\b"),
 "Psycholinguistics & language processing": R(r"\b(eye[- ]tracking|erps?|eeg|fmri|n400|lexical decision|priming|reaction times?|word recognition|lexical access|sentence processing|garden[- ]path|"
        r"psycholinguistic\w*|neurolinguistic\w*|visual word|self[- ]paced|fixations?|cognitive processing|brain|neural (basis|correlates))\b"),
 "Bilingualism, code-switching & multilingualism": R(r"\b(bilingual\w*|code[- ]?switch\w*|code[- ]?mix\w*|multilingual\w*|trilingual\w*|translanguaging|heritage (language|speakers?)|language contact|language mixing|language maintenance|language shift|language use|maintain\\w* arabic|mother tongue|home language|family language)\b"),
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

def _norm(t): return t.replace("’", "").replace("'", "")

def annotate(rows):
    _ex_areas = exclusions.excluded_areas()
    for r in rows:
        text = _norm((r.get("title", "") + " ") * 3 + (r.get("abstract") or ""))
        cats = (r.get("wos_categories") or "").lower()
        n_core = len(CORE.findall(text)); n_out = len(OUT.findall(_norm(r.get("title", "") + " " + (r.get("abstract") or ""))))
        adj = {k: len(p.findall(text)) for k, p in ADJ.items()}
        best_adj = max(adj, key=adj.get) if max(adj.values()) >= 2 else ""
        cat_out = bool(OUT_CATS.search(cats)) and not CORE_CATS.search(cats)
        why = []
        t_clean = LIT_LINGUISTIC_USE.sub("", _norm(r.get("title", "")))
        a_clean = LIT_LINGUISTIC_USE.sub("", _norm(r.get("abstract") or ""))
        lt, la = len(LIT.findall(t_clean)), len(LIT.findall(a_clean))
        r["out_reason"] = ""
        protected = bool(EDU_TITLE.search(r.get("title", ""))) or (bool(LING_TITLE.search(r.get("title", ""))) and la < 4)
        is_lit = (lt >= 1 or (la >= 4 and n_core < 8)) and not protected and not (TRANS_TITLE.search(r.get("title", "")) and TECH_TITLE.search(r.get("title", "")))
        if is_lit:
            scope = "out"; best_adj = ""; r["out_reason"] = "literature"; why.append("literature: title_hits=%d abstract_hits=%d core_terms=%d" % (lt, la, n_core))
        elif (n_out >= 3 and n_out >= n_core) or (cat_out and n_out >= 1 and n_core < 4):
            scope = "out"; r["out_reason"] = "non-language topic"; why.append("out-of-scope terms=%d cat_out=%s" % (n_out, cat_out))
        elif best_adj and n_core < 5 + adj[best_adj]:
            scope = "adjacent"; why.append("adjacent:%s core_terms=%d" % (best_adj, n_core))
        elif n_core >= 3 or CORE_CATS.search(cats) and n_core >= 2:
            scope = "core"; why.append("core_terms=%d" % n_core)
        else:
            scope = "adjacent"; best_adj = best_adj or "weak language signal"; why.append("core_terms=%d (weak)" % n_core)
        # ---- domains: keyword scores + journal-category prior
        sc = {d: len(p.findall(text)) for d, p in DOMAINS.items()}
        for d, cs in CAT_PRIOR.items():
            if any(c in cats for c in cs): sc[d] += 2
        labels = [d for d, v in sc.items() if v >= 2]
        if not labels and max(sc.values()) >= 1: labels = [max(sc, key=sc.get)]
        r["domain_scores"] = json.dumps(sc)
        r["domain_list"] = labels
        r["domains"] = "|".join(labels)
        r["primary"] = max(sc, key=sc.get) if labels else "unlabeled"
        if labels and r["primary"] not in labels: r["primary"] = labels[0]
        r["scope"] = scope; r["adjacent_type"] = best_adj if scope == "adjacent" else ""
        r["methods"] = [m for m, p in METHODS.items() if p.search(text)]
        r["populations"] = [m for m, p in POPS.items() if p.search(text)]
        asc = {a: len(p.findall(text)) for a, p in AREAS.items()}
        top = max(asc.values()); ranked = sorted(asc, key=asc.get, reverse=True)
        r["areas"] = [a for a in ranked if asc[a] >= max(3, 0.6 * top)][:2] if top >= 3 else []
        r["area"] = r["areas"][0] if r["areas"] else "Unclassified"
        if scope != "out" and _ex_areas and any(exclusions._name(r["area"]).startswith(e) for e in _ex_areas):
            scope = "out"; r["scope"] = "out"; r["out_reason"] = "excluded area: " + r["area"]; why.append("area excluded by you"); r["adjacent_type"] = ""
        r["scope_why"] = "; ".join(why)
    return rows
