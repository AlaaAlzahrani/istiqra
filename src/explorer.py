"""One readable page: research areas -> questions (papers that share a problem, with a verified answer) -> papers (plain summaries).
   python run.py --explorer   ->  output/explorer.html   (works before AI enrichment too: then it shows titles and grouped topics only)"""
import os, sys, json, collections as C
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import corpus, enrich, questions, util

def top_terms(rows, k=3):
    from sklearn.feature_extraction.text import TfidfVectorizer
    v = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=1, sublinear_tf=True)
    X = v.fit_transform([r["title"] for r in rows]); m = np.asarray(X.mean(axis=0)).ravel(); t = v.get_feature_names_out()
    out = []
    for i in m.argsort()[::-1]:
        w = t[i]
        if w.lower() in ("arabic", "language", "study") or any(w in o or o in w for o in out): continue
        out.append(w)
        if len(out) == k: break
    return " · ".join(out)

def build(csv_path="output/results.csv", out_path="output/explorer.html", public=False):
    """public=True: for the website (no abstracts; links to Home and Map)."""
    rows = corpus.kept(corpus.load(csv_path).rows)
    cache = util.load_json(enrich.CACHE, {}); store = util.load_json(questions.QCACHE, {})
    papers = []; pid = {}
    for i, r in enumerate(sorted(rows, key=lambda r: r.get("pub_date", ""), reverse=True)):
        c = cache.get(r["doi"], {}); pid[r["doi"]] = len(papers)
        papers.append({"id": len(papers), "t": r["title"], "j": r["journal"], "y": r["year"], "doi": r["doi"], "area": r["area"], "sc": r["scope"], "oa": r.get("oa_link", ""),
                       "q": c.get("q", ""), "p": c.get("p", ""), "m": c.get("m", ""), "r": c.get("r", ""), "s": c.get("s", ""), "e5": c.get("e5", ""), "k": c.get("k", []),
                       "ab": "" if public else (r.get("abstract") or "")[:900]})
    ai = [r for r in rows if r["doi"] in cache]
    base = ai if len(ai) >= 30 else rows
    groups, T = questions.group(base, cache) if len(base) >= 30 else ([], 0)
    qs = []
    for g in groups:
        mem = [base[i] for i in g]; dois = sorted(r["doi"] for r in mem)
        ans = next((v for v in store.values() if set(v["dois"]) <= set(dois) and v["dois"]), None)
        area = C.Counter(r["area"] for r in mem).most_common(1)[0][0]
        qs.append({"id": len(qs), "title": (ans or {}).get("question") or top_terms(mem), "answer": (ans or {}).get("answer", ""), "status": (ans or {}).get("status", ""),
                   "claims": (ans or {}).get("claims", []), "area": area, "papers": [pid[r["doi"]] for r in mem if r["doi"] in pid]})
    if public: qs = [q for q in qs if q["answer"]]          # the website shows only questions that have a written answer
    inq = {p for q in qs for p in q["papers"]}
    meta = {"n": len(papers), "ai": len(ai), "nq": len(qs), "verified": sum(q["status"] == "verified" for q in qs), "answered": sum(bool(q["answer"]) for q in qs),
            "inq": len(inq), "public": public, "models": {"extract": enrich.MODEL, "write": questions.WRITER, "verify": questions.VERIFIER}}
    html = TEMPLATE.replace("__DATA__", json.dumps({"papers": papers, "questions": qs, "meta": meta}, ensure_ascii=False).replace("</", "<\\/"))
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True); open(out_path, "w", encoding="utf-8").write(html)
    print("Explorer: %d papers, %d questions (%d answered, %d verified), AI summaries for %d -> %s" % (meta["n"], meta["nq"], meta["answered"], meta["verified"], meta["ai"], out_path))
    return {"papers": papers, "questions": qs, "meta": meta}

