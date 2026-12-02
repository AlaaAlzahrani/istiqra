"""The public website, as static files for GitHub Pages:  python run.py --site  ->  docs/
index.html (the guide), new.html (what's new), explorer.html, map.html, papers.csv, questions.json.
Abstracts are never republished."""
import collections
import datetime
import html
import os
import re
import shutil
from urllib.parse import quote

import arabic
import explorer
import make_map
import util

SITE_DIR = "docs"
SITE_URL = "https://alaaalzahrani.github.io/istiqra/"   # GitHub Pages address, for share previews
PAGES = ("index.html", "new.html", "explorer.html", "map.html", "404.html")
AR_PAGES = ("index.html", "new.html", "explorer.html", "map.html")    # the Arabic edition, in docs/ar/
AUTHOR = "Alaa Alzahrani"
TOP_QUESTIONS = 4
FIRST_SEEN = "data/first_seen.json"    # the date each paper first appeared on the site, for "Added recently"
RECENT_DAYS = 183                       # "Added recently" lists only papers published in about the last six months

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

PAPER_COLUMNS = ["doi", "title", "journal", "year", "area", "fields", "scope", "question", "summary", "problem", "method",
                 "results", "eli5", "keywords", "oa_link"]


def plain(area):
    return next((text for start, text in AREA_PLAIN.items() if area.startswith(start)), "")


def short(area):
    """'Translation & interpreting (...)' -> 'Translation & interpreting'"""
    return area.split(" (")[0]


def write_data_files(site_dir, papers, questions):
    util.write_csv(os.path.join(site_dir, "papers.csv"),
                   [{"doi": p["doi"], "title": p["t"], "journal": p["j"], "year": p["y"], "area": p["area"], "fields": "; ".join(p["br"]),
                     "scope": p["sc"], "question": p["q"], "summary": p["s"], "problem": p["p"], "method": p["m"],
                     "results": p["r"], "eli5": p["e5"], "keywords": "; ".join(p["k"]), "oa_link": p["oa"]}
                    for p in papers], PAPER_COLUMNS)
    util.save_json(os.path.join(site_dir, "questions.json"),
                   [{"question": q["title"], "answer": q["answer"], "status": q["status"], "area": q["area"],
                     "claims": q["claims"], "papers": [papers[i]["doi"] for i in q["papers"]]} for q in questions],
                   indent=1)


def model_name(model_id):
    """'claude-haiku-5-5' -> 'Claude Haiku 5.5'; any other name is left as it is."""
    m = re.match(r"claude-([a-z]+)-(\d+)(?:-(\d+))?$", model_id or "")
    return "Claude %s %s" % (m.group(1).title(), ".".join(x for x in m.groups()[1:] if x)) if m else model_id


def question_items(questions):
    """The most-asked questions (most papers first), each linking to itself in the explorer."""
    top = sorted(questions, key=lambda q: -len(q["papers"]))[:TOP_QUESTIONS]
    return "".join('<li><a href="explorer.html#q=%s">%s</a></li>' % (quote(q["title"]), html.escape(q["title"])) for q in top)


def area_items(papers, lang="en"):
    counts = collections.Counter(p["area"] for p in papers).most_common()
    biggest = counts[0][1]
    ar = lang == "ar"
    return "".join(
        '<li><a class=area-card href="explorer.html#area=%s"><span class=area-head><b>%s</b><span class=count>%d</span></span>'
        '<span class=area-plain>%s</span><span class=bar aria-hidden=true><i style="width:%d%%"></i></span></a></li>'
        % (quote(arabic.area(area) if ar else area), html.escape(arabic.area(area) if ar else short(area)), n,
           html.escape(arabic.plain(area) if ar else plain(area)), max(2, round(100 * n / biggest)))
        for area, n in counts)


def month_name(pub_date, lang="en"):
    if lang == "ar":
        return arabic.month(pub_date)
    try:
        return datetime.date(int(pub_date[:4]), int(pub_date[5:7]), 1).strftime("%B %Y")
    except ValueError:
        return ""


def latest_month(papers):
    """(papers per month, the newest month with at least 10 papers): a month that has only begun is not "latest"."""
    months = collections.Counter(p["pd"][:7] for p in papers if p["pd"])
    return months, next((m for m in sorted(months, reverse=True) if months[m] >= 10), "")


