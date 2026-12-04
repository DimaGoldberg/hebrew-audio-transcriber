"""Filter raw Whisper output, merge into lines, detect cry / loud-voice events, define scenes."""
import json, os, re
import numpy as np

W = os.path.join(os.path.dirname(__file__), "..", "work")
FILES = ["20261102051620", "20261102101628"]
JUNK = re.compile(r"اشترك|القناة|ترجمة|نانسي|شكرا للمشاهدة|موسيقى|תודה שצפיתם|כתוביות|תרגום|subtit|www\.", re.I)


def load(name):
    segs = []
    for line in open(os.path.join(W, name + ".jsonl"), encoding="utf-8"):
        r = json.loads(line)
        if r["type"] != "seg":
            continue
        t = r["text"].strip()
        if r["lp"] <= -1.0 or r["cr"] >= 2.4 or JUNK.search(t) or len(t) < 2:
            continue
        if r["p_he"] + r["p_ar"] < 0.15:
            continue
        words = t.split()
        if len(words) >= 6 and len(set(words)) <= len(words) / 3:   # repetition loops
            continue
        segs.append(r)
    # drop a text repeated 3+ times in a row (hallucination loop)
    out = []
    for i, s in enumerate(segs):
        if i >= 2 and s["text"] == segs[i - 1]["text"] == segs[i - 2]["text"]:
            continue
        out.append(s)
    return out


def merge(segs):
    lines = []
    for s in segs:
        if lines and lines[-1]["lang"] == s["lang"] and s["start"] - lines[-1]["end"] < 2.0 \
                and s["end"] - lines[-1]["start"] <= 30 and int(s["start"] // 30) == int(lines[-1]["start"] // 30):
            lines[-1]["end"] = s["end"]; lines[-1]["text"] += " " + s["text"]
        else:
            lines.append(dict(start=s["start"], end=s["end"], lang=s["lang"], text=s["text"]))
    return lines


def episodes(mask, times, win, max_gap):
    eps = []
    for t, m in zip(times, mask):
        if not m:
            continue
        if eps and t - eps[-1][1] <= max_gap:
            eps[-1][1] = t + win
        else:
            eps.append([t, t + win])
    return eps


all_lines, events, scenes, nid = [], [], [], 0
for name in FILES:
    L = json.load(open(os.path.join(W, name + "_labels.json")))
    S = np.load(os.path.join(W, name + "_scores.npy")).astype(float)
    T = np.load(os.path.join(W, name + "_times.npy"))
    db = np.load(os.path.join(W, name + "_rmsdb.npy"))
    col = lambda x: S[:, L.index(x)]
    cry = np.maximum(col("Crying, sobbing"), col("Baby cry, infant cry"))
    scream = np.maximum(col("Screaming"), np.maximum(col("Wail, moan"), col("Whimper")))
    speech = np.maximum(col("Speech"), col("Child speech, kid speaking"))
    # loud frames per 10 s window (0.5 s frames)
    loud = np.array([(db[int(t * 2):int(t * 2) + 20] > -9.0).sum() for t in T])
    peak = np.array([db[int(t * 2):int(t * 2) + 20].max() if int(t * 2) < len(db) else -99 for t in T])

    for a, b in episodes(cry >= 0.3, T, 10.0, 20.0):
        m = (T >= a) & (T < b)
        strong = int((cry[m] >= 0.3).sum())
        heavy = (b - a >= 40 and strong >= 3) or cry[m].max() >= 0.55
        events.append(dict(file=name, start=float(a), end=float(b), kind="cry", heavy=bool(heavy),
                           score=round(float(cry[m].max()), 2)))
    for a, b in episodes((loud >= 3) & (speech >= 0.4) & (cry < 0.3), T, 10.0, 10.0):
        m = (T >= a) & (T < b)
        events.append(dict(file=name, start=float(a), end=float(b), kind="loud", heavy=True,
                           score=round(float(peak[m].max()), 1)))
    for a, b in episodes(scream >= 0.2, T, 10.0, 10.0):
        m = (T >= a) & (T < b)
        events.append(dict(file=name, start=float(a), end=float(b), kind="scream", heavy=True,
                           score=round(float(scream[m].max()), 2)))

    # scenes: split at lulls (no speech, no crying) of >= 30 s; long scenes split at their quietest point
    active = (speech >= 0.25) | (cry >= 0.25)
    sc = episodes(active, T, 10.0, 30.0)

    def split(a, b):
        if b - a <= 600:
            return [[a, b]]
        m = (T >= a + 120) & (T <= b - 120)
        idx = np.where(m)[0]
        act = np.maximum(speech, cry)
        sm = np.convolve(act, np.ones(3) / 3, mode="same")
        cut = float(T[idx[np.argmin(sm[idx])]])
        return split(a, cut) + split(cut, b)

    for a, b in sc:
        for x, y in split(a, b):
            scenes.append(dict(file=name, start=float(x), end=float(min(y, len(db) / 2))))

    for ln in merge(load(name)):
        nid += 1
        ln.update(id=nid, file=name)
        all_lines.append(ln)

json.dump(dict(lines=all_lines, events=events, scenes=scenes), open(os.path.join(W, "prepared.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=0)
with open(os.path.join(W, "arabic.txt"), "w", encoding="utf-8") as f:
    for ln in all_lines:
        if ln["lang"] == "ar":
            f.write(f"{ln['id']}\t{ln['text']}\n")
ar = [l for l in all_lines if l["lang"] == "ar"]
print("lines", len(all_lines), "arabic", len(ar), "ar chars", sum(len(l["text"]) for l in ar))
for k in ("cry", "loud", "scream"):
    e = [x for x in events if x["kind"] == k]
    print(k, len(e), "heavy", sum(x["heavy"] for x in e), "total min", round(sum(x["end"] - x["start"] for x in e) / 60, 1))
d = np.array([s["end"] - s["start"] for s in scenes])
print("scenes", len(scenes), "min/median/max sec", d.min(), np.median(d), d.max(), "total h", round(d.sum() / 3600, 2))
