"""Build the public website into ./site  (static files for GitHub Pages).   python run.py --site
index.html (plain-language guide) + explorer.html + map.html + papers.csv + questions.json. No abstracts are republished (copyright)."""
import os, sys, html, datetime, collections as C
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import util, explorer, make_map

CODE_REPO = "https://github.com/AlaaAlzahrani/arabic-research-monitor"
AUTHOR = "Alaa Alzahrani"
AREA_PLAIN = {   # one plain sentence per research area (keys are matched by their first words)
    "Teaching & learning Arabic": "How Arabic is taught and learned as a second or foreign language: courses, teachers, tests, vocabulary, apps.",
    "Grammar & meaning": "How Arabic works inside: word forms, sentence structure, sounds, and what words and phrases mean in use.",
    "Translation & interpreting": "Moving between Arabic and other languages: translation, subtitles, interpreting, and machine translation.",
    "Discourse, media": "How Arabic is used in news, social media and public speech, and what that reveals.",
    "Dialects, diglossia": "Everyday spoken Arabic versus formal written Arabic, and how regional dialects differ.",
    "Bilingualism, code-switching": "People who use Arabic with another language, and how they mix and switch between them.",
    "Reading, literacy": "How children and adults learn to read and write Arabic, and why it can be hard.",
    "Arabic NLP": "Computers working with Arabic text and speech: search, chatbots, detection tools.",
    "Language policy": "Rules, attitudes and identity: which language is used where, and what people think about it.",
    "Psycholinguistics": "What happens in the mind and brain when people understand and produce Arabic.",
    "Clinical & speech-language": "Speech and language difficulties (for example stuttering) in Arabic speakers.",
}
def plain(area):
    return next((v for k, v in AREA_PLAIN.items() if area.startswith(k)), "")

def build(site_dir="site"):
    os.makedirs(site_dir, exist_ok=True)
    data = explorer.build(out_path=os.path.join(site_dir, "explorer.html"), public=True)
    make_map.build(out_path=os.path.join(site_dir, "map.html"), public=True)
    P, Q, M = data["papers"], data["questions"], data["meta"]
    cols = ["doi", "title", "journal", "year", "area", "scope", "question", "summary", "problem", "method", "results", "eli5", "keywords", "oa_link"]
    util.write_csv(os.path.join(site_dir, "papers.csv"), [{"doi": p["doi"], "title": p["t"], "journal": p["j"], "year": p["y"], "area": p["area"], "scope": p["sc"], "question": p["q"],
        "summary": p["s"], "problem": p["p"], "method": p["m"], "results": p["r"], "eli5": p["e5"], "keywords": "; ".join(p["k"]), "oa_link": p["oa"]} for p in P], cols)
    util.save_json(os.path.join(site_dir, "questions.json"), [{"question": q["title"], "answer": q["answer"], "status": q["status"], "area": q["area"],
        "claims": q["claims"], "papers": [P[i]["doi"] for i in q["papers"]]} for q in Q], indent=1)
    open(os.path.join(site_dir, ".nojekyll"), "w").close()
    areas = C.Counter(p["area"] for p in P).most_common(); top = areas[0][1]
    yrs = C.Counter(p["y"] for p in P)
    bars = "".join('<div class="bar"><div class="bl"><b>%s</b><span>%s</span></div><div class="bt"><i style="width:%d%%"></i><em>%d</em></div></div>'
                   % (html.escape(a.split(" (")[0]), html.escape(plain(a)), max(3, round(100 * n / top)), n) for a, n in areas)
    ans = M["answered"]; ver = M["verified"]
    page = INDEX.replace("__BARS__", bars).replace("__N__", f"{M['n']:,}").replace("__J__", str(len({p["j"] for p in P}))).replace("__AI__", f"{M['ai']:,}") \
        .replace("__Q__", str(M["nq"])).replace("__ANS__", str(ans)).replace("__VER__", str(ver)).replace("__YEARS__", html.escape(" · ".join("%s: %d" % kv for kv in sorted(yrs.items())))) \
        .replace("__CODE__", CODE_REPO).replace("__AUTHOR__", AUTHOR).replace("__DATE__", datetime.date.today().strftime("%d %B %Y")) \
        .replace("__EXT__", html.escape(M["models"]["extract"])).replace("__WRITE__", html.escape(M["models"]["write"])).replace("__VERIFY__", html.escape(M["models"]["verify"]))
    open(os.path.join(site_dir, "index.html"), "w", encoding="utf-8").write(page)
    print("Site written to %s/  (index.html, explorer.html, map.html, papers.csv, questions.json)" % site_dir)

