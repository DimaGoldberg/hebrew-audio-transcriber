"""Build the shareable (published) version of the transcript: theme-aware, RTL, marked clips playable."""
import json, os, sys, html, datetime

ROOT = os.path.join(os.path.dirname(__file__), "..")
W = os.path.join(ROOT, "work")
P = json.load(open(os.path.join(W, "prepared.json"), encoding="utf-8"))
TR = json.load(open(os.path.join(W, "translations.json"), encoding="utf-8"))
FILES = ["20261102051620", "20261102101628"]
DUR = {"20261102051620": 18000.064, "20261102101628": 13918.336}
OUT = sys.argv[1]


def hms(t, sep=":"):
    t = int(t)
    return f"{t // 3600:02d}{sep}{t % 3600 // 60:02d}{sep}{t % 60:02d}"


def clock(name, t):
    base = datetime.datetime.strptime(name, "%Y%m%d%H%M%S")
    return (base + datetime.timedelta(seconds=int(t))).strftime("%H:%M:%S")


KIND = {"loud": "קול רם מאוד – חשד לצעקה", "scream": "צרחה / יללה / יבבה"}
HEAD = """<title>תמליל ההקלטות 2.11.2026</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Frank+Ruhl+Libre:wght@500;700&family=Heebo:wght@400;500;700&display=swap">
<style>
/* layout: one right-to-left reading column; summary table first, then scenes as plain sections; marked events are the only tinted blocks */
:root{--bg:#f7f8fa;--surface:#ffffff;--fg:#1c2330;--muted:#5d6878;--line:#d9dee6;--accent:#1f5fa8;--mark-bg:#fdecea;--mark-fg:#8f1d14;
--display:"Frank Ruhl Libre","David","Times New Roman",serif;--text:"Heebo","Arial Hebrew",Arial,sans-serif}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--bg:#141920;--surface:#1c232d;--fg:#e6eaf0;--muted:#9aa5b5;--line:#313b49;--accent:#7fb2ee;--mark-bg:#43201d;--mark-fg:#ffb4aa;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#141920;--surface:#1c232d;--fg:#e6eaf0;--muted:#9aa5b5;--line:#313b49;--accent:#7fb2ee;--mark-bg:#43201d;--mark-fg:#ffb4aa;color-scheme:dark}
body{background:var(--bg);color:var(--fg);font-family:var(--text);font-size:16px;line-height:1.65}
.page{max-width:820px;margin:0 auto;padding-block:28px 64px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));display:flex;flex-direction:column;gap:14px}
h1,h2,h3{font-family:var(--display);text-wrap:balance;margin:0;line-height:1.25}
h1{font-size:2rem}h2{font-size:1.45rem;margin-top:28px;padding-bottom:6px;border-bottom:2px solid var(--line)}
h3{font-size:1.05rem;font-family:var(--text);font-weight:700;margin-top:18px;color:var(--accent)}
p{margin:0}.note{color:var(--muted);font-size:.92rem}
.t{color:var(--muted);font-size:.8rem;direction:ltr;unicode-bidi:isolate;font-variant-numeric:tabular-nums;margin-inline-end:8px}
.ar{display:block;color:var(--muted);font-size:.85rem}
.tag{font-size:.72rem;color:var(--accent);border:1px solid var(--accent);border-radius:3px;padding:0 5px;margin-inline-end:6px}
.ev{background:var(--mark-bg);color:var(--mark-fg);padding:8px 12px;border-radius:6px;display:flex;flex-direction:column;gap:6px}
.ev .t{color:var(--mark-fg)}
audio{width:100%;height:34px}
.tw{overflow-x:auto;background:var(--surface);border:1px solid var(--line);border-radius:6px}
table{border-collapse:collapse;width:100%;font-size:.9rem}th,td{padding:6px 10px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}
th{color:var(--muted);font-weight:500}td.n{direction:ltr;text-align:right;font-variant-numeric:tabular-nums}
a{color:var(--accent)}a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
</style>
<div class="page" dir="rtl" lang="he">
<h1>תמליל ההקלטות, 2.11.2026</h1>
<p class="note">התמליל הופק אוטומטית מהקלטה עמומה. חלקים רבים אינם ברורים והטקסט עלול להיות שגוי, ולכן יש להאזין לקטע לפני הסתמכות עליו.
שורות המסומנות <span class="tag">ערבית</span> תורגמו מערבית לעברית, והמקור בערבית מופיע מתחתיהן.
<b>סימון מודגש</b> מציין בכי רב או ממושך, קול רם מאוד (חשד לצעקה) או צרחה, לפי זיהוי קולי אוטומטי שלא אומת בהאזנה.
הזמנים הם מיקום בתוך הקובץ, ובסוגריים שעון המקליט.</p>
"""

