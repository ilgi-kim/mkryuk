# -*- coding: utf-8 -*-
"""가입 혜택 나레이션 합성 — Supertonic F1, 문장별 → 0.3s 간격 이어붙여 mp3."""
import os, re, subprocess

from supertonic import TTS

EP = "/Users/kim/Documents/민경력회_설문허브"
NAR = os.path.join(EP, "_nar_audio")
os.makedirs(NAR, exist_ok=True)
FF = os.path.expanduser("~/.hermes/tools/ffmpeg-9.0.1-darwin-arm64/ffmpeg")
FP = "/opt/homebrew/bin/ffprobe"
VOICE = "F1"
SPEED = 1.0
STEPS = 12

lines = []
for raw in open(os.path.join(EP, "가입혜택_나레이션.txt"), encoding="utf-8"):
    raw = raw.strip()
    m = re.match(r"(\d+)\.\s*(.*)", raw)
    if m:
        lines.append((int(m.group(1)), m.group(2).strip()))

tts = TTS()
style = tts.get_voice_style(VOICE)
wavs = []
for n, text in lines:
    wav = os.path.join(NAR, f"n_{n:02d}.wav")
    w, _ = tts.synthesize(text, voice_style=style, total_steps=STEPS, speed=SPEED, lang="ko")
    raw_w = os.path.join(NAR, f"_raw_{n:02d}.wav")
    tts.save_audio(w, raw_w)
    subprocess.run([FF, "-y", "-v", "error", "-i", raw_w,
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-ac", "1", wav], check=True)
    os.remove(raw_w)
    wavs.append(wav)
    d = subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav],
                       capture_output=True, text=True).stdout.strip()
    print(f"{n:02d} {float(d):5.2f}s", flush=True)

# 0.3초 무음 끼워 이어붙이기
inputs = []
for w in wavs:
    inputs += ["-i", w]
filt = []
for i, w in enumerate(wavs):
    filt.append(f"[{i}:a]")
filt.append(f"concat=n={len(wavs)}:v=0:a=1[cat]")
sil = os.path.join(NAR, "_sil.wav")
subprocess.run([FF, "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.3", sil], check=True)
# 문장 사이 무음: 각 문장 뒤에 0.3초
parts = []
for i, w in enumerate(wavs):
    parts += ["-i", w]
    if i < len(wavs) - 1:
        parts += ["-i", sil]
fc = []
k = 0
seq = []
for i, w in enumerate(wavs):
    fc.append(f"[{k}:a]")
    seq.append(f"[{k}:a]")
    k += 1
    if i < len(wavs) - 1:
        fc.append(f"[{k}:a]")
        seq.append(f"[{k}:a]")
        k += 1
full = "".join(seq) + f"concat=n={len(seq)}:v=0:a=1[a]"
out_wav = os.path.join(EP, "가입혜택_나레이션.wav")
cmd = [FF, "-y", "-v", "error"] + parts + ["-filter_complex", full, "-map", "[a]", out_wav]
subprocess.run(cmd, check=True)
out_mp3 = os.path.join(EP, "가입혜택_나레이션.mp3")
subprocess.run([FF, "-y", "-v", "error", "-i", out_wav, "-c:a", "libmp3lame", "-b:a", "128k", out_mp3], check=True)
d = subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out_mp3],
                   capture_output=True, text=True).stdout.strip()
print("TOTAL", d, "s →", out_mp3, flush=True)
