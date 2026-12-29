#!/usr/bin/env python3
"""Intro transition v5 (2026-12-29): background blur CONSTANT whole intro.
v4 bug: head bg = blurred_bg(blur=32 logical, dark=0.42) from build_ziplock,
but transition bg was inpainted still + GaussianBlur(40) at 1280 -> sudden
extra blur when card started moving down. v5 reconstructs the EXACT intro_bg
(same product image, cover 2560x1440, blur 64 @2x, brightness 0.42, Lanczos
downscale) and uses it for the transition, so blur is identical first frame
to end; real bg also means no color smear. All other v4 rules kept: exit
mirror speed 60px/0.52s, then channel intro wipe from RIGHT, no shadow
halo, no music. Timing: transition 10.118, card down 10.118-10.638,
chan wipe 10.638-11.438, total 14.0s."""
import hashlib, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BASE = os.path.expanduser('~/workspace/ref-design/demo')
OUT = os.path.expanduser('~/workspace/your_files/intro-transition-behind-2026-12-29.mp4')
SR, FPS, W, H = 24000, 30, 1280, 720
# entrance speed: 75px / 0.65s; exit 60px at same speed = 0.52s
CHAN_DELAY = 60 / (75 / 0.65)          # 0.52s card-down, mirror ease
T_START, T_DUR = 10.118, CHAN_DELAY + 0.80   # + 0.80s chan wipe
TOTAL = 14.0
def ease(x): x = max(0, min(1, x)); return x*x*(3-2*x)  # smoothstep, no front-load

# --- still frame (card centred) -> card layer; bg = EXACT intro_bg ---
still = Image.open('/tmp/intro_v2/still.png').convert('RGB')
# Reconstruct build_ziplock blurred_bg(PRODUCTS[4] img0, dark=0.42, blur=32)
# bit-for-bit: cover-crop at 2560x1440, GaussianBlur(32*2), brightness 0.42,
# then Lanczos downscale to 1280x720 (same as zip_silent render). Same bg
# object the head uses -> blur constant, no jump at transition, no smear.
from PIL import ImageEnhance
_src = os.path.expanduser('~/workspace/ref-design/ziplock/ziplock-bag-organizer/'
                          'B0H9RC8PWB/B0H9RC8PWB_img_0.jpg')
_im = Image.open(_src).convert('RGB')
_scale = max(2560 / _im.width, 1440 / _im.height)
_im = _im.resize((int(_im.width * _scale) + 1, int(_im.height * _scale) + 1),
                 Image.LANCZOS)
_x = (_im.width - 2560) // 2; _y = (_im.height - 1440) // 2
_im = _im.crop((_x, _y, _x + 2560, _y + 1440)).filter(ImageFilter.GaussianBlur(64))
_im = ImageEnhance.Brightness(_im).enhance(0.42)
bg = _im.resize((W, H), Image.LANCZOS)
# card box logical 800x300 centred: x240-1040 y210-510, pad for shadow
# v6: black shadow stays during exit. Head card = pill_A shadow=True ->
# wide_shadow: blur15, alpha170, offset (+6,+14), r24 (logical). Rebuild the
# same shadow as its own layer under the card; it moves down + fades WITH
# the card. Wide margins so blur tails never clip into a halo rectangle.
box = (165, 135, 1115, 595)          # 950x460, card at +75,+75
card = still.crop((240, 210, 1040, 510)).convert('RGBA')
mask = Image.new('L', card.size, 0)
ImageDraw.Draw(mask).rounded_rectangle([0, 0, 800, 300], radius=24, fill=255)
mask = mask.filter(ImageFilter.GaussianBlur(0.8))  # tight edge, NO shadow halo
card.putalpha(mask)
shadow = Image.new('RGBA', (950, 460), (0, 0, 0, 0))
ImageDraw.Draw(shadow).rounded_rectangle(
    [75 + 6, 75 + 14, 75 + 6 + 800, 75 + 14 + 300], radius=24, fill=(0, 0, 0, 170))
shadow = shadow.filter(ImageFilter.GaussianBlur(15))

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
    sh = shadow.copy()
    sh.putalpha(sh.split()[3].point(lambda v: int(v * (1 - fade))))
    # channel intro from BEHIND: scale up from centre + fade in, behind card
    cp = max(0.0, min(1.0, (t - CHAN_DELAY) / (T_DUR - CHAN_DELAY)))
    if cp > 0:
        ci = int(t * FPS) + 1
        chan = Image.open(f'/tmp/intro_v2/chan/{ci:04d}.jpg').convert('RGBA')
        sc = 0.82 + 0.18 * ease(cp)          # zoom 82% -> 100%
        nw, nh = int(W * sc), int(H * sc)
        chan = chan.resize((nw, nh), Image.LANCZOS)
        # feather edges so scaled frame has no hard rectangle border
        yy, xx = np.mgrid[0:nh, 0:nw]
        d_edge = np.minimum(np.minimum(xx, nw - 1 - xx), np.minimum(yy, nh - 1 - yy))
        feather = np.clip(d_edge / 70, 0, 1)
        chan.putalpha(Image.fromarray((feather * 255 * ease(cp)).astype(np.uint8)))
        frame.alpha_composite(chan, ((W - nw) // 2, (H - nh) // 2))
    frame.alpha_composite(sh, (box[0], box[1] + int(60 * down)))  # shadow with card
    frame.alpha_composite(c, (240, 210 + int(60 * down)))  # down 60px first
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
      f"no color smear, no shadow halo | chan behind scale/fade starts "
      f"{T_START+CHAN_DELAY:.3f}s | music: none")
