import json, sys, os
import numpy as np
W = os.path.join(os.path.dirname(__file__), "..", "work")
for name in ("20261102051620", "20261102101628"):
    segs, blocks = [], []
    for line in open(os.path.join(W, name + ".jsonl"), encoding="utf-8"):
        r = json.loads(line)
        (segs if r["type"] == "seg" else blocks).append(r)
    good = [s for s in segs if s["lp"] > -1.0 and s["cr"] < 2.4]
    print(name, "blocks", len(blocks), "last end", blocks[-1]["block_end"], "chunks", sum(b["chunks"] for b in blocks),
          "took h", round(sum(b["took"] for b in blocks) / 3600, 2))
    print("  segs", len(segs), "good", len(good), "he", sum(s["lang"] == "he" for s in good), "ar", sum(s["lang"] == "ar" for s in good),
          "chars good", sum(len(s["text"]) for s in good))
    L = json.load(open(os.path.join(W, name + "_labels.json")))
    S = np.load(os.path.join(W, name + "_scores.npy")).astype(float)
    for lab in ("Shout", "Yell", "Screaming", "Children shouting", "Crying, sobbing", "Baby cry, infant cry", "Whimper", "Wail, moan",
                "Slap, smack", "Smash, crash", "Bang", "Thump, thud", "Slam", "Breaking", "Whack, thwack"):
        c = S[:, L.index(lab)]
        print(f"  {lab:<22} >0.2: {int((c > 0.2).sum()):4d}  >0.4: {int((c > 0.4).sum()):4d}  max {c.max():.2f}")
