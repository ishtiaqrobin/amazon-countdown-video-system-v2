#!/usr/bin/env python3
"""Intro transition v4 (2026-12-29, user screenshot image-9f764141.png):
card exit = MIRROR of entrance. Entrance: rises 75px in 0.65s smoothstep
(avg 115.4px/s, peak 173.1px/s). Exit: down 60px at SAME speed/profile
=> 0.52s, then channel intro wipes in from RIGHT. NO color smear above
card: bg is inpainted (card area removed before blur), NO shadow halo,
NO music. Timing: transition starts 10.118, card down 10.118-10.638,
chan wipe 10.638-11.438, total 14.0s."""
import hashlib, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BASE = os.path.expanduser('~/workspace/ref-design/demo')
OUT = os.path.expanduser('~/workspace/your_files/intro-transition-v4-2026-12-29.mp4')
SR, FPS, W, H = 24000, 30, 1280, 720
# entrance speed: 75px / 0.65s; exit 60px at same speed = 0.52s
CHAN_DELAY = 60 / (75 / 0.65)          # 0.52s card-down, mirror ease
T_START, T_DUR = 10.118, CHAN_DELAY + 0.80   # + 0.80s chan wipe
TOTAL = 14.0
def ease(x): x = max(0, min(1, x)); return x*x*(3-2*x)  # smoothstep, no front-load

# --- still frame (card centred) -> bg (card blurred out) + card layer ---
still = Image.open('/tmp/intro_v2/still.png').convert('RGB')
# bg WITHOUT card: fill card region by vertical interpolation between the
# rows just above/below the card, THEN blur -> no blue color smear/trail
# left above the card as it moves down (user-marked area).
_arr = np.asarray(still, np.float32).copy()
_y0, _y1, _x0, _x1 = 195, 525, 225, 1055     # card 240-1040 x 210-510 + margin
_top = _arr[_y0 - 6:_y0].mean(axis=0)        # row above card, per column
_bot = _arr[_y1:_y1 + 6].mean(axis=0)        # row below card
_t = np.linspace(0, 1, _y1 - _y0, dtype=np.float32)[:, None, None]
_arr[_y0:_y1, _x0:_x1] = _top[None, _x0:_x1] * (1 - _t) + _bot[None, _x0:_x1] * _t
bg = Image.fromarray(_arr.astype(np.uint8)).filter(ImageFilter.GaussianBlur(40))
# card box logical 800x300 centred: x240-1040 y210-510, pad for shadow
box = (215, 185, 1065, 545)
card = still.crop(box).convert('RGBA')
mask = Image.new('L', card.size, 0)
ImageDraw.Draw(mask).rounded_rectangle([25, 25, 825, 325], radius=24, fill=255)
mask = mask.filter(ImageFilter.GaussianBlur(0.8))  # tight edge, NO shadow halo
card.putalpha(mask)

# --- transition frames -> rawvideo pipe segment ---
n = int(T_DUR * FPS)
raw = '/tmp/intro_v2/trans.mp4'
proc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo',
    '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', '-preset', 'fast', raw],
    stdin=subprocess.PIPE)
xs = np.arange(W, dtype=np.float32)[None, :]
for i in range(n):
    t = i / FPS; p = ease(t / T_DUR)
    frame = bg.copy().convert('RGBA')
    c = card.copy()
    down = ease(min(1.0, t / CHAN_DELAY)) if CHAN_DELAY else 1.0
    fade = ease(max(0.0, (t - CHAN_DELAY) / (T_DUR - CHAN_DELAY)))
    a = c.split()[3].point(lambda v: int(v * (1 - fade)))
    c.putalpha(a)
    frame.alpha_composite(c, (box[0], box[1] + int(60 * down)))  # down 60px first
    # channel intro wipe from right, soft edge 200px, slight fade
    cp = max(0.0, min(1.0, (t - CHAN_DELAY) / (T_DUR - CHAN_DELAY)))
    if cp > 0:
        ci = int(t * FPS) + 1
        chan = Image.open(f'/tmp/intro_v2/chan/{ci:04d}.jpg').convert('RGB')
        edge = W * (1 - ease(cp))            # edge travels right -> left
        alpha = np.clip((xs - edge) / 200 + 0.5, 0, 1) * min(1, cp * 3)
        alpha = np.repeat(alpha, H, axis=0)
        out = (np.asarray(frame.convert('RGB'), np.float32) * (1 - alpha[..., None])
               + np.asarray(chan, np.float32) * alpha[..., None])
        frame = Image.fromarray(out.astype(np.uint8))
    proc.stdin.write(np.asarray(frame.convert('RGB')).tobytes())
proc.stdin.close(); proc.wait()

# --- audio: voice + channel intro only, NO music ---
text = ("The 5 best ziplock bag organizers 2027. Discover the best products "
        "for your lifestyle. We've curated the top selections just for you.")
voice = np.load(os.path.join(BASE, 'tts_cache',
                hashlib.md5(text.encode()).hexdigest() + '.npy')).astype(np.float32)
with wave.open(os.path.join(BASE, 'chan.wav')) as w:
    chan_a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
mix = np.zeros(int(TOTAL * SR), dtype=np.float32)
s = int(0.35 * SR); mix[s:s + len(voice)] += voice * 0.95
s = int((T_START + CHAN_DELAY) * SR)
seg = chan_a[:len(mix) - s] * 0.8
fade = int(0.4 * SR); seg[:fade] *= np.linspace(0, 1, fade, dtype=np.float32)
mix[s:s + len(seg)] += seg
wav = '/tmp/intro_v2/mix.wav'
with wave.open(wav, 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())

# --- assemble: intro head + transition + chan continuation ---
chan_cont_start = T_DUR - CHAN_DELAY          # chan local t at transition end
fc = (f"[0:v]trim=0:{T_START},setpts=PTS-STARTPTS,fps=30[a];"
      f"[1:v]fps=30[b];"
      f"[2:v]trim={chan_cont_start}:,setpts=PTS-STARTPTS,fps=30,scale=1280:720[c];"
      f"[a][b][c]concat=n=3:v=1:a=0[v]")
subprocess.run(['ffmpeg', '-y', '-v', 'error',
    '-i', os.path.join(BASE, 'zip_silent.mp4'), '-i', raw,
    '-i', os.path.join(BASE, 'channel-intro-original-drive.mp4'), '-i', wav,
    '-filter_complex', fc, '-map', '[v]', '-map', '3:a',
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16', '-preset', 'fast',
    '-c:a', 'aac', '-b:a', '160k', '-t', str(TOTAL), OUT], check=True)
print('DONE', OUT)
print(f"transition {T_START}-{T_START+T_DUR:.3f}s | card down 60px in {CHAN_DELAY:.2f}s "
      f"(same speed as entrance 75px/0.65s = {75/0.65:.1f}px/s avg, mirror smoothstep), "
      f"no color smear, no shadow halo | chan wipe from right starts "
      f"{T_START+CHAN_DELAY:.3f}s | music: none")
