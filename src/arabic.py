"""The Arabic edition of the website (docs/ar/). Page text, navigation and research-area names are Arabic; paper titles,
questions, answers and summaries stay in English, as the papers are. Every Arabic page is made from its English page:
localize() swaps the strings listed here, so a change to an English template that drops one of them fails the build
instead of leaving English behind."""
import json
import re

NAME = "استقراء"
NAME_LINE = "استقراء: تتبّع الجزئيات للوصول إلى القاعدة العامة."
TAGLINE = "ما يسأله الباحثون عن العربية، مبسّطاً للجميع"

# English short area name -> (Arabic name, one plain sentence)
AREAS = {
    "Teaching & learning Arabic": ("تعليم العربية وتعلّمها",
        "كيف تُعلَّم العربية لغير أهلها: المناهج والمعلمون والاختبارات والمفردات والتطبيقات."),
    "Grammar & meaning": ("النحو والدلالة",
        "العربية من داخلها: أبنية الكلم والجمل وأصواتها، ومعانيها في الاستعمال."),
    "Translation & interpreting": ("الترجمة التحريرية والشفهية",
        "العبور بين العربية وغيرها: ترجمة النصوص والأفلام، والترجمة الفورية والآلية."),
    "Bilingualism, code-switching & multilingualism": ("الثنائية اللغوية والتناوب بين اللغات",
        "من يجمع إلى العربية لغة أخرى، وكيف يمزج بينهما ويتنقّل."),
    "Dialects, diglossia & sociolinguistic variation": ("اللهجات والازدواجية اللغوية",
        "عامية الحياة اليومية وفصحى الكتابة، واختلاف اللهجات بين الأقطار."),
    "Reading, literacy & writing development": ("القراءة والكتابة",
        "كيف يتعلّم الصغار والكبار قراءة العربية وكتابتها، ولِمَ تعسر عليهم أحياناً."),
    "Discourse, media & political language": ("الخطاب والإعلام ولغة السياسة",
        "العربية في الأخبار ومنصات التواصل والخطاب العام، وما تكشفه."),
    "Language policy, planning, attitudes & identity": ("السياسة اللغوية والمواقف والهوية",
        "قوانين اللغة ومواقف الناس منها: أيُّ لغة تُستعمل وأين، وماذا يرون فيها."),
    "Arabic NLP & language technology": ("المعالجة الحاسوبية للعربية",
        "الحاسوب والعربية نصاً وكلاماً: البحث، وروبوتات المحادثة، وأدوات الكشف."),
    "Psycholinguistics & language processing": ("اللسانيات النفسية",
        "ما يجري في الذهن والدماغ حين نفهم العربية ونستعملها."),
    "Clinical & speech-language": ("اضطرابات النطق واللغة",
        "عسر النطق واللغة، كالتأتأة، عند متحدثي العربية."),
    "Qur'an, religious texts & classical Arabic scholarship": ("القرآن والنصوص الدينية والتراث", ""),
    "Unclassified": ("غير مصنّف", ""),
}

MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]

# Counted nouns: Arabic agreement depends on the number (1, 2, 3-10, 11 and up).
NOUNS = {"paper": ("ورقة واحدة", "ورقتان", "أوراق", "ورقة"),
         "newpaper": ("ورقة جديدة", "ورقتان جديدتان", "أوراق جديدة", "ورقة جديدة"),
         "question": ("سؤال واحد", "سؤالان", "أسئلة", "سؤالاً")}


def count(n, noun):
    one, two, few, many = NOUNS[noun]
    if n == 1:
        return one
    if n == 2:
        return two
    return "%s %s" % ("{:,}".format(n), few if 3 <= n % 100 <= 10 else many)


def short(area):
    return (area or "Unclassified").split(" (")[0]


def area(name):
    s = short(name)
    return AREAS.get(s, (s, ""))[0]


def plain(name):
    return AREAS.get(short(name), ("", ""))[1]


def month(yyyy_mm):
    try:
        return "%s %s" % (MONTHS[int(yyyy_mm[5:7]) - 1], yyyy_mm[:4])
    except (ValueError, IndexError):
        return ""


def date(d):
    return "%d %s %d" % (d.day, MONTHS[d.month - 1], d.year)


