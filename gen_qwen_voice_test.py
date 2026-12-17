# -*- coding: utf-8 -*-
"""Qwen3-TTS 1.7B CustomVoice 테스트 — 남성(Ryan) / 여성(Sohee)으로 가입혜택 나레이션 합성."""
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
        lines.append((int(m.group(1)), m.group(2).strip()))

model = load_model(MODEL)
print("model loaded", flush=True)

for tag, speaker in SPEAKERS.items():
    vd = os.path.join(OUT, f"qwen_{tag}")
    os.makedirs(vd, exist_ok=True)
    wavs = []
    for n, text in lines:
        wav = os.path.join(vd, f"{n:02d}.wav")
        audio = None
        for r in model.generate_custom_voice(text=text, speaker=speaker, language="korean"):
            arr = np.asarray(r.audio if hasattr(r, "audio") else r[0], dtype=np.float32).reshape(-1)
            audio = arr if audio is None else np.concatenate([audio, arr])
            sr = getattr(r, "sample_rate", None) or 24000
        sf.write(wav, audio, sr, subtype="PCM_16")
        tmpw = wav + ".norm.wav"
        subprocess.run([FF, "-y", "-v", "error", "-i", wav,
                        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-ac", "1", tmpw], check=True)
        os.replace(tmpw, wav)
        wavs.append(wav)
        print(tag, n, round(len(audio) / sr, 2), "s", flush=True)

    sil = os.path.join(vd, "_sil.wav")
    subprocess.run([FF, "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "0.3", sil], check=True)
    parts = []
    for i, w in enumerate(wavs):
        parts += ["-i", w]
        if i < len(wavs) - 1:
            parts += ["-i", sil]
    seq = "".join(f"[{i}:a]" for i in range(len(parts) // 2))
    fc = f"{seq}concat=n={len(parts)//2}:v=0:a=1[a]"
    full = os.path.join(vd, f"qwen_{tag}_full.wav")
    subprocess.run([FF, "-y", "-v", "error"] + parts + ["-filter_complex", fc, "-map", "[a]", full], check=True)
    mp3 = os.path.join(OUT, f"가입혜택_QWEN_{tag}.mp3")
    subprocess.run([FF, "-y", "-v", "error", "-i", full, "-c:a", "libmp3lame", "-b:a", "128k", mp3], check=True)
    d = subprocess.run([FP, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp3],
                       capture_output=True, text=True).stdout.strip()
    print("QWEN", tag, speaker, round(float(d), 2), "s →", mp3, flush=True)
print("DONE", flush=True)
