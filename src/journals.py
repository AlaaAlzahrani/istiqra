"""Manual journal review page.   python run.py --journals   ->  output/journals_review.html (+ .csv)
Open the page, mark journals Keep / Exclude (progress is remembered in your browser), then press 'Download excluded_journals.txt'
and save it as data/excluded_journals.txt (it already contains your existing exclusions). Then: run.py --apply-exclusions, --map, --explorer."""
import os, sys, json, collections as C
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import exclusions as E, corpus, util

PAGE = r'''<!doctype html><html lang="en"><meta charset="utf-8"><title>Journal review</title>
<style>body{font:14px/1.45 system-ui,Segoe UI,sans-serif;margin:0;background:#f6f7f9;color:#1b1f24}header{position:sticky;top:0;background:#fff;border-bottom:1px solid #d8dde3;padding:10px 16px;z-index:5}
h1{font-size:17px;margin:0 0 6px}.bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center}input[type=search],select{padding:6px 8px;border:1px solid #c3cad2;border-radius:6px;font:inherit}
button{padding:6px 10px;border:1px solid #9aa5b1;background:#fff;border-radius:6px;cursor:pointer;font:inherit}button.pri{background:#1f6feb;color:#fff;border-color:#1f6feb}
main{padding:12px 16px;max-width:1150px;margin:auto}.row{background:#fff;border:1px solid #dde2e8;border-left:5px solid #c3cad2;border-radius:8px;padding:8px 12px;margin:8px 0;display:grid;grid-template-columns:1fr auto;gap:6px}
.row.keep{border-left-color:#2da44e}.row.exc{border-left-color:#cf222e;background:#fff5f5}.name{font-weight:600}.meta{color:#5b6672;font-size:12.5px}.ex{color:#39424c;font-size:12.5px;margin-top:3px}
.btns{display:flex;gap:6px;align-items:flex-start}.keep button.k{background:#2da44e;color:#fff;border-color:#2da44e}.exc button.x{background:#cf222e;color:#fff;border-color:#cf222e}.tag{display:inline-block;background:#eef1f5;border-radius:10px;padding:0 7px;margin-right:4px;font-size:12px}</style>
<header><h1>Journal review <span id=prog class=meta></span></h1><div class=bar>
<input id=q type=search placeholder="Search journal, ISSN, category, title…" size=38>
<select id=f><option value=todo>Not reviewed yet</option><option value=all>All</option><option value=keep>Kept</option><option value=exc>Excluded</option></select>
<select id=s><option value=n>Most papers first</option><option value=a>A to Z</option><option value=c>Fewest core papers first</option></select>
<button class=pri id=dl>Download excluded_journals.txt</button><button id=keepall>Keep all journals with ≥ 5 papers</button><button id=reset>Reset</button></div>
<div class=meta style="margin-top:4px">Tip: judge by the journal's scope, not by one paper. “Core” = papers clearly about Arabic language/linguistics/education.</div></header><main id=list></main>
<script>const J=__DATA__,OLD=__OLD__;const KEY="journal_review_v1";let S={};try{S=JSON.parse(localStorage.getItem(KEY)||"{}")}catch(e){}
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){}};const id=j=>j.issn||j.name;
const esc=s=>(s||"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
function render(){const q=document.getElementById("q").value.toLowerCase(),f=document.getElementById("f").value,s=document.getElementById("s").value;
let L=J.filter(j=>{const st=S[id(j)]||"";if(f==="todo"&&st)return false;if(f==="keep"&&st!=="k")return false;if(f==="exc"&&st!=="x")return false;
return !q||(j.name+" "+j.issn+" "+j.cats+" "+j.ex.join(" ")).toLowerCase().includes(q)});
L.sort(s==="a"?(a,b)=>a.name.localeCompare(b.name):s==="c"?(a,b)=>a.core/a.n-b.core/b.n||b.n-a.n:(a,b)=>b.n-a.n);
document.getElementById("list").innerHTML=L.slice(0,300).map((j,i)=>{const st=S[id(j)]||"";return `<div class="row ${st==="k"?"keep":st==="x"?"exc":""}"><div><div class=name>${esc(j.name)}</div>
<div class=meta>ISSN ${esc(j.issn)||"–"} · <b>${j.n}</b> papers (${j.core} core) · ${esc(j.cats)||"no WoS category"} · ${j.years}</div>
<div class=meta>${j.areas.map(a=>`<span class=tag>${esc(a)}</span>`).join("")}</div><div class=ex>${j.ex.map(t=>"• "+esc(t)).join("<br>")}</div></div>
<div class=btns><button class=k data-i="${esc(id(j))}" data-v=k>Keep</button><button class=x data-i="${esc(id(j))}" data-v=x>Exclude</button></div></div>`}).join("")+(L.length>300?`<p class=meta>Showing 300 of ${L.length}. Review these and the list refreshes.</p>`:"");
const n=J.filter(j=>S[id(j)]).length,x=J.filter(j=>S[id(j)]==="x").length;document.getElementById("prog").textContent=`· reviewed ${n}/${J.length} · excluded ${x} (${J.filter(j=>S[id(j)]==="x").reduce((a,j)=>a+j.n,0)} papers)`}
document.getElementById("list").onclick=e=>{const b=e.target.closest("button");if(!b)return;const k=b.dataset.i;S[k]=S[k]===b.dataset.v?"":b.dataset.v;save();render()};
["q","f","s"].forEach(i=>document.getElementById(i).oninput=render);
document.getElementById("keepall").onclick=()=>{J.forEach(j=>{if(j.n>=5&&!S[id(j)])S[id(j)]="k"});save();render()};
document.getElementById("reset").onclick=()=>{if(confirm("Forget all marks?")){S={};save();render()}};
document.getElementById("dl").onclick=()=>{const L=["# One journal name or ISSN per line. Papers from these journals are removed everywhere."].concat(OLD);
J.forEach(j=>{if(S[id(j)]==="x"){L.push("# "+j.name);L.push(j.issn||j.name)}});const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([L.join("\n")+"\n"],{type:"text/plain"}));a.download="excluded_journals.txt";a.click()};
render();</script></html>'''