# The helpers every Arabic page's script can use: area names in Arabic, counted nouns, answer labels.
# The explorer's and the map's data are shared with the English pages, so their area names are swapped as they load.
def page_script():
    names = {k: v[0] for k, v in AREAS.items()}
    return ("<script>(function(){var A=%s,N=%s;"
            "window.arArea=function(a){a=(a||'Unclassified').replace(/ \\(.*/,'');return A[a]||a};"
            "window.arN=function(n,k){var f=N[k],m=n%%100;return n===1?f[0]:n===2?f[1]:n.toLocaleString('en')+' '+(m>=3&&m<=10?f[2]:f[3])};"
            "window.arSt=function(s){return{'verified':'مُتحقَّق منه','partly verified':'مُتحقَّق منه جزئياً','no consensus':'لا إجماع',"
            "'supported':'مدعوم','partly':'مدعوم جزئياً','unsupported':'غير مدعوم'}[s]||s};"
            "var E=window.__EXPLORER__;if(E){E.papers.forEach(function(p){p.area=arArea(p.area)});E.questions.forEach(function(q){q.area=arArea(q.area)})}"
            "var M=window.__MAP__;if(M)M.papers.forEach(function(p){p.ar=arArea(p.ar)});"
            # canvas labels: Arabic text is drawn right to left, English (cluster names, methods) left to right
            "var C=window.CanvasRenderingContext2D&&CanvasRenderingContext2D.prototype;if(C)['fillText','strokeText'].forEach(function(f){var o=C[f];"
            "C[f]=function(t){this.direction=/[\\u0600-\\u06FF]/.test(t)?'rtl':'ltr';return o.apply(this,arguments)}})"
            "})();</script>" % (json.dumps(names, ensure_ascii=False), json.dumps(NOUNS, ensure_ascii=False)))


# Right-to-left layout fixes and Arabic type. English blocks (titles, questions, summaries) keep their own direction.
# English keeps Georgia; Arabic falls through to the system's Arabic sans, which reads larger and cleaner than the serif fallbacks
FONT_SERIF = 'Georgia,"Segoe UI","Geeza Pro","Noto Sans Arabic",Tahoma,serif'
CSS_ALL = ('h1,h2,h3{letter-spacing:0}.skip{left:auto;right:8px}'
           '.totop{right:auto;left:max(16px,env(safe-area-inset-left))}'
           'html[dir=rtl] header .brand [lang=ar]{font:700 24px/1 "Noto Naskh Arabic","Geeza Pro","Traditional Arabic","Segoe UI",serif}')
CSS = {
    "index.html": 'body{font-family:%s;line-height:1.8}' % FONT_SERIF +
        'ol.questions,ol.steps{padding-left:0;padding-right:1.4em}ol.questions li,ol.steps li{padding-left:0;padding-right:4px}'
        'ol.questions a,ul.latest a{unicode-bidi:plaintext;background-position:100% 100%}#dadtip{unicode-bidi:plaintext}'
        '.hero h1{font:700 64px/1.1 "Noto Naskh Arabic","Geeza Pro","Traditional Arabic","Segoe UI",serif;margin-bottom:10px}'
        '.tagline{font:600 24px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--accent-dark);margin:0 0 18px}'
        '@media (max-width:600px){.hero h1{font-size:48px}.tagline{font-size:20px}}',
    "new.html": 'body{font-family:%s;line-height:1.75}' % FONT_SERIF +
        '.paper .h,.paper .orig,.paper p.s{unicode-bidi:plaintext}.links a:last-child{unicode-bidi:plaintext}',
    "explorer.html": 'body{font-family:%s;line-height:1.75}' % FONT_SERIF +
        '#nav button{text-align:right}.badge{margin-right:0;margin-left:6px}.k span{margin:2px 0 0 4px}'
        'select{background-position:left 12px center;padding-right:10px!important;padding-left:34px!important}'
        '.card h2,.ans,.p .t,.p>div:not(.mut):not(.k),.cl,.e5,.k{unicode-bidi:plaintext}',
    "map.html": 'aside{border-left:0;border-right:1px solid var(--line)}.item{text-align:right}'
        '.tag{margin-right:0;margin-left:4px}.new,.manual{margin-left:0;margin-right:5px}'
        '#detail a{margin-right:0;margin-left:8px}#detail .links a{margin-right:0;margin-left:12px}'
        '#legendnote{left:auto;right:12px}#zoom{right:auto;left:10px}#ctltoggle{margin-left:0;margin-right:auto}'
        '.kw span{margin:2px 0 0 4px}'
        'select{background-position:left 12px center;padding-right:9px!important;padding-left:34px!important}'
        '.item .t,#detail h2,#detail p,#detail .e5,.qbox a,#tip b,#tip div,.kw{unicode-bidi:plaintext}'
        '@media (max-width:760px){aside{border-right:0}#legendnote{right:12px;left:56px}}',
}

