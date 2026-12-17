# -*- coding: utf-8 -*-
"""남성 목소리 M1~M5 테스트 — 가입 혜택 나레이션 전체를 각 음색으로 합성."""
import os, re, subprocess

from supertonic import TTS

EP = "/Users/kim/Documents/민경력회_설문허브"
OUT = os.path.join(EP, "voice_test")
os.makedirs(OUT, exist_ok=True)
FF = os.path.expanduser("~/.hermes/tools/ffmpeg-9.0.1-darwin-arm64/ffmpeg")
FP = "/opt/homebrew/bin/ffprobe"
SPEED = 1.0
STEPS = 12

lines = []
for raw in open(os.path.join(EP, "가입혜택_나레이션.txt"), encoding="utf-8"):
    raw = raw.strip()
    m = re.match(r"(\d+)\.\s*(.*)", raw)
    if m:
        lines.append((int(m.group(1)), m.group(2).strip()))

tts = TTS()
sil = os.path.join(OUT, "_sil.wav")
subprocess.run([FF, "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.3", sil], check=True)

for voice in ("M1", "M2", "M3", "M4", "M5"):
    vd = os.path.join(OUT, voice)
    os.makedirs(vd, exist_ok=True)
    style = tts.get_voice_style(voice)
    parts = []
    for n, text in lines:
        raw_w = os.path.join(vd, f"_raw_{n:02d}.wav")
        wav = os.path.join(vd, f"{n:02d}.wav")
        w, _ = tts.synthesize(text, voice_style=style, total_steps=STEPS, speed=SPEED, lang="ko")
        tts.save_audio(w, raw_w)
        subprocess.run([FF, "-y", "-v", "error", "-i", raw_w,
                        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-ac", "1", wav], check=True)
        os.remove(raw_w)
        parts += ["-i", wav]
        if n != lines[-1][0]:
            parts += ["-i", sil]
    seq = "".join(f"[{i}:a]" for i in range(len(parts) // 2))
    fc = f"{seq}concat=n={len(parts)//2}:v=0:a=1[a]"
    wav_all = os.path.join(vd, f"{voice}_full.wav")
    subprocess.run([FF, "-y", "-v", "error"] + parts + ["-filter_complex", fc, "-map", "[a]", wav_all], check=True)
    mp3 = os.path.join(OUT, f"가입혜택_{voice}.mp3")
    subprocess.run([FF, "-y", "-v", "error", "-i", wav_all, "-c:a", "libmp3lame", "-b:a", "128k", mp3], check=True)
    d = subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp3],
                       capture_output=True, text=True).stdout.strip()
    print(voice, round(float(d), 2), "s →", mp3, flush=True)