def letter_card(papers, map_papers, lang="en"):
    """The hero's signature: every paper is a dot. The dots start where they sit on the topic map and gather
    into the letter ض (Arabic is "the language of the ḍād"). The latest full month's papers are picked out."""
    months, month = latest_month(papers)
    by_doi = {p["doi"]: p for p in papers if p["doi"]}
    dots = [(m, by_doi[m["doi"]]) for m in map_papers if m["doi"] in by_doi]
    if not dots:
        return ""
    xs, ys = [m["x"] for m, _ in dots], [m["y2"] for m, _ in dots]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    areas = sorted({short(p["area"]) for _, p in dots})
    data = {"areas": [arabic.area(a) for a in areas] if lang == "ar" else areas, "p": [
        [round((m["x"] - x0) / ((x1 - x0) or 1), 3), round((m["y2"] - y0) / ((y1 - y0) or 1), 3),
         p["doi"], (p["q"] or p["t"])[:140], areas.index(short(p["area"])), 1 if month and p["pd"].startswith(month) else 0]
        for m, p in dots]}
    if lang == "ar":
        line = "كل نقطة ورقة، والبرتقالية منها (%d) نُشرت في %s." % (months[month], arabic.month(month)) if month else ""
        label = "حرف الضاد من %d نقطة، لكل ورقة نقطة%s." % (len(dots), "، وأوراق هذا الشهر بالبرتقالي" if month else "")
        alone = "كل نقطة ورقة."
    else:
        line = "Each dot is a paper. The %d orange ones came out in %s." % (months[month], month_name(month)) if month else ""
        label = "The Arabic letter ḍād drawn with %d dots, one for each paper%s." % (len(dots), "; this month's papers are in orange" if month else "")
        alone = "Each dot is a paper."
    key = ('<a class=pulse-line href="new.html#m=%s"><span class=key aria-hidden=true></span><span>%s</span></a>' % (month, line)
           if month else '<p class=pulse-line>%s</p>' % alone)
    return ('<figure class=letter><div class=stage>'
            '<canvas id=dad role=img aria-label="%s"></canvas>'
            '<div id=dadtip></div></div>'
            '<div class=letter-foot>%s</div>'
            '<script type="application/json" id=dad-data>%s</script></figure>'
            % (label, key, util.json_for_html(data)))


def latest_items(papers, k=3, lang="en"):
    """The newest full month's first few papers that have a summary."""
    months, month = latest_month(papers)
    picks = [p for p in papers if p["pd"].startswith(month) and p["s"]][:k]
    ar = lang == "ar"
    items = "".join(
        '<li><a href="map.html#doi=%s">%s</a><span class=meta>%s · %s</span></li>'
        % (quote(p["doi"]), html.escape(p["q"] or p["t"]), ('<span dir=ltr>%s</span>' if ar else '%s') % html.escape(p["j"]),
           html.escape(arabic.area(p["area"]) if ar else short(p["area"])))
        for p in picks)
    more = ("أوراق %s كلها (%d)، مرتّبةً بالمجال" % (arabic.month(month), months[month]) if ar
            else "All %d papers from %s, by area" % (months[month], month_name(month)))
    return ('<ul class=latest>%s</ul><p class=ui><a href="new.html#m=%s">%s</a></p>' % (items, month, more)) if month else ""


def first_seen(papers, today):
    """{doi: date the paper first appeared on the site}. The first build sets the baseline: its papers are not new."""
    store = util.load_json(FIRST_SEEN, {})
    if not store:
        store = {"baseline": today.isoformat(), "papers": {}}
    for p in papers:
        store["papers"].setdefault(p["doi"], today.isoformat())
    util.save_json(FIRST_SEEN, store, indent=0)
    return store


def write_new_page(site_dir, papers, questions, today, lang="en"):
    seen = first_seen(papers, today)
    ar = lang == "ar"
    question_of = {i: n for n, q in enumerate(questions) for i in q["papers"]}
    rows = [{"t": p["t"], "q": p["q"], "s": p["s"], "j": p["j"], "pd": p["pd"], "area": arabic.area(p["area"]) if ar else short(p["area"]),
             "br": p["br"], "doi": p["doi"], "oa": p["oa"], "add": seen["papers"].get(p["doi"], ""),
             "qi": question_of.get(i, -1)} for i, p in enumerate(papers)]
    data = {"papers": rows, "questions": [q["title"] for q in questions], "baseline": seen["baseline"],
            "today": today.isoformat(), "recent": (today - datetime.timedelta(days=RECENT_DAYS)).isoformat()}
    page = util.template("new.html")
    if ar:
        page = arabic.localize("new.html", page)
    page = page.replace("__DATE__", arabic.date(today) if ar else today.strftime("%d %B %Y").lstrip("0"))
    util.write_text(os.path.join(site_dir, "new.html"), page.replace("__DATA__", util.json_for_html(data)))


