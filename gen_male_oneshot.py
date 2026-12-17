# -*- coding: utf-8 -*-
"""Supertonic M1~M5 — 나레이션 전체를 한 번에 합성."""
import os, re, subprocess
from supertonic import TTS

EP = "/Users/kim/Documents/민경력회_설문허브"
OUT = os.path.join(EP, "voice_test")
FF = os.path.expanduser("~/.hermes/tools/ffmpeg-9.0.1-darwin-arm64/ffmpeg")
FP = "/opt/homebrew/bin/ffprobe"

lines = []
for raw in open(os.path.join(EP, "가입혜택_나레이션.txt"), encoding="utf-8"):
    raw = raw.strip()
    m = re.match(r"(\d+)\.\s*(.*)", raw)
    if m:
        lines.append(m.group(2).strip())
full = " ".join(lines)

tts = TTS()
for voice in ("M1", "M2", "M3", "M4", "M5"):
    style = tts.get_voice_style(voice)
    w, _ = tts.synthesize(full, voice_style=style, total_steps=12, speed=1.0, lang="ko")
    d_new = os.path.join(OUT, f"{voice}_oneshot")
    os.makedirs(d_new, exist_ok=True)
    raw_w = os.path.join(d_new, "raw.wav")
    tts.save_audio(w, raw_w)
    wav = os.path.join(d_new, "full.wav")
    subprocess.run([FF, "-y", "-v", "error", "-i", raw_w,
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-ac", "1", wav], check=True)
    os.remove(raw_w)
    mp3 = os.path.join(OUT, f"가입혜택_{voice}.mp3")
    subprocess.run([FF, "-y", "-v", "error", "-i", wav, "-c:a", "libmp3lame", "-b:a", "128k", mp3], check=True)
    d = subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav],
                       capture_output=True, text=True).stdout.strip()
    print(voice, round(float(d), 2), "s", flush=True)
print("DONE", flush=True)