TEMPLATE = r'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Arabic language research explorer</title>
<style>:root{--b:#1f6feb;--g:#2da44e;--o:#bf8700;--r:#cf222e;--mut:#5b6672;--line:#dde2e8}*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui,Segoe UI,Roboto,sans-serif;color:#1b1f24;background:#f6f7f9}
header{background:#fff;border-bottom:1px solid var(--line);padding:14px 20px;position:sticky;top:0;z-index:5}h1{margin:0;font-size:20px}.sub{color:var(--mut);font-size:13px}
.wrap{display:grid;grid-template-columns:260px 1fr;gap:18px;max-width:1250px;margin:16px auto;padding:0 16px}nav{position:sticky;top:78px;align-self:start;max-height:calc(100vh - 100px);overflow:auto}
nav button{display:flex;justify-content:space-between;width:100%;text-align:left;border:0;background:none;padding:7px 10px;border-radius:8px;cursor:pointer;font:inherit;color:#1b1f24}nav button:hover{background:#e9eef5}nav button.on{background:var(--b);color:#fff}nav b{font-weight:600;opacity:.75}
.tools{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}input,select{padding:7px 10px;border:1px solid #c3cad2;border-radius:8px;font:inherit}input{flex:1;min-width:220px}
.tabs button{border:1px solid #c3cad2;background:#fff;padding:7px 14px;border-radius:8px;cursor:pointer;font:inherit}.tabs button.on{background:#1b1f24;color:#fff;border-color:#1b1f24}
.card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:10px 0}.card h3{margin:0 0 4px;font-size:16.5px}.badge{display:inline-block;font-size:12px;padding:1px 9px;border-radius:10px;color:#fff;margin-right:6px}
.verified{background:var(--g)}.partly{background:var(--o)}.noc{background:var(--r)}.plain{background:#8793a1}.mut{color:var(--mut);font-size:13px}.ans{margin:8px 0;font-size:15.5px}
details{margin-top:6px}summary{cursor:pointer;color:var(--b)}.p{border-top:1px solid var(--line);padding:9px 0}.p:first-child{border-top:0}.p .t{font-weight:600}.e5{background:#fff8e1;border-radius:8px;padding:6px 10px;margin-top:5px;font-size:14px}
.k span{display:inline-block;background:#eef1f5;border-radius:10px;padding:0 8px;margin:2px 4px 0 0;font-size:12px}.cl{font-size:13px;margin:2px 0}a{color:var(--b)}.how{font-size:13.5px}
@media(max-width:800px){.wrap{grid-template-columns:1fr}nav{position:static;max-height:none}}</style>
<header><h1>Arabic language research explorer</h1><div class=sub id=sub></div><div class=sub id=nav2></div></header>
<div class=wrap><nav id=nav></nav><main><div class=tools><input id=q type=search placeholder="Search questions, answers, titles, keywords…"><select id=st><option value="">All answers</option><option>verified</option><option>partly verified</option><option>no consensus</option></select><select id=sc><option value="">Core + adjacent</option><option value=core>Core only</option></select>
<span class=tabs><button id=tq class=on>Questions</button> <button id=tp>Papers</button> <button id=th>How this was made</button></span></div><div id=out></div></main></div>
<script>const D=__DATA__,P=D.papers,Q=D.questions,M=D.meta;let area="",tab="q";const $=i=>document.getElementById(i);const esc=s=>(s||"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
if(M.public)$("nav2").innerHTML='<a href="index.html">\u2190 Home</a> · <a href="map.html">Open the map</a> · <a href="papers.csv">Download the data (CSV)</a>';$("sub").textContent=`${M.n} papers from Web of Science–indexed journals · ${M.nq} questions · ${M.ai?M.ai+" with plain-language summaries":"AI summaries not generated yet (run --enrich)"}`;
const areas=[...new Set(P.map(p=>p.area))].sort((a,b)=>P.filter(p=>p.area===b).length-P.filter(p=>p.area===a).length);
function nav(){$("nav").innerHTML=`<button class="${area?"":"on"}" data-a="">All areas <b>${P.length}</b></button>`+areas.map(a=>`<button class="${area===a?"on":""}" data-a="${esc(a)}">${esc(a.replace(/ \(.*/,""))} <b>${P.filter(p=>p.area===a).length}</b></button>`).join("")}
$("nav").onclick=e=>{const b=e.target.closest("button");if(!b)return;area=b.dataset.a;nav();draw()};
const cls=s=>s==="verified"?"verified":s==="partly verified"?"partly":s==="no consensus"?"noc":"plain";
function paper(p){return `<div class=p><div class=t>${esc(p.q||p.t)}</div><div class=mut>${esc(p.q?p.t+" · ":"")}${esc(p.j)} · ${p.y} · ${esc(p.area.replace(/ \(.*/,""))} · ${p.sc==="core"?"core":"adjacent"} ${p.doi?` · <a href="https://doi.org/${esc(p.doi)}" target=_blank>DOI</a>`:""}${p.oa?` · <a href="${esc(p.oa)}" target=_blank>open access</a>`:""}</div>
${p.s?`<div>${esc(p.s)}</div>`:""}${p.r?`<div class=mut><b>Found:</b> ${esc(p.r)}</div>`:""}${p.e5?`<details><summary>Explain like I'm 5</summary><div class=e5>${esc(p.e5)}</div></details>`:""}${!p.s&&p.ab?`<details><summary>Abstract</summary><div class=mut>${esc(p.ab)}</div></details>`:""}<div class=k>${(p.k||[]).map(k=>`<span>${esc(k)}</span>`).join("")}</div></div>`}
function ok(p){const q=$("q").value.toLowerCase(),s=$("sc").value;return(!area||p.area===area)&&(!s||p.sc===s)&&(!q||(p.t+" "+p.q+" "+p.s+" "+p.j+" "+(p.k||[]).join(" ")).toLowerCase().includes(q))}
function draw(){const o=$("out");if(tab==="h"){o.innerHTML=how();return}
if(tab==="p"){const L=P.filter(ok);o.innerHTML=`<div class=mut>${L.length} papers${L.length>200?" (first 200)":""}</div><div class=card>`+L.slice(0,200).map(paper).join("")+"</div>";return}
const q=$("q").value.toLowerCase(),st=$("st").value,s=$("sc").value;
let L=Q.filter(x=>(!area||x.area===area)&&(!st||x.status===st)&&(!q||(x.title+" "+x.answer+" "+x.papers.map(i=>P[i].t+" "+P[i].q).join(" ")).toLowerCase().includes(q)));
o.innerHTML=`<div class=mut>${L.length} questions. Each groups at least 3 papers addressing the same problem.</div>`+L.map(x=>{const ps=x.papers.map(i=>P[i]).filter(p=>!s||p.sc===s);return `<div class=card><h3>${esc(x.title)}</h3>
<div class=mut>${x.status?`<span class="badge ${cls(x.status)}">${x.status}</span>`:`<span class="badge plain">answer not written yet</span>`}${ps.length} papers · ${esc(x.area.replace(/ \(.*/,""))}</div>
${x.answer?`<div class=ans>${esc(x.answer)}</div>`:""}${x.claims.length?`<details><summary>Claim-by-claim check</summary>${x.claims.map(c=>`<div class=cl><span class="badge ${c.v==="supported"?"verified":c.v==="partly"?"partly":"noc"}">${c.v}</span>${esc(c.text)} <span class=mut>${esc(c.why)}</span></div>`).join("")}</details>`:""}
<details><summary>Show the ${ps.length} papers</summary>${ps.map(paper).join("")}</details></div>`}).join("")}
function how(){return `<div class="card how"><h3>How this was made</h3><ul>
<li><b>Papers.</b> Retrieved from OpenAlex (Arabic in title/abstract, 2024 onward) and kept only if the journal's ISSN is in the Clarivate Master Journal List (WoS indexing is journal-level). You reviewed the journal list by hand and stop-listed non-fitting journals. Literature, politics, history and health papers were removed by keyword and topic-cluster rules.</li>
<li><b>Research areas.</b> ${areas.length} areas assigned by keyword rules that you can edit (rule-based, not validated).</li>
<li><b>Per paper.</b> ${esc(M.models.extract)} read each title and abstract and wrote the question, problem, method, results, summary, a five-year-old version and keywords (${M.ai} papers so far). It was told to use only the abstract; automatic flags mark numbers or names that are not in the source.</li>
<li><b>Questions.</b> Papers whose problems are close (TF-IDF → SVD → average-linkage clustering) are merged into one question when at least three share it (${M.nq} questions cover ${M.inq} papers). The rest stay as single papers.</li>
<li><b>Answers.</b> ${esc(M.models.write)} wrote each answer from the papers' stated results; a different model, ${esc(M.models.verify)}, checked every claim against them. Labels: <span class="badge verified">verified</span> all claims supported, <span class="badge partly">partly verified</span> at least half supported, <span class="badge noc">no consensus</span> otherwise. ${M.answered} answered, ${M.verified} verified.</li>
<li><b>Limits.</b> Summaries come from abstracts only, not full texts. Verification is done by a model, not by a person: spot-check the ones you cite.</li></ul></div>`}
$("tq").onclick=()=>{tab="q";tabs()};$("tp").onclick=()=>{tab="p";tabs()};$("th").onclick=()=>{tab="h";tabs()};
function tabs(){["q","p","h"].forEach(t=>$("t"+t).className=tab===t?"on":"");draw()}["q","st","sc"].forEach(i=>$(i).oninput=draw);nav();draw();</script></html>'''
main = build
if __name__ == "__main__": build()
