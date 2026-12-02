# HTML report template

The engine writes the HTML report from this template. The template is the text inside the single `html` fenced block below: everything after the line `` ```html `` up to, but not including, the newline before the closing `` ``` `` line. The template has no final newline.

The `{{NAME}}` placeholders are described in `spec.md`, section 13.

```html
<!DOCTYPE html><html lang=en><head><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Meat Proxy Report</title><style>
:root{--bg:#f4f6f9;--fg:#0f172a;--mut:#64748b;--card:#fff;--line:#d8dee8;--head:#f1f4f8;--track:#e8edf3;--brand:#1e293b;--brandfg:#f8fafc;--accent:#4f46e5;
 --auto:#0e7490;--llm:#7c3aed;--blend:#b45309;--shadow:0 1px 2px rgba(15,23,42,.06),0 1px 8px rgba(15,23,42,.04)}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#0b1120;--fg:#e2e8f0;--mut:#94a3b8;--card:#111a2e;--line:#26324a;--head:#16213a;
 --track:#1f2a40;--brand:#0f172a;--brandfg:#e2e8f0;--accent:#818cf8;--auto:#22d3ee;--llm:#a78bfa;--blend:#fbbf24;--shadow:none}}
*{box-sizing:border-box} body{margin:0;background:var(--bg);color:var(--fg);font:14px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,sans-serif}
header{background:var(--brand);color:var(--brandfg);padding:22px 16px;border-bottom:3px solid var(--accent)}
header .in,main{max-width:1040px;margin:auto} header h1{margin:0;font-size:22px;letter-spacing:-.01em} header p{margin:4px 0 0;opacity:.75;font-size:13px}
main{padding:20px 16px 40px} h2{font-size:13px;text-transform:uppercase;letter-spacing:.06em;color:var(--mut);margin:0 0 12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:20px;margin-bottom:16px;box-shadow:var(--shadow)}
.hero{display:grid;grid-template-columns:260px 1fr;gap:16px} .hero .card{margin:0;height:100%}
.big{font-size:68px;font-weight:700;line-height:1;font-variant-numeric:tabular-nums} .big small{font-size:22px;color:var(--mut);font-weight:500}
.verdict{display:inline-block;margin-top:10px;padding:3px 12px;border-radius:999px;font-weight:600;color:#fff}
.scale{position:relative;margin:28px 0 6px} .bands{display:grid;grid-template-columns:repeat(4,1fr);border:1px solid var(--line);border-radius:6px;overflow:hidden}
.band{padding:8px;text-align:center;border-right:1px solid var(--line);background:var(--head)} .band:last-child{border-right:0}
.band span{display:block;font-weight:600;font-size:13px} .band small{color:var(--mut)}
.marker{position:absolute;top:-8px;width:4px;margin-left:-2px;height:calc(100% + 16px);background:var(--mk);border-radius:2px;box-shadow:0 0 0 2px var(--card)} .marker:after{content:attr(data-v);position:absolute;top:-22px;left:50%;transform:translateX(-50%);padding:1px 7px;border-radius:999px;background:var(--mk);color:#fff;font-size:11px;font-weight:700}
.kpis{display:grid;grid-template-columns:repeat(6,1fr);gap:12px;margin:16px 0}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;height:92px;padding:14px;display:flex;flex-direction:column;justify-content:space-between;box-shadow:var(--shadow)}
.kpi{position:relative} .info summary{position:absolute;top:10px;right:10px}
.info summary{list-style:none;cursor:pointer;width:20px;height:20px;border-radius:50%;border:1.5px solid var(--mut);color:var(--mut);
 font:italic 700 12px/17px Georgia,serif;text-align:center;user-select:none} .info summary::-webkit-details-marker{display:none}
.info summary:hover,.info[open] summary{border-color:var(--accent);color:#fff;background:var(--accent)}
.info summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.tip{position:absolute;z-index:10;top:36px;left:0;width:260px;max-width:calc(100vw - 32px);padding:10px 12px;background:var(--brand);color:var(--brandfg);
 border-radius:8px;font-size:12px;line-height:1.45;box-shadow:0 6px 20px rgba(15,23,42,.25)}
.kpi:nth-child(n+4) .tip{left:auto;right:0}
@media (max-width:760px){.kpi .tip{left:0;right:auto} .kpi:nth-child(even) .tip{left:auto;right:0}}
.kv{font-size:24px;font-weight:700;font-variant-numeric:tabular-nums} .kl{color:var(--mut);font-size:12px;line-height:1.3}
.tw{overflow-x:auto} table{width:100%;min-width:640px;border-collapse:collapse;table-layout:fixed;border:1px solid var(--line)}
th,td{border:1px solid var(--line);padding:10px 12px;vertical-align:middle;text-align:left} th{background:var(--head);font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--mut);height:40px}
td{height:64px} .num{text-align:right;font-variant-numeric:tabular-nums} .ctr{text-align:center} .score{font-weight:700;font-size:16px}
.trend{margin-top:10px;font-weight:600;font-size:13px} .trend.good{color:#15803d} .trend.bad{color:#b91c1c} .spark{display:block;margin-top:6px}
.share{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,2fr);gap:20px;align-items:start} .cardwrap svg{width:100%;height:auto;border-radius:8px;display:block;border:1px solid var(--line)}
.btn{font:600 13px/1 inherit;padding:10px 14px;border-radius:8px;border:1px solid var(--accent);background:var(--accent);color:#fff;cursor:pointer}
.btn.ghost{background:transparent;color:var(--accent)} a.btn{text-decoration:none}
.actions{display:grid;grid-template-columns:1fr 1fr;gap:10px} .actions .btn{display:flex;align-items:center;justify-content:center;height:42px;width:100%;text-align:center;box-sizing:border-box} .btn:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.sharetext{margin:12px 0 0;padding:10px 12px;border:1px dashed var(--line);border-radius:8px;font-size:13px}
@media (max-width:760px){.share{grid-template-columns:1fr}}
.trunc{white-space:nowrap;overflow:hidden;text-overflow:ellipsis} tbody tr:nth-child(even) td{background:color-mix(in srgb,var(--head) 45%,transparent)}
.mname{font-weight:600} .why{color:var(--mut);font-size:13px;margin-top:2px}
details{margin-top:6px;font-size:12px} summary{cursor:pointer;color:var(--accent);font-weight:500;user-select:none} details ul{margin:6px 0 0;padding-left:18px}
details code{font:12px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace;white-space:normal}
.track{background:var(--track);border-radius:4px;height:10px} .fill{height:10px;border-radius:4px}
.pill{display:inline-block;width:56px;padding:2px 0;border-radius:999px;font-size:11px;font-weight:600;border:1px solid currentColor}
.pill.auto{color:var(--auto)} .pill.llm{color:var(--llm)} .pill.blend{color:var(--blend)}
ol{margin:0;padding-left:20px} ol li{padding:6px 0;border-bottom:1px solid var(--line)} ol li:last-child{border:0}
@media (max-width:760px){.hero{grid-template-columns:1fr} .kpis{grid-template-columns:repeat(2,1fr)}}
</style></head><body>
<header><div class=in><h1>Are you a meat proxy?</h1><p>{{META}}</p></div></header><main>
<section class=hero><div class=card><h2>Meat-proxy score</h2><div class=big style="color:{{SCORE_COLOR}}">{{OVERALL}}<small>/100</small></div>
<span class=verdict style="background:{{SCORE_COLOR}}">{{BAND}}</span><div class=why style="margin-top:10px">100 = fully a meat proxy</div>{{TREND}}</div>
<div class=card><h2>Summary</h2><p style="margin:0">{{SUMMARY}}</p>
<div class=scale><div class=bands>{{BANDS}}</div><div class=marker data-v="{{OVERALL}}" style="left:{{OVERALL}}%;--mk:{{SCORE_COLOR}}"></div></div></div></section>
<section class=kpis>{{KPI_TILES}}</section>
<div class=card><h2>Metrics · higher = better human input</h2><div class=tw><table>
<colgroup><col style="width:48%"><col style="width:9%"><col style="width:9%"><col style="width:22%"><col style="width:12%"></colgroup>
<thead><tr><th>Metric</th><th class=num>Weight</th><th class=num>Score</th><th>Bar</th><th class=ctr>Source</th></tr></thead><tbody>{{METRIC_ROWS}}</tbody></table></div></div>
{{TIPS_CARD}}
<div class=card><h2>Share your score</h2><div class=share><div class=cardwrap id=card>{{CARD_SVG}}</div>
<div class=shareside><p class=why>The card shows only scores: no prompt text.</p>
<div class=actions><button type=button class=btn id=dl>Download PNG</button><button type=button class="btn ghost" id=cp>Copy share text</button>
<a class="btn ghost" id=sx href="{{X_URL}}" target=_blank rel="noopener noreferrer">Share on X</a><a class="btn ghost" id=sli href="{{LINKEDIN_URL}}" target=_blank rel="noopener noreferrer">Share on LinkedIn</a></div>
<p class=sharetext id=st>{{SHARE_TEXT}}</p>
<p class=why>Download the PNG first, then attach it to your post. Share on LinkedIn copies the share text, so you can paste it.</p></div></div></div>
<div class=card><h2>By agent · automatic signals</h2><div class=tw><table>
<colgroup><col style="width:34%"><col style="width:13%"><col style="width:13%"><col style="width:13%"><col style="width:13%"><col style="width:14%"></colgroup>
<thead><tr><th>Agent</th><th class=num>Prompts</th><th class=num>Sessions</th><th class=num>Rubber %</th><th class=num>Repeat %</th><th class=num>Bare pastes</th></tr></thead><tbody>{{AGENT_ROWS}}</tbody></table></div></div>
<div class=card><h2>By project · automatic signals</h2><div class=tw><table>
<colgroup><col style="width:44%"><col style="width:14%"><col style="width:14%"><col style="width:14%"><col style="width:14%"></colgroup>
<thead><tr><th>Project</th><th class=num>Prompts</th><th class=num>Rubber %</th><th class=num>Repeat %</th><th class=num>Bare pastes</th></tr></thead><tbody>{{PROJECT_ROWS}}</tbody></table></div></div>
</main><script>
const closeInfo = t => document.querySelectorAll("details.info[open]").forEach(d => { if (!t || !d.contains(t)) d.open = false; });
document.addEventListener("click", e => closeInfo(e.target));
document.addEventListener("keydown", e => { if (e.key === "Escape") closeInfo(null); });
function cardPng(cb) {
  const svg = document.querySelector("#card svg").outerHTML, img = new Image();
  img.onload = () => { const c = document.createElement("canvas"); c.width = 2400; c.height = 1260;
    const x = c.getContext("2d"); x.scale(2, 2); x.drawImage(img, 0, 0, 1200, 630); c.toBlob(cb, "image/png"); };
  img.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
}
document.getElementById("dl").addEventListener("click", () => cardPng(b => {
  const a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = "meat-proxy-score.png"; a.click(); }));
document.getElementById("sli").addEventListener("click", () => { try { navigator.clipboard.writeText(document.getElementById("st").textContent); } catch (_) {} });
document.getElementById("cp").addEventListener("click", e => navigator.clipboard.writeText(document.getElementById("st").textContent)
  .then(() => { e.target.textContent = "Copied"; setTimeout(() => e.target.textContent = "Copy share text", 1500); }));
</script></body></html>
```