def head_meta(page, text, lang="en"):
    """Favicon and share-preview tags, built from the page's own title and description."""
    title = re.search(r"<title>(.*?)</title>", text, re.S).group(1)
    desc = re.search(r'<meta name="description" content="(.*?)">', text, re.S)
    ar = lang == "ar"
    addr = lambda l: SITE_URL + ("ar/" if l == "ar" else "") + ("" if page == "index.html" else page)
    url = addr(lang)
    tags = ['<link rel="icon" href="%sfavicon.svg" type="image/svg+xml">' % ("../" if ar else ""),
            '<meta name="theme-color" content="#0f6b63">',
            '<meta property="og:type" content="website">',
            '<meta property="og:site_name" content="%s">' % (arabic.NAME if ar else "Istiqra"),
            '<meta property="og:title" content="%s">' % title,
            '<meta property="og:image" content="%sshare.png">' % SITE_URL,
            '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">',
            '<meta name="twitter:card" content="summary_large_image">']
    if desc:
        tags.insert(5, '<meta property="og:description" content="%s">' % desc.group(1))
    if page != "404.html":
        tags[2:2] = ['<link rel="canonical" href="%s">' % url, '<meta property="og:url" content="%s">' % url]
    if page in AR_PAGES:
        tags += ['<link rel="alternate" hreflang="%s" href="%s">' % (l, addr(l)) for l in ("en", "ar")]
        tags.append('<meta property="og:locale" content="%s">' % ("ar_AR" if ar else "en_US"))
    return "\n".join(tags)


def finish_pages(site_dir):
    """The 404 page, the favicon and share image, and the head tags on every page."""
    util.write_text(os.path.join(site_dir, "404.html"), util.template("404.html"))
    for asset in ("favicon.svg", "share.png"):
        shutil.copyfile(os.path.join(util.TEMPLATES, asset), os.path.join(site_dir, asset))
    for lang, folder, pages in (("en", site_dir, PAGES), ("ar", os.path.join(site_dir, "ar"), AR_PAGES)):
        for page in pages:
            path = os.path.join(folder, page)
            with open(path, encoding="utf-8") as f:
                text = f.read()
            util.write_text(path, text.replace("__HEADMETA__", head_meta(page, text, lang), 1))


def build(site_dir=SITE_DIR):
    os.makedirs(site_dir, exist_ok=True)
    today = datetime.date.today()
    data = explorer.build(out_path=os.path.join(site_dir, "explorer.html"), public=True)
    papers, questions, meta = data["papers"], data["questions"], data["meta"]
    map_papers = make_map.build(out_path=os.path.join(site_dir, "map.html"), public=True,
                   questions=[{"t": q["title"], "st": q["status"], "dois": [papers[i]["doi"] for i in q["papers"]]}
                              for q in questions])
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
        "EXTRACT_MODEL": html.escape(model_name(meta["models"]["extract"])),
        "WRITE_MODEL": html.escape(model_name(meta["models"]["write"])),
        "VERIFY_MODEL": html.escape(model_name(meta["models"]["verify"])),
        "AUTHOR": html.escape(AUTHOR),
        "DATE": today.strftime("%d %B %Y").lstrip("0"),
        "LATEST": latest_items(papers),
        "PULSE": letter_card(papers, map_papers),
    }
    page = util.template("index.html")
    for name, value in values.items():
        page = page.replace("__%s__" % name, value)
    util.write_text(os.path.join(site_dir, "index.html"), page)
    write_new_page(site_dir, papers, questions, today)
    write_arabic(site_dir, papers, questions, map_papers, values, today)
    finish_pages(site_dir)
    print("Site written to %s/  (index.html, new.html, explorer.html, map.html, 404.html, papers.csv, questions.json; Arabic pages in ar/)" % site_dir)


def write_arabic(site_dir, papers, questions, map_papers, values, today):
    """docs/ar/: the same pages with Arabic page text, made from the English ones. The data files stay at the root."""
    folder = os.path.join(site_dir, "ar")
    os.makedirs(folder, exist_ok=True)
    for page in ("explorer.html", "map.html"):
        with open(os.path.join(site_dir, page), encoding="utf-8") as f:
            util.write_text(os.path.join(folder, page), arabic.localize(page, f.read()))
    values = dict(values, AREAS=area_items(papers, "ar"), LATEST=latest_items(papers, lang="ar"),
                  PULSE=letter_card(papers, map_papers, "ar"), DATE=arabic.date(today))
    page = arabic.localize("index.html", util.template("index.html"))
    for name, value in values.items():
        page = page.replace("__%s__" % name, value)
    util.write_text(os.path.join(folder, "index.html"), page)
    write_new_page(folder, papers, questions, today, "ar")


if __name__ == "__main__":
    build()
