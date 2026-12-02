"""The public website, as static files for GitHub Pages:  python run.py --site  ->  docs/
index.html (the guide), explorer.html, map.html, papers.csv, questions.json. Abstracts are never republished."""
import collections
import datetime
import html
import os
from urllib.parse import quote

import explorer
import make_map
import util

SITE_DIR = "docs"
CODE_REPO = "https://github.com/AlaaAlzahrani/arabic-research-monitor"
AUTHOR = "Alaa Alzahrani"
TOP_QUESTIONS = 6

# One plain sentence per research area. Keys match the start of the area names in labeling.AREAS.
AREA_PLAIN = {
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

PAPER_COLUMNS = ["doi", "title", "journal", "year", "area", "scope", "question", "summary", "problem", "method",
                 "results", "eli5", "keywords", "oa_link"]


def plain(area):
    return next((text for start, text in AREA_PLAIN.items() if area.startswith(start)), "")


def short(area):
    """'Translation & interpreting (...)' -> 'Translation & interpreting'"""
    return area.split(" (")[0]


def write_data_files(site_dir, papers, questions):
    util.write_csv(os.path.join(site_dir, "papers.csv"),
                   [{"doi": p["doi"], "title": p["t"], "journal": p["j"], "year": p["y"], "area": p["area"],
                     "scope": p["sc"], "question": p["q"], "summary": p["s"], "problem": p["p"], "method": p["m"],
                     "results": p["r"], "eli5": p["e5"], "keywords": "; ".join(p["k"]), "oa_link": p["oa"]}
                    for p in papers], PAPER_COLUMNS)
    util.save_json(os.path.join(site_dir, "questions.json"),
                   [{"question": q["title"], "answer": q["answer"], "status": q["status"], "area": q["area"],
                     "claims": q["claims"], "papers": [papers[i]["doi"] for i in q["papers"]]} for q in questions],
                   indent=1)


def question_items(questions):
    """The most-asked questions (most papers first), each linking to itself in the explorer."""
    top = sorted(questions, key=lambda q: -len(q["papers"]))[:TOP_QUESTIONS]
    return "".join(
        '<li><a href="explorer.html#q=%s">%s</a><span class=meta>%d papers · %s · %s</span></li>'
        % (quote(q["title"]), html.escape(q["title"]), len(q["papers"]), html.escape(short(q["area"])),
           html.escape(q["status"]))
        for q in top)


def area_items(papers):
    counts = collections.Counter(p["area"] for p in papers).most_common()
    biggest = counts[0][1]
    return "".join(
        '<li><div class=area-head><a href="explorer.html#area=%s">%s</a><span class=count>%d</span></div>'
        '<p>%s</p><div class=bar aria-hidden=true><i style="width:%d%%"></i></div></li>'
        % (quote(area), html.escape(short(area)), n, html.escape(plain(area)), max(2, round(100 * n / biggest)))
        for area, n in counts)


def build(site_dir=SITE_DIR):
    os.makedirs(site_dir, exist_ok=True)
    data = explorer.build(out_path=os.path.join(site_dir, "explorer.html"), public=True)
    make_map.build(out_path=os.path.join(site_dir, "map.html"), public=True)
    papers, questions, meta = data["papers"], data["questions"], data["meta"]
    write_data_files(site_dir, papers, questions)
    open(os.path.join(site_dir, ".nojekyll"), "w").close()      # serve the files as they are, no Jekyll build

    years = sorted({str(p["y"]) for p in papers if p["y"]})
    values = {
        "N": "{:,}".format(meta["n"]),
        "J": "{:,}".format(len({p["j"] for p in papers})),
        "Q": str(meta["nq"]),
        "VER": str(meta["verified"]),
        "AI": "{:,}".format(meta["ai"]),
        "FIRST_YEAR": years[0] if years else "",
        "LAST_YEAR": years[-1] if years else "",
        "QUESTIONS": question_items(questions),
        "AREAS": area_items(papers),
        "N_AREAS": str(len({p["area"] for p in papers})),
        "EXTRACT_MODEL": html.escape(meta["models"]["extract"]),
        "WRITE_MODEL": html.escape(meta["models"]["write"]),
        "VERIFY_MODEL": html.escape(meta["models"]["verify"]),
        "CODE": CODE_REPO,
        "AUTHOR": html.escape(AUTHOR),
        "DATE": datetime.date.today().strftime("%d %B %Y").lstrip("0"),
    }
    page = util.template("index.html")
    for name, value in values.items():
        page = page.replace("__%s__" % name, value)
    util.write_text(os.path.join(site_dir, "index.html"), page)
    print("Site written to %s/  (index.html, explorer.html, map.html, papers.csv, questions.json)" % site_dir)


if __name__ == "__main__":
    build()
