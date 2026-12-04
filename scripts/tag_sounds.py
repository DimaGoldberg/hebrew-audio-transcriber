"""Audio event tagging (AudioSet classes: shout, scream, crying, slap, crash...) on 10 s windows.

usage: tag_sounds.py OUT_PREFIX WAV [start_sec end_sec]
Writes OUT_PREFIX_scores.npy (windows x 527, float16), OUT_PREFIX_times.npy, OUT_PREFIX_labels.json. Resumable.
"""
import sys, os, json, time
import numpy as np
import soundfile as sf
import torch
from transformers import ASTFeatureExtractor, ASTForAudioClassification

SR, WIN, BATCH = 16000, 10.0, 4
prefix, wav = sys.argv[1], sys.argv[2]
info = sf.info(wav)
t0 = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
t1 = float(sys.argv[4]) if len(sys.argv) > 4 else info.duration

torch.set_num_threads(4)
name = "MIT/ast-finetuned-audioset-10-10-0.4593"
fe = ASTFeatureExtractor.from_pretrained(name)
model = ASTForAudioClassification.from_pretrained(name).eval()
labels = [model.config.id2label[i] for i in range(model.config.num_labels)]
json.dump(labels, open(prefix + "_labels.json", "w", encoding="utf-8"))

starts = np.arange(t0, t1 - 1.0, WIN)
sp, tp = prefix + "_scores.npy", prefix + "_times.npy"
scores = list(np.load(sp)) if os.path.exists(sp) else []
tic = time.time()
with torch.no_grad():
    for i in range(len(scores), len(starts), BATCH):
        clips = []
        for s in starts[i:i + BATCH]:
            a, _ = sf.read(wav, start=int(s * SR), stop=int(min(s + WIN, t1) * SR), dtype="float32")
            clips.append(a)
        x = fe(clips, sampling_rate=SR, return_tensors="pt")
        p = torch.sigmoid(model(**x).logits).numpy().astype(np.float16)
        scores.extend(p)
        if (i // BATCH) % 25 == 0:
            np.save(sp, np.array(scores)); np.save(tp, starts[:len(scores)])
            print(f"{len(scores)}/{len(starts)} windows, {time.time() - tic:.0f}s", flush=True)
np.save(sp, np.array(scores)); np.save(tp, starts[:len(scores)])
print("done", len(scores), f"{time.time() - tic:.0f}s")
