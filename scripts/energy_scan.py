"""Quick loudness scan: per-0.5s RMS in dBFS for each WAV, saved as .npy, with a summary."""
import sys, os
import numpy as np
import soundfile as sf

FRAME = 0.5
out_dir = sys.argv[1]
os.makedirs(out_dir, exist_ok=True)
for path in sys.argv[2:]:
    with sf.SoundFile(path) as f:
        sr = f.samplerate
        n = int(sr * FRAME)
        vals = []
        for block in f.blocks(blocksize=n * 1200, dtype="float32"):
            usable = len(block) // n * n
            if usable == 0:
                continue
            b = block[:usable].reshape(-1, n)
            b = b - b.mean(axis=1, keepdims=True)
            vals.append(np.sqrt((b ** 2).mean(axis=1) + 1e-12))
    rms = np.concatenate(vals)
    db = 20 * np.log10(rms)
    name = os.path.splitext(os.path.basename(path))[0]
    np.save(os.path.join(out_dir, name + "_rmsdb.npy"), db)
    pct = np.percentile(db, [1, 10, 25, 50, 75, 90, 99, 99.9])
    print(name, "frames", len(db), "hours", round(len(db) * FRAME / 3600, 2))
    print("  percentiles dBFS 1/10/25/50/75/90/99/99.9:", np.round(pct, 1))
    floor = np.percentile(db, 10)
    for thr in (6, 10, 15, 20, 30):
        print(f"  > floor+{thr}dB: {np.mean(db > floor + thr) * 100:.1f}% = {np.sum(db > floor + thr) * FRAME / 60:.0f} min")
    # hourly profile
    per_h = int(3600 / FRAME)
    for h in range(0, len(db), per_h):
        seg = db[h:h + per_h]
        print(f"  hour {h // per_h}: median {np.median(seg):.1f}  p95 {np.percentile(seg, 95):.1f}  max {seg.max():.1f}  active(>floor+10) {np.mean(seg > floor + 10) * 100:.0f}%")
