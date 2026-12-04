# Hebrew audio transcriber

Local pipeline that turns long WAV recordings (16 kHz mono) into a Hebrew transcript split into scenes, translates Arabic speech to Hebrew, and marks heavy crying, very loud voices and screams in bold with short audio clips. Everything runs on the CPU; no audio leaves the computer.

Recordings and all outputs are excluded from git (see `.gitignore`).

## Setup

```bash
python -m venv .venv
.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

ffmpeg must be on the PATH. Models download from Hugging Face on first run: `large-v3-turbo` and `ivrit-ai/whisper-large-v3-turbo-ct2` for speech, `MIT/ast-finetuned-audioset-10-10-0.4593` for sound events.

## Steps

| Step | Script | Output in `work/` |
|---|---|---|
| Loudness per 0.5 s | `energy_scan.py work FILE.WAV ...` | `NAME_rmsdb.npy` |
| Sound events per 10 s (crying, screaming, speech...) | `tag_sounds.py work/NAME NAME.WAV` | `NAME_scores.npy`, `NAME_times.npy`, `NAME_labels.json` |
| Transcription, Hebrew or Arabic per 30 s chunk (resumable) | `transcribe.py work/NAME.jsonl NAME.WAV work/NAME` | `NAME.jsonl` |
| Filter, merge lines, detect events, define scenes | `prepare.py` | `prepared.json`, `arabic.txt` |
| Arabic to Hebrew translation | written by hand from `arabic.txt` | `translations.json` |
| Cut scenes and clips, write transcript | `build.py` | `scenes/`, `marked_clips/`, `transcript.html` |
| Shareable page version | `build_share.py OUT.html` | page plus clip list |

`progress.py` shows live progress bars while tagging and transcription run; `stats.py` prints a summary.

The recording file names are set in the `FILES` lists inside `prepare.py`, `build.py`, `build_share.py` and `progress.py`.

## Limits

- Speech detection uses the sound tagger, because the Silero VAD found no speech in muffled recordings.
- "Very loud voice" is a volume threshold, not a recognised shout.
- The transcript is automatic and needs listening to confirm.
