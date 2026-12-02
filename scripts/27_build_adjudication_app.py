"""Build a single-file, offline, BLIND adjudication app (HTML) from a CSV sheet (columns: id, review_criteria, trial_title, trial_abstract, ...).
The page shows review criteria + one trial at a time; the judge answers Y (eligible) / N (not eligible) / U (unsure). No labels/scores are in the file.
Autosaves to localStorage (guarded), exports CSV. All text is inserted with textContent (no innerHTML). Usage: python scripts/27_build_adjudication_app.py <sheet.csv> <out.html>"""
import io, json, sys
from pathlib import Path

import pandas as pd

TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Trial adjudication</title>
<style>
:root{--bg:#fafafa;--fg:#1c1c1c;--card:#fff;--line:#d9d9d9;--acc:#1a5fb4;--ok:#2a7a3b;--no:#b3261e;--un:#8a6d00}
@media (prefers-color-scheme:dark){:root{--bg:#161616;--fg:#e8e8e8;--card:#202020;--line:#3a3a3a;--acc:#7db3ff;--ok:#6fcf86;--no:#ff8a80;--un:#e6c75a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,Segoe UI,Arial,sans-serif}
header{position:sticky;top:0;background:var(--card);border-bottom:1px solid var(--line);padding:10px 16px;display:flex;gap:12px;align-items:center;flex-wrap:wrap;z-index:2}
main{max-width:980px;margin:0 auto;padding:16px}
.card{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:14px 16px;margin-bottom:14px}
h2{font-size:1rem;margin:0 0 6px;color:var(--acc)} .meta{font-size:.85rem;opacity:.75}
#crit{white-space:pre-wrap;max-height:11em;overflow:auto;font-size:.92rem} #crit.open{max-height:none}
#title{font-weight:600;font-size:1.1rem;margin-bottom:8px} #abs{white-space:pre-wrap}
.row{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px}
button{font:inherit;padding:10px 18px;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--fg);cursor:pointer}
button:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
.y{border-color:var(--ok);color:var(--ok)} .n{border-color:var(--no);color:var(--no)} .u{border-color:var(--un);color:var(--un)}
.sel{font-weight:700;box-shadow:inset 0 0 0 2px currentColor}
input[type=text]{width:100%;padding:8px;border-radius:6px;border:1px solid var(--line);background:var(--bg);color:var(--fg);font:inherit}
progress{width:200px;height:12px}
@media (max-width:600px){button{flex:1 1 30%;padding:12px 8px}progress{width:100%}}
</style></head><body>
<header><strong id="pos"></strong><progress id="bar" max="1" value="0"></progress><span id="done" class="meta"></span>
<button id="prev">&larr; Prev</button><button id="next">Next &rarr;</button><button id="unans">Next unanswered</button><button id="export">Export CSV</button></header>
<main>
<div class="card"><h2>Review criteria (the question the trial must answer)</h2><div id="crit"></div><div class="row"><button id="tog">Show all / less</button></div></div>
<div class="card"><h2>Trial</h2><div id="title"></div><div id="abs"></div>
<div class="row"><button class="y" data-v="Y" id="bY">Y - eligible (y)</button><button class="n" data-v="N" id="bN">N - not eligible (n)</button><button class="u" data-v="U" id="bU">Unsure (u)</button></div>
<div style="margin-top:12px"><label class="meta" for="cm">Comment (optional)</label><input type="text" id="cm" autocomplete="off"></div></div>
<p class="meta">Question for every trial: <b>would a careful reviewer applying THIS review's criteria pass this trial to full-text review?</b> Judge from the title/abstract only. Keys: y / n / u, arrows to move. Answers autosave in this browser; Export CSV when done.</p>
</main>
<script id="data" type="application/json">__DATA__</script>
<script>
(function(){
var rows=JSON.parse(document.getElementById('data').textContent);var KEY='adjud_v1_'+rows.length+'_'+rows[0].id;var ans={};var i=0;
try{ans=JSON.parse(localStorage.getItem(KEY)||'{}')}catch(e){ans={}}
function save(){try{localStorage.setItem(KEY,JSON.stringify(ans))}catch(e){}}
function $(id){return document.getElementById(id)}
function count(){var n=0;for(var k in ans){if(ans[k].v)n++}return n}
function show(){var r=rows[i];$('pos').textContent=(i+1)+' / '+rows.length;$('crit').textContent=r.criteria;$('title').textContent=r.title;$('abs').textContent=r.abstract||'(no abstract available)';
var a=ans[r.id]||{};['Y','N','U'].forEach(function(v){$('b'+v).classList.toggle('sel',a.v===v)});$('cm').value=a.c||'';
$('bar').value=count()/rows.length;$('done').textContent=count()+' answered';window.scrollTo(0,0)}
function set(v){var r=rows[i];ans[r.id]={v:v,c:$('cm').value};save();show();if(i<rows.length-1){i++;show()}}
function go(d){var r=rows[i];if(ans[r.id]||$('cm').value){ans[r.id]=ans[r.id]||{};ans[r.id].c=$('cm').value;save()}i=Math.max(0,Math.min(rows.length-1,i+d));show()}
$('bY').onclick=function(){set('Y')};$('bN').onclick=function(){set('N')};$('bU').onclick=function(){set('U')};
$('prev').onclick=function(){go(-1)};$('next').onclick=function(){go(1)};
$('unans').onclick=function(){for(var k=1;k<=rows.length;k++){var j=(i+k)%rows.length;if(!(ans[rows[j].id]||{}).v){i=j;show();return}}};
$('tog').onclick=function(){$('crit').classList.toggle('open')};
$('cm').onchange=function(){var r=rows[i];ans[r.id]=ans[r.id]||{};ans[r.id].c=$('cm').value;save()};
document.addEventListener('keydown',function(e){if(e.target&&e.target.tagName==='INPUT')return;var k=e.key.toLowerCase();
if(k==='y')set('Y');else if(k==='n')set('N');else if(k==='u')set('U');else if(e.key==='ArrowRight')go(1);else if(e.key==='ArrowLeft')go(-1)});
function q(s){s=String(s==null?'':s);if(/^[=+@\t\r-]/.test(s))s="'"+s;return '"'+s.replace(/"/g,'""')+'"'}
$('export').onclick=function(){var out=['id,judgement_YNU,comment'];rows.forEach(function(r){var a=ans[r.id]||{};out.push([q(r.id),q(a.v||''),q(a.c||'')].join(','))});
var blob=new Blob(['﻿'+out.join('\n')],{type:'text/csv;charset=utf-8'});var url=URL.createObjectURL(blob);var a=document.createElement('a');a.href=url;a.download='adjudication_answers.csv';document.body.appendChild(a);a.click();document.body.removeChild(a);setTimeout(function(){URL.revokeObjectURL(url)},2000)};
show();
})();
</script></body></html>
"""


def main(src, dst):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    df = pd.read_csv(src, dtype=str).fillna("")
    for c in ("id", "review_criteria", "trial_title", "trial_abstract"):
        assert c in df.columns, f"missing column {c}"
    assert not {"label", "llm_score", "score"} & set(df.columns), "sheet must be blind (no label/score columns)"
    rows = [dict(id=r.id, criteria=r.review_criteria, title=r.trial_title, abstract=r.trial_abstract) for r in df.itertuples()]
    data = json.dumps(rows, ensure_ascii=False).replace("</", "<\\/")      # never allow a literal </script> in the data block
    html = TEMPLATE.replace("__DATA__", data)
    assert html.count("<div") == html.count("</div>"), "div imbalance"
    Path(dst).write_text(html, encoding="utf-8")
    print(f"wrote {dst}: {len(rows)} trials, {len(html) / 1024:.0f} KB (offline, no external resources)")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