INDEX = r'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>What is new in Arabic language research? A plain-language guide</title>
<meta name="description" content="A readable guide to __N__ recent papers on the Arabic language from Web of Science-indexed journals: questions, plain summaries, an interactive map, and the code to reproduce it.">
<style>:root{--ink:#1b1f24;--mut:#5b6672;--line:#dde2e8;--b:#1f5fd0;--bg:#f6f7f9}*{box-sizing:border-box}body{margin:0;font:17px/1.6 Georgia,"Times New Roman",serif;color:var(--ink);background:#fff}
h1,h2,h3,.ui{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif}.wrap{max-width:860px;margin:0 auto;padding:0 20px}header{background:var(--bg);border-bottom:1px solid var(--line);padding:44px 0 34px}
h1{font-size:34px;line-height:1.2;margin:0 0 10px}.lead{font-size:20px;color:#2b333b;margin:0}h2{font-size:24px;margin:44px 0 8px}p{margin:10px 0}.mut{color:var(--mut);font-size:15px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:22px 0 0}.card{display:block;text-decoration:none;color:inherit;background:#fff;border:1px solid var(--line);border-radius:12px;padding:14px 16px}
.card:hover{border-color:var(--b);box-shadow:0 2px 10px rgba(31,95,208,.12)}.card b{display:block;font-family:system-ui,sans-serif;font-size:16px;color:var(--b)}.card span{font-size:14.5px;color:var(--mut)}
.nums{display:flex;flex-wrap:wrap;gap:10px 28px;margin:22px 0 0;font-family:system-ui,sans-serif}.nums div{min-width:120px}.nums b{display:block;font-size:28px}.nums span{font-size:13.5px;color:var(--mut)}
.bar{margin:14px 0}.bl{display:flex;flex-direction:column;font-family:system-ui,sans-serif;font-size:14.5px}.bl b{font-size:15.5px}.bl span{color:var(--mut)}.bt{background:#eef1f5;border-radius:6px;height:22px;position:relative;margin-top:4px}
.bt i{display:block;height:100%;background:#3d7be0;border-radius:6px}.bt em{position:absolute;right:8px;top:0;font:600 13px/22px system-ui,sans-serif;color:#1b1f24;font-style:normal}
.note{background:#fff8e1;border:1px solid #f0e2b8;border-radius:10px;padding:12px 16px;margin:16px 0}ol.steps{padding-left:22px}ol.steps li{margin:8px 0}
pre{background:#0f1720;color:#e6edf3;border-radius:10px;padding:14px 16px;overflow:auto;font:14px/1.5 ui-monospace,Consolas,monospace}code{font-family:ui-monospace,Consolas,monospace;font-size:.92em;background:#eef1f5;padding:1px 5px;border-radius:4px}pre code{background:none;padding:0}
a{color:var(--b)}footer{border-top:1px solid var(--line);margin-top:50px;padding:22px 0 40px;color:var(--mut);font-size:14.5px;font-family:system-ui,sans-serif}details{margin:8px 0}summary{cursor:pointer;font-family:system-ui,sans-serif;font-weight:600}</style>
<header><div class=wrap><h1>What is new in research on the Arabic language?</h1>
<p class=lead>A plain-language guide to __N__ recent scientific papers (2024 to 2026) about Arabic: how it is taught, learned, spoken, translated and processed by computers.</p>
<div class=cards><a class=card href="explorer.html"><b>Explore the questions</b><span>What researchers ask, with short answers and plain summaries.</span></a>
<a class=card href="map.html"><b>See the map</b><span>Every paper as a dot; nearby dots are about similar things.</span></a>
<a class=card href="papers.csv"><b>Download the data</b><span>One spreadsheet, free to reuse.</span></a>
<a class=card href="#replicate"><b>Reproduce it</b><span>Steps and code to rebuild this yourself.</span></a></div>
<div class=nums><div><b>__N__</b><span>papers</span></div><div><b>__J__</b><span>journals</span></div><div><b>__Q__</b><span>shared questions</span></div><div><b>__VER__</b><span>checked answers</span></div></div></div></header>
<main class=wrap>
<h2>In a nutshell</h2>
<p>Thousands of papers about Arabic come out every year, scattered across many journals and many fields. This site gathers the recent ones and makes them easy to browse, without needing to know the jargon.</p>
<ul><li><b>What is included.</b> Papers from 2024 onward in which Arabic is the language being studied (teaching and learning, grammar, speech and reading, translation, computing). Only journals indexed in the Web of Science are kept, as a rough quality filter.</li>
<li><b>What you get for each paper.</b> The main question it asks, what was found, a two-sentence summary, and a version a five-year-old could follow.</li>
<li><b>What is left out.</b> Studies of literature (poetry, novels), politics, history and health, because they answer different kinds of questions.</li></ul>
<div class=note><b>Please read:</b> the summaries are written by an AI from each paper's abstract only. They can be wrong or too simple. Treat them as a signpost, then open the article (every entry links to it) before you rely on anything.</div>
<h2>The main areas of research</h2><p class=mut>Each paper is placed in one area by simple keyword rules, so a few will be in the wrong box. Numbers are papers.</p>
__BARS__
<p class=mut>By year: __YEARS__ (2026 is a partial year).</p>
<h2>How to use it</h2>
<ol class=steps><li>Open the <a href="explorer.html">explorer</a> and pick an area on the left, or type a word such as <i>vowels</i> or <i>heritage speakers</i>.</li>
<li>Read a question and its short answer. The coloured label says how well the answer held up: <b>verified</b> (every claim matched the papers), <b>partly verified</b>, or <b>no consensus</b>.</li>
<li>Open "Show the papers", read the summaries, and click the DOI to reach the original.</li>
<li>Prefer to wander? The <a href="map.html">map</a> places similar papers close together. Colour it by area, year or method.</li></ol>
<h2>How it was made, in five steps</h2>
<ol class=steps><li><b>Collect.</b> Search the open scholarly database OpenAlex for papers that mention Arabic, 2024 onward.</li>
<li><b>Keep indexed journals.</b> Match each journal against Clarivate's Master Journal List of Web of Science journals, then review the journal list by hand and remove poor fits.</li>
<li><b>Sort.</b> Rules decide whether a paper is really about Arabic as a language, which area it belongs to, and drop literature, politics, history and health topics.</li>
<li><b>Summarise.</b> An AI model (__EXT__) reads each abstract and writes the question, method, result, summary and the five-year-old version (__AI__ papers so far).</li>
<li><b>Group and check.</b> Papers asking the same thing are merged into one question; __WRITE__ writes an answer from their results and a different model, __VERIFY__, checks each claim (__ANS__ answered, __VER__ fully verified).</li></ol>
<h2 id=replicate>Reproduce it yourself</h2>
<p>Everything here is produced by one small Python project. You need Python 3.8 or later, a free <a href="https://openalex.org">OpenAlex</a> key, the Web of Science Master Journal List as a CSV file (free download from Clarivate, not redistributed here), and, for the AI steps, an Anthropic API key (the 50-paper trial costs very little).</p>
<pre><code>git clone __CODE__.git
cd arabic-research-monitor
pip install -r requirements.txt

# put your keys in a file named .env
#   OPENALEX_API_KEY=...
#   ANTHROPIC_API_KEY=...
# put the Master Journal List CSV at data/mjl.csv

python run.py --test            # 2-minute check that everything works
python run.py                   # collect (about an hour; Ctrl+C is safe, run again to resume)
python run.py --journals        # open output/journals_review.html and mark journals to drop
python run.py --apply-exclusions
python run.py --enrich --limit 50   # trial of the AI summaries
python run.py --enrich
python run.py --questions
python run.py --site            # builds the website folder: site/</code></pre>
<details><summary>Change what counts as in scope</summary><p>Plain text files in <code>data/</code> control it: <code>excluded_journals.txt</code> (journals to drop), <code>excluded_areas.txt</code> (research areas to drop), <code>excluded_topics.txt</code> (keyword groups such as politics or health). Edit, rerun, done.</p></details>
<details><summary>What could go wrong</summary><p>Indexing is judged by the journal, not the paper. The Master Journal List file used here does not say which index a journal is in, so some journals indexed only in the Emerging Sources Citation Index may be present; the review page is there to catch those. Area and scope labels are keyword rules and have not been validated against human coders. AI summaries can be inaccurate, and "verified" means a second model agreed, not that a person did.</p></details>
<details><summary>Data and licence</summary><p>Paper records come from OpenAlex (CC0). The summaries and answers on this site are AI-generated from titles and abstracts; abstracts themselves are not republished. Code: see the repository. Please cite the original papers, not this site.</p></details>
</main>
<footer><div class=wrap>__AUTHOR__ · built __DATE__ · <a href="__CODE__">code</a> · <a href="questions.json">questions.json</a> · <a href="papers.csv">papers.csv</a></div></footer></html>'''
if __name__ == "__main__": build()
