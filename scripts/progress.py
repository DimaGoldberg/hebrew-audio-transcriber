"""Live progress bars for the tagging + transcription run. Ctrl+C to close (does not stop the run)."""
import os, json, time, math
import numpy as np

WORK = os.path.join(os.path.dirname(__file__), "..", "work")
FILES = [("20261102051620", 18000.064), ("20261102101628", 13918.336)]
history = {}


def tag_progress(name, dur):
    total = len(np.arange(0, dur - 1.0, 10.0))
    try:
        n = len(np.load(os.path.join(WORK, name + "_times.npy")))
    except Exception:
        n = None
    return n, total


def tr_progress(name, dur):
    total = math.ceil(dur / 600)
    n = 0
    p = os.path.join(WORK, name + ".jsonl")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            for line in f:
                try:
                    n += json.loads(line).get("type") == "block_done"
                except Exception:
                    pass
    return n, total


def bar(label, n, total, key):
    now = time.time()
    if n is None:
        n = history.get(key, [(now, 0)])[-1][1]
    h = history.setdefault(key, [])
    if not h or h[-1][1] != n:
        h.append((now, n))
    frac = n / total
    fill = int(frac * 40)
    eta = ""
    if n >= total:
        eta = "done"
    elif len(h) >= 2 and h[-1][1] > h[0][1]:
        rate = (h[-1][1] - h[0][1]) / (h[-1][0] - h[0][0])
        left = (total - n) / rate
        eta = f"~{int(left // 3600)}h {int(left % 3600 // 60):02d}m left"
    elif n > 0:
        eta = "measuring speed..."
    else:
        eta = "waiting"
    return f"{label:<32} [{'#' * fill}{'.' * (40 - fill)}] {frac * 100:5.1f}%  {eta}"


while True:
    lines = ["", "  Nina audio run - live progress   " + time.strftime("%H:%M:%S"), ""]
    for i, (name, dur) in enumerate(FILES, 1):
        lines.append("  " + bar(f"Sound detection, recording {i}", *tag_progress(name, dur), ("tag", name)))
    for i, (name, dur) in enumerate(FILES, 1):
        lines.append("  " + bar(f"Transcription, recording {i}", *tr_progress(name, dur), ("tr", name)))
    lines += ["", "  Ctrl+C closes this view only; the run keeps going."]
    os.system("cls")
    print("\n".join(lines), flush=True)
    time.sleep(10)
