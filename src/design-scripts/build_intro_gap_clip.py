#!/usr/bin/env python3
"""Intro gap clip 2026-12-29.
Rules locked by user: NO background music at all.
Gap fix: trim intro-card exit tail, channel intro fades in earlier (overlap).
Source: zip_silent.mp4 (intro scene 0-10.935s, channel intro from 10.935s).
Before: card exit 10.118-10.868s, crossfade to frozen chan frame 10.635-10.935s,
        channel intro animation+audio start 10.935s.
After:  card exit starts 10.118s (unchanged), channel intro fade-in starts
        10.200s (735ms earlier), fully visible 10.600s (335ms earlier),
        exit tail trimmed 268ms, overlap 400ms, no empty gap.
Audio rebuilt from voice + channel-intro audio only (no music, no sfx).
"""
import hashlib, os, subprocess, wave
import numpy as np

BASE = os.path.expanduser('~/workspace/ref-design/demo')
OUT = os.path.expanduser('~/workspace/your_files/intro-gap-clip-2026-12-29.mp4')
SR = 24000
XFADE_OFF, XFADE_DUR = 10.20, 0.40
CHAN_SRC_START = 10.9346667
TOTAL = 14.0

# --- audio: voice + channel intro only, NO music ---
text = ("The 5 best ziplock bag organizers 2027. Discover the best products "
        "for your lifestyle. We've curated the top selections just for you.")
voice = np.load(os.path.join(BASE, 'tts_cache',
                hashlib.md5(text.encode()).hexdigest() + '.npy')).astype(np.float32)
with wave.open(os.path.join(BASE, 'chan.wav')) as w:
    chan = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
mix = np.zeros(int(TOTAL * SR), dtype=np.float32)
s = int(0.35 * SR); mix[s:s + len(voice)] += voice * 0.95
s = int(XFADE_OFF * SR)
seg = chan[:len(mix) - s] * 0.8
fade = int(XFADE_DUR * SR)
seg[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)
mix[s:s + len(seg)] += seg
wav = '/tmp/intro_gap_mix.wav'
with wave.open(wav, 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())

# --- video: intro (trimmed exit tail) xfade -> channel intro ---
b_dur = TOTAL - XFADE_OFF  # 3.8s of channel intro
fc = (f"[0:v]trim=0:{XFADE_OFF + XFADE_DUR},setpts=PTS-STARTPTS,fps=30[a];"
      f"[0:v]trim={CHAN_SRC_START}:{CHAN_SRC_START + b_dur},setpts=PTS-STARTPTS,fps=30[b];"
      f"[a][b]xfade=transition=fade:duration={XFADE_DUR}:offset={XFADE_OFF}[v]")
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', os.path.join(BASE, 'zip_silent.mp4'),
                '-i', wav, '-filter_complex', fc, '-map', '[v]', '-map', '1:a',
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', '-preset', 'fast',
                '-c:a', 'aac', '-b:a', '160k', '-t', str(TOTAL), OUT], check=True)
print('DONE', OUT)
print(f"card exit start 10.118 | chan fade-in {XFADE_OFF} | fully visible {XFADE_OFF + XFADE_DUR} | overlap {XFADE_DUR}s | music: none")
