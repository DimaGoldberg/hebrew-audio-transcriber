"""Cut scene audio + marked clips with ffmpeg and write the Hebrew transcript (transcript.html)."""
import json, os, subprocess, html, datetime

ROOT = os.path.join(os.path.dirname(__file__), "..")
W = os.path.join(ROOT, "work")
P = json.load(open(os.path.join(W, "prepared.json"), encoding="utf-8"))
TR = json.load(open(os.path.join(W, "translations.json"), encoding="utf-8"))
FILES = ["20261102051620", "20261102101628"]
DUR = {"20261102051620": 18000.064, "20261102101628": 13918.336}
os.makedirs(os.path.join(ROOT, "scenes"), exist_ok=True)
os.makedirs(os.path.join(ROOT, "marked_clips"), exist_ok=True)


def hms(t, sep=":"):
    t = int(t)
    return f"{t // 3600:02d}{sep}{t % 3600 // 60:02d}{sep}{t % 60:02d}"


def clock(name, t):
    base = datetime.datetime.strptime(name, "%Y%m%d%H%M%S")
    return (base + datetime.timedelta(seconds=int(t))).strftime("%H:%M:%S")


def cut(name, a, b, out):
    if os.path.exists(out):
        return
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.2f}", "-t", f"{b - a:.2f}", "-i",
                    os.path.join(ROOT, name + ".WAV"), "-ac", "1", "-b:a", "64k", out], check=True)


KIND = {"cry": "בכי", "loud": "קול רם מאוד – חשד לצעקה", "scream": "צרחה / יללה / יבבה"}
out = ["""<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"><title>תמליל ההקלטות</title>
<style>body{font-family:Arial,sans-serif;max-width:900px;margin:24px auto;padding:0 16px;line-height:1.6}
h2{margin-top:36px;border-bottom:2px solid #888}h3{margin-top:28px;background:#eee;padding:6px 10px}
.t{color:#666;font-size:.85em;direction:ltr;unicode-bidi:embed;margin-left:8px}.ar{color:#888;font-size:.85em;direction:rtl}
.ev{background:#ffe9e9;padding:2px 6px}.tag{font-size:.75em;color:#06c;border:1px solid #06c;border-radius:3px;padding:0 4px;margin-left:6px}
audio{width:100%;height:32px}p{margin:6px 0}</style></head><body>
<h1>תמליל ההקלטות</h1>
<p>התמליל הופק אוטומטית מהקלטה עמומה; חלקים רבים אינם ברורים והטקסט עלול להיות שגוי. יש להאזין לקטע לפני הסתמכות עליו.
שורות המסומנות <span class="tag">ערבית</span> תורגמו מערבית לעברית (המקור בערבית מופיע באפור).
<b>סימון מודגש</b> = בכי רב / ממושך, קול רם מאוד (חשד לצעקה) או צרחה, לפי זיהוי קולי אוטומטי.
הזמנים: מיקום בתוך הקובץ, ובסוגריים שעון המקליט.</p>"""]

summary = []
clip_n = 0
for fi, name in enumerate(FILES, 1):
    out.append(f"<h2>הקלטה {fi}: {name}.WAV</h2>")
    scenes = [s for s in P["scenes"] if s["file"] == name]
    for si, sc in enumerate(scenes, 1):
        a, b = max(0, sc["start"] - 2), min(DUR[name], sc["end"] + 2)
        fn = f"R{fi}_S{si:03d}_{hms(a, '-')}_to_{hms(b, '-')}.mp3"
        cut(name, a, b, os.path.join(ROOT, "scenes", fn))
        items = []
        for ln in P["lines"]:
            if ln["file"] == name and sc["start"] <= ln["start"] < sc["end"]:
                items.append((ln["start"], "line", ln))
        for ev in P["events"]:
            if ev["file"] == name and sc["start"] <= ev["start"] < sc["end"]:
                items.append((ev["start"] - 0.01, "ev", ev))
        items.sort(key=lambda x: x[0])
        heavy = [e for _, k, e in items if k == "ev" and e["heavy"]]
        out.append(f"<h3>סצנה {si} · {hms(a)}–{hms(b)} ({clock(name, a)}–{clock(name, b)})"
                   + (" · <b>מכילה אירועים מסומנים</b>" if heavy else "") + "</h3>")
        out.append(f'<audio controls preload="none" src="scenes/{fn}"></audio>')
        if not items:
            out.append("<p>(אין דיבור מזוהה)</p>")
        for _, k, x in items:
            if k == "ev":
                label = KIND[x["kind"]]
                dur = int(x["end"] - x["start"])
                if x["kind"] == "cry":
                    label = ("בכי רב / ממושך" if x["heavy"] else "בכי") + f" (כ־{dur} שניות)"
                txt = f'[{label}] <span class="t">{hms(x["start"])}–{hms(x["end"])}</span>'
                if x["heavy"]:
                    clip_n += 1
                    ca, cb = max(0, x["start"] - 5), min(DUR[name], x["end"] + 5)
                    cfn = f"M{clip_n:03d}_R{fi}_{hms(ca, '-')}_{x['kind']}.mp3"
                    cut(name, ca, cb, os.path.join(ROOT, "marked_clips", cfn))
                    summary.append((fi, x, cfn, label))
                    out.append(f'<p class="ev"><b>{txt}</b> <a href="marked_clips/{cfn}">קטע שמע</a></p>')
                else:
                    out.append(f"<p>{txt}</p>")
            else:
                if x["lang"] == "ar":
                    he = TR.get(str(x["id"]), "")
                    if not he:
                        continue
                    body = f'<span class="tag">ערבית</span>{html.escape(he)}<br><span class="ar">{html.escape(x["text"])}</span>'
                else:
                    body = html.escape(x["text"])
                bold = any(e["heavy"] and e["kind"] != "cry" and e["file"] == name and e["start"] <= x["start"] < e["end"]
                           for e in P["events"])
                body = f"<b>{body}</b>" if bold else body
                out.append(f'<p><span class="t">{hms(x["start"])}</span>{body}</p>')

# summary table of marked events, inserted after the intro
tbl = ["<h2>ריכוז האירועים המסומנים</h2><table border='1' cellpadding='4' style='border-collapse:collapse'>"
       "<tr><th>#</th><th>הקלטה</th><th>זמן בקובץ</th><th>שעון המקליט</th><th>סוג</th><th>שמע</th></tr>"]
for i, (fi, x, cfn, label) in enumerate(summary, 1):
    tbl.append(f"<tr><td>{i}</td><td>{fi}</td><td dir='ltr'>{hms(x['start'])}–{hms(x['end'])}</td>"
               f"<td dir='ltr'>{clock(FILES[fi - 1], x['start'])}</td><td><b>{label}</b></td>"
               f"<td><a href='marked_clips/{cfn}'>האזנה</a></td></tr>")
tbl.append("</table>")
out.insert(1, "\n".join(tbl))
out.append("</body></html>")
open(os.path.join(ROOT, "transcript.html"), "w", encoding="utf-8").write("\n".join(out))
print("scenes", len(P["scenes"]), "marked clips", clip_n)