def build(path="output/results.csv", out_html="output/journals_review.html"):
    rows = corpus.kept(corpus.load(path).rows)
    g = C.defaultdict(list)
    for r in rows: g[(r["journal"], r["issn"])].append(r)
    prem, strict = E.premium(); data = []
    for (j, i), rs in g.items():
        ys = sorted({r["year"] for r in rs if r["year"]})
        ex = [r["title"][:110] for r in sorted(rs, key=lambda r: r["scope"] != "core")[:3]]
        data.append({"name": j, "issn": i, "n": len(rs), "core": sum(r["scope"] == "core" for r in rs), "cats": (rs[0].get("wos_categories") or "")[:70],
                     "years": "-".join([ys[0], ys[-1]]) if ys else "", "ex": ex,
                     "areas": [a for a, _ in C.Counter(r["area"] for r in rs).most_common(2)],
                     "tier": ("premium" if E._issn(i) in prem else "other") if prem else ""})
    data.sort(key=lambda d: -d["n"])
    old = [l.strip() for l in open(E.FILE, encoding="utf-8-sig") if l.strip() and not l.startswith("#")] if os.path.exists(E.FILE) else []
    os.makedirs(os.path.dirname(out_html) or ".", exist_ok=True)
    open(out_html, "w", encoding="utf-8").write(PAGE.replace("__DATA__", json.dumps(data, ensure_ascii=False)).replace("__OLD__", json.dumps(old, ensure_ascii=False)))
    util.write_csv(out_html.replace(".html", ".csv"), [{"journal": d["name"], "issn": d["issn"], "papers": d["n"], "core": d["core"], "tier": d["tier"], "wos_categories": d["cats"]} for d in data])
    print("%d journals (%d papers) -> %s" % (len(data), len(rows), out_html))

if __name__ == "__main__": build()