NAV = [("Questions</a>", "الأسئلة</a>"), ("What's new</a>", "الجديد</a>"), (">Map</a>", ">الخريطة</a>"),
       ("How it was made</a>", "كيف صُنع</a>")]

# (English, Arabic[, how many times the English occurs])
STRINGS = {
    "index.html": [
        ("<title>What are researchers asking about the Arabic language?</title>", "<title>%s · %s</title>" % (NAME, TAGLINE)),
        ('content="A plain-language guide to __N__ papers on the Arabic language (__FIRST_YEAR__ to __LAST_YEAR__) from Web of Science and Scopus journals: shared questions with checked answers, summaries, and a map."',
         'content="دليل ميسّر إلى __N__ من الأوراق البحثية في اللغة العربية من مجلات Web of Science وScopus: أسئلة مشتركة بأجوبة محقَّقة، وخلاصات، وخريطة."'),
        (">Skip to content<", ">إلى المحتوى<"),
        (">Areas</a>", ">المجالات</a>", 2),
        ("<h1>What are researchers asking about the Arabic language?</h1>", "<h1>%s</h1>\n    <p class=\"tagline\">%s</p>" % (NAME, TAGLINE)),
        ("__N__ papers on the Arabic language from __J__ journals, __FIRST_YEAR__ to __LAST_YEAR__, each with its question in plain words. Papers that ask the same thing share one short answer.",
         "__N__ من الأوراق البحثية في اللغة العربية، نشرتها __J__ من المجلات بين __FIRST_YEAR__ و__LAST_YEAR__. لكل ورقة سؤالها بعبارة سهلة، وما اتفقت أسئلته جمعه جوابٌ واحد قصير."),
        ("Read the __Q__ questions", "اقرأ الأسئلة (__Q__)"),
        ("See what's new", "ما الجديد؟"),
        ("<h2>Asked most often</h2>", "<h2>الأكثر طرحاً</h2>"),
        ("All __Q__ questions, __VER__ of them fully verified", "الأسئلة كلها (__Q__)، منها __VER__ ثبتت أجوبتها كاملة"),
        ("<h2>Latest papers</h2>", "<h2>أحدث الأوراق</h2>"),
        ("<h2>Start from an area</h2>", "<h2>ابدأ من مجال</h2>"),
        ("<h2>How it was made</h2>", "<h2>كيف صُنع الموقع</h2>"),
        ('<p class="name">Istiqra (<span lang="ar">استقراء</span>) is Arabic for induction: following the particulars to reach the general rule.</p>',
         '<p class="name">%s</p>' % NAME_LINE),
        ('<li>Search <a href="https://openalex.org">OpenAlex</a>, an open index of scholarly papers, for articles and reviews from __FIRST_YEAR__ onward that mention Arabic in the title or abstract.</li>',
         '<li>نبحث في <a href="https://openalex.org">OpenAlex</a>، الفهرس المفتوح للأبحاث، عن المقالات والمراجعات المنشورة منذ __FIRST_YEAR__ مما يذكر العربية في عنوانه أو ملخّصه.</li>'),
        ("<li>Keep a paper only if its journal is on Clarivate's Master Journal List of Web of Science journals, or on a hand-built list: the SCImago (Scopus) Linguistics and Language category and Google Scholar's top venues. Journals are matched by ISSN. The list was then reviewed by hand and journals that did not fit were removed.</li>",
         "<li>لا نُبقي إلا ورقةً مجلتها في قائمة Clarivate لمجلات Web of Science، أو في قائمة أعددناها بأيدينا من فئة اللسانيات واللغة في SCImago (Scopus) وصدارة Google Scholar. نطابق المجلات برقمها الدولي (ISSN)، وقد راجعنا القائمة يدوياً فحذفنا ما لا يلائم.</li>"),
        ("<li>Keyword rules decide whether a paper studies Arabic as a language and which area it belongs to.</li>",
         "<li>تقرّر قواعدُ من الكلمات المفتاحية: أتدرس الورقة العربيةَ لغةً؟ وإلى أيّ مجال تنتمي؟</li>"),
        ("<li>__EXTRACT_MODEL__ reads each title and abstract and writes the paper's main question, method, findings, a two-sentence summary and a version for a five-year-old.</li>",
         "<li>يقرأ <span dir=\"ltr\">__EXTRACT_MODEL__</span> عنوان كل ورقة وملخّصها، فيكتب سؤالها ومنهجها ونتائجها، وخلاصةً في جملتين، وشرحاً يفهمه طفل.</li>"),
        ("<li>Papers whose questions are worded alike are grouped. __WRITE_MODEL__ writes an answer from the grouped papers' findings, and a different model, __VERIFY_MODEL__, checks each claim against them.</li>",
         "<li>تُجمع الأوراق المتقاربة في أسئلتها، فيكتب <span dir=\"ltr\">__WRITE_MODEL__</span> جوابها من نتائجها، ثم يعرض نموذجٌ آخر، <span dir=\"ltr\">__VERIFY_MODEL__</span>، كل ادّعاء فيه عليها.</li>"),
        ("<h3>Before you rely on it</h3>", "<h3>قبل أن تعتمد عليه</h3>"),
        ("<p>AI wrote the summaries and answers from the abstracts alone, so they can be wrong or too simple. \"Verified\" means a second model found every claim in the papers; no person checked it.</p>",
         "<p>كتب الذكاء الاصطناعي الخلاصات والأجوبة من الملخّصات وحدها، فقد يخطئ أو يُفرط في التبسيط. و«مُتحقَّق منه» معناه أن نموذجاً ثانياً وجد كل ادّعاء في الأوراق، لا أن إنساناً راجعه.</p>"),
        ("<p>Indexing is checked per journal, so a few journals may be in the Emerging Sources Citation Index only. Keyword rules assign the areas, so some papers sit in the wrong one.</p>",
         "<p>تُفحص الفهرسة على مستوى المجلة، فربما كانت مجلات قليلة في <span dir=\"ltr\">Emerging Sources Citation Index</span> وحده. والمجالات توزّعها قواعد الكلمات المفتاحية، فقد تقع ورقة في غير مجالها.</p>"),
        ("<p>Every entry links to the original article. Read it before you cite anything, and cite the paper, not this site.</p>",
         "<p>لكل مدخل رابط إلى أصله، فاقرأ الأصل قبل أن تستشهد، واستشهد بالورقة لا بهذا الموقع.</p>"),
        ("__AUTHOR__ · updated __DATE__ · ", "__AUTHOR__ · آخر تحديث __DATE__ · "),
        ('>How it was made</a> · <a href="papers.csv">', '>كيف صُنع</a> · <a href="papers.csv">'),
        ('(touch?\' · <a href="\'+link+\'">Open on the map</a>\':" · click to open it on the map")', '(touch?\' · <a href="\'+link+\'">افتحها في الخريطة</a>\':" · انقر لتفتحها في الخريطة")'),
        ('(p[5]?" · this month":"")', '(p[5]?" · هذا الشهر":"")'),
    ],
    "new.html": [
        ("<title>What's new in Arabic language research</title>", "<title>الجديد · %s</title>" % NAME),
        ('content="New papers on the Arabic language, by month and by area, each with its main question and a plain-language summary."',
         'content="أحدث الأوراق في اللغة العربية، شهراً بشهر ومجالاً بمجال، لكلٍّ سؤالها وخلاصة ميسّرة."'),
        (">Skip to content<", ">إلى المحتوى<"),
        ("<h1>What's new</h1>", "<h1>الجديد</h1>"),
        ("Papers on the Arabic language by month and area. Updated __DATE__.", "أوراق في اللغة العربية، شهراً بشهر ومجالاً بمجال. حُدِّثت في __DATE__."),
        (">Added in recent updates<", ">أُضيف حديثاً<"),
        (">Published by month<", ">حسب شهر النشر<"),
        ('aria-label="Papers per month"', 'aria-label="عدد الأوراق في كل شهر"'),
        ('aria-label="Filter by area"', 'aria-label="تصفية حسب المجال"'),
        ('<a href="index.html">Home</a>', '<a href="index.html">الرئيسية</a>'),
        (" · AI summaries come from abstracts only: read the article before you cite it.", " · كتب الذكاء الاصطناعي الخلاصات من الملخّصات وحدها، فاقرأ المقالة قبل أن تستشهد بها."),
        ('const MON=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];', "const MON=%s;" % json.dumps(MONTHS, ensure_ascii=False)),
        ('const FULL=["January","February","March","April","May","June","July","August","September","October","November","December"];', "const FULL=%s;" % json.dumps(MONTHS, ensure_ascii=False)),
        ("Open article ↗", "افتح المقالة ↖"),
        (">Show on map</a>", ">في الخريطة</a>"),
        (">Shared question: ${", ">سؤال مشترك: ${"),
        ('${g[a].length} paper${g[a].length===1?"":"s"}', '${arN(g[a].length,"paper")}'),
        ('${l.length} new paper${l.length===1?"":"s"}', '${arN(l.length,"newpaper")}'),
        ('`<p class="meta">These updates also added ${fresh.length-recent.length} papers published before ${dayLabel(D.recent)}.</p>`',
         '`<p class="meta">ومعها ${arN(fresh.length-recent.length,"paper")} نُشرت قبل ${dayLabel(D.recent)}.</p>`'),
        (': ${counts[m]} papers${m===thisMonth?" so far":""}', ': ${arN(counts[m],"paper")}${m===thisMonth?" حتى الآن":""}', 2),
        ('aria-pressed="${!area}">All areas ${inMonth.length}', 'aria-pressed="${!area}">كل المجالات ${inMonth.length}'),
        ('${monthLabel(month)}${month===thisMonth?" so far":""}: ${list.length} paper${list.length===1?"":"s"}${area?" in "+esc(area):""}.',
         '${monthLabel(month)}${month===thisMonth?" حتى الآن":""}: ${arN(list.length,"paper")}${area?" في "+esc(area):""}.'),
        ('aria-label="Back to top"><span aria-hidden="true">↑</span> Top', 'aria-label="العودة إلى الأعلى"><span aria-hidden="true">↑</span> الأعلى'),
    ],
    "explorer.html": [
        ("<title>Arabic language research explorer</title>", "<title>مستكشف أبحاث العربية · %s</title>" % NAME),
        ('content="Shared questions in Arabic language research, each with a short answer checked claim by claim against the papers behind it."',
         'content="أسئلة مشتركة في أبحاث العربية، لكلٍّ منها جواب قصير عُرض ادّعاءً ادّعاءً على أوراقه."'),
        (">Skip to the questions<", ">إلى الأسئلة<"),
        ("<h1>Arabic language research explorer</h1>", "<h1>مستكشف أبحاث العربية</h1>"),
        ('aria-label="Research areas"', 'aria-label="مجالات البحث"'),
        ('placeholder="Search questions, answers, titles, keywords…"', 'placeholder="ابحث في الأسئلة والأجوبة والعناوين…"'),
        ('<option value="">All answers</option><option>verified</option><option>partly verified</option><option>no consensus</option>',
         '<option value="">كل الأجوبة</option><option value="verified">مُتحقَّق منه</option><option value="partly verified">مُتحقَّق منه جزئياً</option><option value="no consensus">لا إجماع</option>'),
        ('<option value="">Core + adjacent</option><option value=core>Core only</option>', '<option value="">الأساسية والمجاورة</option><option value=core>الأساسية فقط</option>'),
        ("<button id=tq class=on>Questions</button> <button id=tp>Papers</button> <button id=th>How this was made</button>",
         "<button id=tq class=on>الأسئلة</button> <button id=tp>الأوراق</button> <button id=th>كيف صُنع</button>"),
        ('<a href="papers.csv">Download the data (CSV)</a>', '<a href="papers.csv">نزّل البيانات (CSV)</a>'),
        ('const tip=(n,q)=>`${n} papers, ${q} shared question${q===1?"":"s"}`', 'const tip=(n,q)=>`${arN(n,"paper")}، ${arN(q,"question")} مشتركة`'),
        ("<label class=areasel>Area <select id=asel><option value=\"\">All areas (", "<label class=areasel>المجال <select id=asel><option value=\"\">كل المجالات ("),
        ('title="${tip(P.length,Q.length)}">All areas</button>', 'title="${tip(P.length,Q.length)}">كل المجالات</button>'),
        ('${p.sc==="core"?"core":"adjacent"}', '${p.sc==="core"?"أساسية":"مجاورة"}'),
        ("target=_blank>open access</a>", "target=_blank>نسخة مفتوحة</a>"),
        ('">Show on map</a>', '">في الخريطة</a>'),
        ("<b>Found:</b>", "<b>النتيجة:</b>"),
        ("<summary>Explain like I'm 5</summary>", "<summary>اشرحها لطفل</summary>"),
        ("<summary>Abstract</summary>", "<summary>الملخّص</summary>"),
        ('`<div class=mut>${L.length} papers${L.length>200?" (first 200)":""}</div><div class=card>`',
         '`<div class=mut>${arN(L.length,"paper")}${L.length>200?" (أول 200)":""}</div><div class=card>`'),
        ('No shared question matches these filters yet: a question needs at least 3 papers on the same problem, and only answered questions are listed. Here are the ${ps.length} matching papers${ps.length>200?" (first 200)":""} instead.',
         'لا سؤال مشتركاً يطابق بحثك بعد، فالسؤال لا يقوم إلا على ثلاث أوراق في مشكلة واحدة، ولا يُعرض إلا ما كُتب جوابه. وهذه الأوراق المطابقة (${ps.length})${ps.length>200?"، أول 200":""}.'),
        ('${L.length} question${L.length===1?"":"s"}. Each groups at least 3 papers addressing the same problem.',
         '${arN(L.length,"question")}، يقوم كلٌّ منها على ثلاث أوراق فأكثر في مشكلة واحدة.'),
        ('${x.status?`<span class="badge ${cls(x.status)}">${x.status}</span>`:`<span class="badge plain">answer not written yet</span>`}${ps.length} papers · ',
         '${x.status?`<span class="badge ${cls(x.status)}">${arSt(x.status)}</span>`:`<span class="badge plain">لم يُكتب الجواب بعد</span>`}${arN(ps.length,"paper")} · '),
        ("<summary>Claim-by-claim check</summary>", "<summary>التحقق ادّعاءً ادّعاءً</summary>"),
        ('"noc"}">${c.v}</span>', '"noc"}">${arSt(c.v)}</span>'),
        ("<summary>Show the ${ps.length} papers</summary>", "<summary>اعرض الأوراق (${ps.length})</summary>"),
        ("<h2>How this was made</h2>", "<h2>كيف صُنع</h2>"),
        ("<li><b>Papers.</b> Retrieved from OpenAlex (Arabic in title/abstract, ${Math.min(...P.map(p=>+p.y||9999))} onward) and kept only if the journal's ISSN is in the Clarivate Master Journal List (WoS indexing is journal-level) or in a hand-built list (SCImago Linguistics and Language, Google Scholar top venues). The journal list was then reviewed by hand and journals that did not fit were removed. Literature, politics, history and health papers were removed by keyword and topic-cluster rules.</li>",
         "<li><b>الأوراق.</b> جُمعت من OpenAlex مما يذكر العربية في عنوانه أو ملخّصه منذ ${Math.min(...P.map(p=>+p.y||9999))}، ولم يبقَ منها إلا ما كان رقم مجلته (ISSN) في قائمة Clarivate، إذ تُفهرس Web of Science المجلاتِ لا الأوراق، أو في قائمة يدوية من فئة اللسانيات واللغة في SCImago وصدارة Google Scholar. ثم رُوجعت المجلات يدوياً، وحُذفت أوراق الأدب والسياسة والتاريخ والصحة بالكلمات المفتاحية والعناقيد الموضوعية.</li>"),
        ("<li><b>Research areas.</b> Keyword rules sort the papers into ${areas.length} areas. The rules have not been checked against human coders, so some papers sit in the wrong area.</li>",
         "<li><b>مجالات البحث.</b> تفرز قواعد الكلمات المفتاحية الأوراق في ${areas.length} مجالاً، ولم تُقابَل بتصنيف بشري، فقد تقع ورقة في غير مجالها.</li>"),
        ("<li><b>Per paper.</b> ${esc(M.models.extract)} read each title and abstract and wrote the question, problem, method, results, summary, a five-year-old version and keywords. It was told to use only the abstract; automatic flags mark numbers or names that are not in the source.</li>",
         "<li><b>لكل ورقة.</b> قرأ <span dir=ltr>${esc(M.models.extract)}</span> عنوانها وملخّصها، فكتب سؤالها ومشكلتها ومنهجها ونتائجها وخلاصتها، وشرحاً لطفل، وكلماتها المفتاحية. ولم يُؤذن له إلا بالملخّص، وتنبّه علامات آلية على كل رقم أو اسم ليس في المصدر.</li>"),
        ("<li><b>Questions.</b> Papers whose problems are close (TF-IDF → SVD → average-linkage clustering) are merged into one question when at least three share it (${M.nq} questions cover ${M.inq} papers). The rest stay as single papers.</li>",
         "<li><b>الأسئلة.</b> تُضمّ الأوراق المتقاربة في مشكلاتها (TF-IDF ← SVD ← عنقدة بمتوسط الربط) إلى سؤال واحد متى اشتركت فيه ثلاث فأكثر، فـ${arN(M.nq,\"question\")} تجمع ${arN(M.inq,\"paper\")}، وتبقى البقية منفردة.</li>"),
        ("<li><b>Answers.</b> ${esc(M.models.write)} wrote each answer from the papers' stated results; a different model, ${esc(M.models.verify)}, checked every claim against them. Labels: <span class=\"badge verified\">verified</span> all claims supported, <span class=\"badge partly\">partly verified</span> at least half supported, <span class=\"badge noc\">no consensus</span> otherwise. ${M.answered} answered, ${M.verified} verified.</li>",
         "<li><b>الأجوبة.</b> كتب <span dir=ltr>${esc(M.models.write)}</span> كل جواب من نتائج أوراقه، وعرض نموذجٌ آخر، <span dir=ltr>${esc(M.models.verify)}</span>، كل ادّعاء فيه عليها. فـ<span class=\"badge verified\">مُتحقَّق منه</span> ما ثبتت ادّعاءاته كلها، و<span class=\"badge partly\">مُتحقَّق منه جزئياً</span> ما ثبت نصفها فأكثر، و<span class=\"badge noc\">لا إجماع</span> ما سوى ذلك. المُجاب عنها ${M.answered}، والمُتحقَّق منها ${M.verified}.</li>"),
        ("<li><b>Limits.</b> Summaries come from the abstracts alone. A model did the verification and no person checked it, so read the papers behind any answer you cite.</li>",
         "<li><b>الحدود.</b> الخلاصات من الملخّصات وحدها، والتحقق من صنع نموذج لا إنسان، فاقرأ أوراق أي جواب قبل أن تستشهد به.</li>"),
        ('aria-label="Back to top"><span aria-hidden="true">↑</span> Top', 'aria-label="العودة إلى الأعلى"><span aria-hidden="true">↑</span> الأعلى'),
    ],
    "map.html": [
        ("<title>Arabic language research map</title>", "<title>خريطة أبحاث العربية · %s</title>" % NAME),
        ('content="Every paper on the Arabic language in the collection as a dot, placed near papers on similar topics. Filter by research area, method or year and click a dot to read its summary."',
         'content="كل ورقة نقطةٌ إلى جوار ما يشبهها موضوعاً. صفِّ بالمجال أو المنهج أو السنة، وانقر نقطة لتقرأ خلاصتها."'),
        (">Skip to the paper list<", ">إلى قائمة الأوراق<"),
        ("<h1>Arabic language research map</h1>", "<h1>خريطة أبحاث العربية</h1>"),
        ('aria-controls="ctl">Filters</button>', 'aria-controls="ctl">التصفية</button>'),
        ('tgl.textContent=open?"Close filters":"Filters"', 'tgl.textContent=open?"إغلاق التصفية":"التصفية"'),
        ("<label>Layout</label>", "<label>الترتيب</label>"),
        ('<option value="map">Topic similarity (map)</option><option value="area">By research area</option>',
         '<option value="map">تشابه الموضوعات (خريطة)</option><option value="area">حسب مجال البحث</option>'),
        ('<option value="method">By method</option><option value="population">By population</option><option value="year">By year</option><option value="cluster">By topic cluster</option>',
         '<option value="method">حسب المنهج</option><option value="population">حسب الفئة المدروسة</option><option value="year">حسب السنة</option><option value="cluster">حسب العنقود الموضوعي</option>'),
        ("<label>Headline</label>", "<label>العنوان المعروض</label>"),
        ('<option value="q">Question</option><option value="t">Original title</option>', '<option value="q">السؤال</option><option value="t">العنوان الأصلي</option>'),
        ("<label>Color</label>", "<label>اللون</label>"),
        ('<option value="area">Research area</option><option value="cluster">Topic cluster</option><option value="scope">Scope</option><option value="method">Method</option><option value="year">Year</option><option value="wos">WoS source</option>',
         '<option value="area">مجال البحث</option><option value="cluster">العنقود الموضوعي</option><option value="scope">النطاق</option><option value="method">المنهج</option><option value="year">السنة</option><option value="wos">مصدر القائمة</option>'),
        ('placeholder="Search title, abstract, journal…"', 'placeholder="ابحث في العنوان والملخّص والمجلة…"'),
        ('<button id="csv">Download list (CSV)</button>', '<button id="csv">نزّل القائمة (CSV)</button>'),
        ('aria-label="Zoom in"', 'aria-label="تكبير"'), ('aria-label="Zoom out"', 'aria-label="تصغير"'),
        ('aria-label="Reset the view">Reset</button>', 'aria-label="إعادة العرض">إعادة</button>'),
        ("Drag to move · scroll or use + and − to zoom · click a dot · labels name each topic cluster",
         "اسحب للتنقّل · كبّر بالعجلة أو بـ + و− · انقر نقطة لتقرأها · التسميات أسماء العناقيد"),
        ('<aside aria-label="Papers">', '<aside aria-label="الأوراق">'),
        ('const SDESC={core:"Arabic language research proper",adjacent:"language-related but not core (NLP, literature, translation, politics…)",out:"Arabic only as a population/place/label"};',
         'const SDESC={core:"في اللغة العربية نفسها",adjacent:"متصل باللغة لا في صميمها (الحوسبة، الأدب، الترجمة، السياسة…)",out:"العربية فيه فئة أو مكان أو اسم لا غير"},SNAME={core:"أساسية",adjacent:"مجاورة",out:"خارج النطاق"};'),
        ('border-radius:2px"></span>${s} <span', 'border-radius:2px"></span>${SNAME[s]||s} <span'),
        ('<div class="meta">Original title: ${esc(p.t)}</div>', '<div class="meta">العنوان الأصلي: <span dir="ltr">${esc(p.t)}</span></div>'),
        ("<span class=\"manual\">hand-built journal list · not on the WoS list</span>", "<span class=\"manual\">قائمة يدوية · خارج قائمة WoS</span>"),
        ("'<span class=\"new\">new</span>'", "'<span class=\"new\">جديد</span>'", 2),
        ("Open article ↗", "افتح المقالة ↖"), ("Open-access copy ↗", "نسخة مفتوحة ↖"),
        ("<dt>Area</dt>", "<dt>المجال</dt>"), ("<dt>Topic</dt>", "<dt>الموضوع</dt>"),
        ("<b>Explain like I’m 5</b>", "<b>شرحٌ لطفل</b>"),
        ("The automatic check flagged this summary, so read the original.", "نبّه الفحص الآلي على هذه الخلاصة، فارجع إلى الأصل."),
        ("<summary>Problem, method and results</summary>${sec(\"Problem\",p.pr)}${sec(\"Method\",p.me)}${sec(\"Results\",p.re)}",
         "<summary>المشكلة والمنهج والنتائج</summary>${sec(\"المشكلة\",p.pr)}${sec(\"المنهج\",p.me)}${sec(\"النتائج\",p.re)}"),
        ('Part of a shared question (${qn.n} papers${qn.st?", "+esc(qn.st):""}):', 'جزء من سؤال مشترك (${arN(qn.n,"paper")}${qn.st?"، "+arSt(qn.st):""}):'),
        ("Summary, ELI5, problem, method and results: written by ${esc(DATA.model)} from the abstract only. Check the article before citing them.",
         "كتب <span dir=\"ltr\">${esc(DATA.model)}</span> الخلاصة والشرح والمشكلة والمنهج والنتائج من الملخّص وحده، فراجع المقالة قبل الاستشهاد."),
        ("No summary yet. Abstracts are not republished on this site: open the article to read it.", "لا خلاصة بعد، ولا يعيد الموقع نشر الملخّصات، فافتح المقالة لتقرأه."),
        ("<span><b>${vis.length}</b> of ${P.length} papers shown</span><span>${P.filter(p=>p.new&&visible(p)).length} new</span>",
         "<span>المعروض <b>${vis.length}</b> من ${P.length}</span><span>الجديد: ${P.filter(p=>p.new&&visible(p)).length}</span>"),
        ("'<span class=\"manual\">hand-built list</span>'", "'<span class=\"manual\">القائمة اليدوية</span>'"),
        ("…and ${vis.length-400} more (refine the search)", "…و${vis.length-400} غيرها (ضيّق البحث)"),
    ],
}


