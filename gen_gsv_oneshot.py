# -*- coding: utf-8 -*-
"""GPT-SoVITS — 나레이션 전체를 한 번에 합성 (남성 ref / 여성 ref)."""
import os, re, subprocess

EP = "/Users/kim/Documents/민경력회_설문허브"
OUT = os.path.join(EP, "voice_test")
GSV = os.path.join(EP, "gen_gsv_oneshot.py")
SYNTH = "/Users/kim/Movies/숏츠/8편/립싱크테스트/gsv_synth.py"
PY = os.path.expanduser("~/.hermes/venvs/gsv/bin/python")
FF = os.path.expanduser("~/.hermes/tools/ffmpeg-9.0.1-darwin-arm64/ffmpeg")

lines = []
for raw in open(os.path.join(EP, "가입혜택_나레이션.txt"), encoding="utf-8"):
    raw = raw.strip()
    m = re.match(r"(\d+)\.\s*(.*)", raw)
    if m:
        lines.append(m.group(2).strip())
full = " ".join(lines)
ref_text = lines[0]

jobs = {
    "M": os.path.join(OUT, "M2", "01.wav"),          # Supertonic M2 남성
    "F": os.path.join(EP, "_nar_audio", "n_01.wav"),  # Supertonic F1 여성
}

for tag, ref in jobs.items():
    out_wav = os.path.join(OUT, f"가입혜택_GSV_{tag}.wav")
    cmd = [SYNTH, "--ref", ref, "--ref_text", ref_text, "--text", full, "--out", out_wav,
           "--speed", "1.0", "--seed", "42"]
    r = subprocess.run([PY, SYNTH, "--ref", ref, "--ref_text", ref_text, "--text", full,
                        "--out", out_wav, "--speed", "1.0", "--seed", "42"],
                       capture_output=True, text=True)
    print(tag, "rc", r.returncode, r.stdout[-300:], r.stderr[-300:], flush=True)
    if r.returncode != 0:
        continue
    tmp = out_wav + ".norm.wav"
    subprocess.run([FF, "-y", "-v", "error", "-i", out_wav,
                    "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-ac", "1", tmp], check=True)
    os.replace(tmp, out_wav)
    mp3 = os.path.join(OUT, f"가입혜택_GSV_{tag}.mp3")
    subprocess.run([FF, "-y", "-v", "error", "-i", out_wav, "-c:a", "libmp3lame", "-b:a", "128k", mp3], check=True)
    d = subprocess.run(["/opt/homebrew/bin/ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", out_wav], capture_output=True, text=True).stdout.strip()
    print("GSV", tag, round(float(d), 2), "s →", mp3, flush=True)
print("DONE", flush=True)
