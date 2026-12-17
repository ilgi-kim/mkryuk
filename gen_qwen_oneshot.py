# -*- coding: utf-8 -*-
"""Qwen3-TTS 1.7B CustomVoice — 나레이션 전체를 한 번에(문단 통째로) 합성. 남성(ryan) / 여성(sohee)."""
import os, re, subprocess
import numpy as np
import soundfile as sf

from mlx_audio.tts.utils import load_model

EP = "/Users/kim/Documents/민경력회_설문허브"
OUT = os.path.join(EP, "voice_test")
FF = os.path.expanduser("~/.hermes/tools/ffmpeg-9.0.1-darwin-arm64/ffmpeg")
FP = "/opt/homebrew/bin/ffprobe"
MODEL = "mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-8bit"
SPEAKERS = {"M": "ryan", "F": "sohee"}

lines = []
for raw in open(os.path.join(EP, "가입혜택_나레이션.txt"), encoding="utf-8"):
    raw = raw.strip()
    m = re.match(r"(\d+)\.\s*(.*)", raw)
    if m:
        lines.append(m.group(2).strip())
fulltext = " ".join(lines)
print("text len", len(fulltext), flush=True)

model = load_model(MODEL)
print("model loaded", flush=True)

for tag, speaker in SPEAKERS.items():
    d_new = os.path.join(OUT, f"qwen_{tag}_oneshot")
    os.makedirs(d_new, exist_ok=True)
    audio = None
    for r in model.generate_custom_voice(text=fulltext, speaker=speaker, language="korean",
                                        max_tokens=8192):
        arr = np.asarray(r.audio if hasattr(r, "audio") else r[0], dtype=np.float32).reshape(-1)
        audio = arr if audio is None else np.concatenate([audio, arr])
        sr = getattr(r, "sample_rate", None) or 24000
    wav = os.path.join(d_new, "full.wav")
    sf.write(wav, audio, sr, subtype="PCM_16")
    tmpw = wav + ".norm.wav"
    subprocess.run([FF, "-y", "-v", "error", "-i", wav,
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-ac", "1", tmpw], check=True)
    os.replace(tmpw, wav)
    mp3 = os.path.join(OUT, f"가입혜택_QWEN_{tag}.mp3")
    subprocess.run([FF, "-y", "-v", "error", "-i", wav, "-c:a", "libmp3lame", "-b:a", "128k", mp3], check=True)
    d = subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav],
                       capture_output=True, text=True).stdout.strip()
    print("QWEN", tag, speaker, round(float(d), 2), "s →", mp3, flush=True)
print("DONE", flush=True)