def localize(page, text):
    """The Arabic version of an English page (a template, or a built page before its head tags)."""
    text, n = re.subn(r'<html lang="en"', '<html lang="ar" dir="rtl"', text, count=1, flags=re.I)
    assert n == 1, page
    for row in STRINGS.get(page, []) + [r for r in NAV if r[0] in text]:
        en, ar, times = (row + (1,))[:3]
        found = text.count(en)
        assert found == times or row in NAV, "%s: expected %d of %r, found %d" % (page, times, en[:70], found)
        text = text.replace(en, ar)
    # the brand and the language switch
    text = re.sub(r'Istiqra <span lang="ar" dir="rtl">%s</span>' % NAME, '<span lang="ar">%s</span>' % NAME, text)
    text, n = re.subn(r'<a href="ar/([^"]*)" lang="ar" hreflang="ar">العربية</a>', r'<a href="../\1" lang="en" hreflang="en">English</a>', text)
    assert n == 1, "%s: language switch" % page
    # files that live once, at the site root
    text = re.sub(r'(href|src)="(papers\.csv|questions\.json|explorer-data\.js|map-data\.js)', r'\1="../\2', text)
    # Arabic type and right-to-left fixes, after the page's own styles
    i = text.index("</style>")
    text = text[:i] + CSS_ALL + CSS.get(page, "") + text[i:]
    # the helpers go after the shared data loads (explorer, map) or before the page's own script
    m = re.search(r'<script src="\.\./(explorer|map)-data\.js\?v=\w+"></script>', text)
    j = m.end() if m else text.index("<script")
    return text[:j] + page_script() + text[j:]
