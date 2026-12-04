"""Hebrew/Arabic transcription with per-chunk language detection. Resumable.

usage: transcribe.py OUT.jsonl WAV TAG_PREFIX [start_sec end_sec]
Audio is cut in 30 s chunks; a chunk is transcribed only if the sound tagger (tag_sounds.py)
heard speech in it. Hebrew chunks -> ivrit-ai Hebrew-tuned Whisper; Arabic -> Whisper large-v3-turbo.
"""
import sys, os, json, time
import numpy as np
import soundfile as sf
from faster_whisper import WhisperModel

SR = 16000
BLOCK = 600          # seconds per resumable block
CHUNK = 30.0
SPEECH_THR = 0.25
out_path, wav, tag_prefix = sys.argv[1], sys.argv[2], sys.argv[3]
info = sf.info(wav)
assert info.samplerate == SR
t0 = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
t1 = float(sys.argv[5]) if len(sys.argv) > 5 else info.duration

labels = json.load(open(tag_prefix + "_labels.json", encoding="utf-8"))
scores = np.load(tag_prefix + "_scores.npy").astype(np.float32)
times = np.load(tag_prefix + "_times.npy")
speech_cols = [labels.index(x) for x in ("Speech", "Child speech, kid speaking", "Conversation",
                                         "Shout", "Yell", "Children shouting", "Screaming")]
speech_score = scores[:, speech_cols].max(axis=1)


def has_speech(a, b):
    m = (times < b) & (times + 10.0 > a)
    return bool(m.any() and speech_score[m].max() >= SPEECH_THR)


done = set()
if os.path.exists(out_path):
    with open(out_path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if r.get("type") == "block_done":
                done.add(r["block_start"])

general = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8", cpu_threads=4)
hebrew = WhisperModel("ivrit-ai/whisper-large-v3-turbo-ct2", device="cpu", compute_type="int8", cpu_threads=4)


def run(model, audio, lang):
    segs, _ = model.transcribe(audio, language=lang, beam_size=3, vad_filter=False,
                               condition_on_previous_text=False, temperature=[0.0, 0.4],
                               no_speech_threshold=0.6, compression_ratio_threshold=2.4)
    return [dict(s=float(x.start), e=float(x.end), text=x.text.strip(),
                 lp=round(x.avg_logprob, 3), nsp=round(x.no_speech_prob, 3),
                 cr=round(x.compression_ratio, 2)) for x in segs if x.text.strip()]


with open(out_path, "a", encoding="utf-8") as out:
    b0 = t0
    while b0 < t1:
        b1 = min(b0 + BLOCK, t1)
        if b0 in done:
            b0 = b1; continue
        tic = time.time()
        audio, _ = sf.read(wav, start=int(b0 * SR), stop=int(b1 * SR), dtype="float32")
        n_done = 0
        a = 0.0
        while a < b1 - b0 - 1.0:
            b = min(a + CHUNK, b1 - b0)
            if has_speech(b0 + a, b0 + b):
                clip = audio[int(a * SR):int(b * SR)]
                _, _, allp = general.detect_language(clip)
                p = dict(allp)
                he, ar = p.get("he", 0.0), p.get("ar", 0.0)
                top = max(p, key=p.get)
                lang = "ar" if ar > he else "he"
                res = run(general if lang == "ar" else hebrew, clip, lang)
                for r in res:
                    out.write(json.dumps(dict(
                        type="seg", start=round(b0 + a + r["s"], 2), end=round(b0 + a + r["e"], 2),
                        lang=lang, p_he=round(he, 3), p_ar=round(ar, 3), top=top,
                        text=r["text"], lp=r["lp"], nsp=r["nsp"], cr=r["cr"]), ensure_ascii=False) + "\n")
                out.flush()
                n_done += 1
            a = b
        out.write(json.dumps(dict(type="block_done", block_start=b0, block_end=b1,
                                  chunks=n_done, took=round(time.time() - tic, 1))) + "\n")
        out.flush()
        print(f"block {b0:.0f}-{b1:.0f} chunks {n_done} took {time.time() - tic:.0f}s", flush=True)
        b0 = b1