body, summary, clip_n = [], [], 0
for fi, name in enumerate(FILES, 1):
    body.append(f"<h2>הקלטה {fi} · {hms(DUR[name])} שעות · החל מ־{clock(name, 0)}</h2>")
    for si, sc in enumerate([s for s in P["scenes"] if s["file"] == name], 1):
        a, b = max(0, sc["start"] - 2), min(DUR[name], sc["end"] + 2)
        items = [(l["start"], "line", l) for l in P["lines"] if l["file"] == name and sc["start"] <= l["start"] < sc["end"]]
        items += [(e["start"] - 0.01, "ev", e) for e in P["events"] if e["file"] == name and sc["start"] <= e["start"] < sc["end"]]
        items.sort(key=lambda x: x[0])
        body.append(f'<h3>סצנה {si} <span class="t">{hms(a)}–{hms(b)} ({clock(name, a)}–{clock(name, b)})</span></h3>')
        if not items:
            body.append('<p class="note">(אין דיבור מזוהה)</p>')
        for _, k, x in items:
            if k == "ev":
                dur = int(x["end"] - x["start"])
                label = KIND.get(x["kind"]) or (("בכי רב / ממושך" if x["heavy"] else "בכי") + f" (כ־{dur} שניות)")
                span = f'<span class="t">{hms(x["start"])}–{hms(x["end"])}</span>'
                if x["heavy"]:
                    clip_n += 1
                    ca = max(0, x["start"] - 5)
                    cfn = f"M{clip_n:03d}_R{fi}_{hms(ca, '-')}_{x['kind']}.mp3"
                    assert os.path.exists(os.path.join(ROOT, "marked_clips", cfn)), cfn
                    summary.append((clip_n, fi, name, x, label))
                    body.append(f'<div class="ev" id="m{clip_n}"><b>{span}[{label}]</b>'
                                f'<audio controls preload="none" src="marked_clips/{cfn}"></audio></div>')
                else:
                    body.append(f'<p class="note">{span}[{label}]</p>')
            else:
                if x["lang"] == "ar":
                    he = TR.get(str(x["id"]), "")
                    if not he:
                        continue
                    txt = f'<span class="tag">ערבית</span>{html.escape(he)}<span class="ar">{html.escape(x["text"])}</span>'
                else:
                    txt = html.escape(x["text"])
                bold = any(e["heavy"] and e["kind"] != "cry" and e["file"] == name and e["start"] <= x["start"] < e["end"] for e in P["events"])
                txt = f"<b>{txt}</b>" if bold else txt
                body.append(f'<p><span class="t">{hms(x["start"])}</span>{txt}</p>')

tbl = [f"<h2>ריכוז {len(summary)} האירועים המסומנים</h2><div class='tw'><table><tr><th>#</th><th>הקלטה</th><th>זמן בקובץ</th><th>שעון המקליט</th><th>סוג</th></tr>"]
for n, fi, name, x, label in summary:
    tbl.append(f"<tr><td class='n'>{n}</td><td class='n'>{fi}</td><td class='n'><a href='#m{n}'>{hms(x['start'])}–{hms(x['end'])}</a></td>"
               f"<td class='n'>{clock(name, x['start'])}</td><td><b>{label}</b></td></tr>")
tbl.append("</table></div>")
open(OUT, "w", encoding="utf-8").write(HEAD + "\n".join(tbl) + "\n" + "\n".join(body) + "\n</div>\n")
json.dump({f"marked_clips/{f}": f"marked_clips/{f}" for f in sorted(os.listdir(os.path.join(ROOT, "marked_clips")))},
          open(OUT + ".files.json", "w"))
print("ok", clip_n, os.path.getsize(OUT))
