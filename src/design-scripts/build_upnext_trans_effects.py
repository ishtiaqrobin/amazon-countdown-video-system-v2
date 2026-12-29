#!/usr/bin/env python3
"""UP NEXT random-effect transition variants (user 2026-12-29).

Same timing v3: pill exit 700ms, 80ms gap, cards together 500ms.
Only change: segment-end -> UP NEXT uses an xfade-family effect
(same set as image/video slot switches, 0.7s like slot switches)
instead of the 300ms background crossfade. Effect starts at card
start (after the 80ms gap); whoosh unchanged.
Pre/post sections rendered once and reused for every effect.
"""
exec(open('/home/hatch/workspace/ref-design/demo/build_upnext_timing_v3_base.py').read())
import subprocess, os

p5, p4 = PRODUCTS[0], PRODUCTS[1]
ve = p5['voice_end']
TAIL, EXIT, GAP = 4.0, 0.84, 0.08
UP, HEAD = 2.3, 3.0
CARD_START = TAIL + EXIT + GAP          # 4.92
TRANS = 0.7                              # same as slot-switch transitions
TOTALC = CARD_START + UP + HEAD          # 10.22 -> 306 frames like v3
NFRAMES = int(TOTALC * FPS)
TRANS_END = CARD_START + TRANS
print('voice_end', ve, 'cards start', CARD_START, 'trans end', TRANS_END,
      'frames', NFRAMES, flush=True)

def down(img):
    return img.convert('RGB').resize((1280, 720), Image.LANCZOS)

def pipe_mp4(path, frames):
    proc = subprocess.Popen(
        ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
         '-s', '1280x720', '-r', str(FPS), '-i', '-', '-an',
         '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16',
         '-preset', 'fast', path], stdin=subprocess.PIPE)
    for fr in frames:
        proc.stdin.write(fr.tobytes())
    proc.stdin.close(); proc.wait()
    print('wrote', path, flush=True)

# ---- classify frames ----
pre_idx = [fi for fi in range(NFRAMES) if fi / FPS < CARD_START]
trans_idx = [fi for fi in range(NFRAMES)
             if CARD_START <= fi / FPS < TRANS_END]
post_idx = [fi for fi in range(NFRAMES) if fi / FPS >= TRANS_END]
print('pre', len(pre_idx), 'trans', len(trans_idx), 'post', len(post_idx), flush=True)

os.makedirs('/tmp/upnext_trans', exist_ok=True)

# ---- pre: segment tail, pill exit, 80ms gap (identical to v3) ----
pipe_mp4('/tmp/upnext_trans/pre.mp4',
         (down(frame_seg(p5, ve - TAIL + fi / FPS)) for fi in pre_idx))

# ---- transition source frames, cached at 1280x720 ----
a_frames, b_frames = [], []
for fi in trans_idx:
    t = fi / FPS
    a_frames.append(down(frame_seg(p5, ve - TAIL + t)))   # product only, pills gone
    b_frames.append(down(frame_upnext(p4, t - CARD_START)))
# save check frames
a_frames[0].save('/tmp/upnext_trans/check_a_start.jpg')
b_frames[-1].save('/tmp/upnext_trans/check_b_end.jpg')

# ---- post: UP NEXT hold + next segment head (identical to v3) ----
def post_frames():
    for fi in post_idx:
        t = fi / FPS
        if t < CARD_START + UP:
            yield down(frame_upnext(p4, t - CARD_START))
        else:
            ht = t - CARD_START - UP
            img = frame_seg(p4, ht)
            if ht < 0.35:
                pr = ease((ht + 0.35) / 0.7)
                img = apply_transition(frame_upnext(p4, UP - 1 / FPS), img,
                                       'circleopen', pr)
            yield down(img)
pipe_mp4('/tmp/upnext_trans/post.mp4', post_frames())

# ---- effect transitions at 1280x720 (mirror of apply_transition) ----
_yy2, _xx2 = np.mgrid[0:720, 0:1280]
def trans1280(a, b, kind, p):
    if kind == 'slideright':
        out = Image.new('RGB', (1280, 720))
        out.paste(a, (int(p * 1280), 0)); out.paste(b, (int((p - 1) * 1280), 0))
        return out
    if kind == 'slideleft':
        out = Image.new('RGB', (1280, 720))
        out.paste(a, (int(-p * 1280), 0)); out.paste(b, (int((1 - p) * 1280), 0))
        return out
    if kind == 'circleopen':
        r = p * math.hypot(1280, 720) / 2
        m = ((_xx2 - 640) ** 2 + (_yy2 - 360) ** 2) <= r * r
    elif kind == 'diagtl':
        m = (_xx2 / 1280 + _yy2 / 720) / 2 <= p
    elif kind == 'vertopen':
        m = np.abs(_xx2 - 640) <= p * 640
    elif kind == 'horizopen':
        m = np.abs(_yy2 - 360) <= p * 360
    else:
        return Image.blend(a, b, p)
    out = a.copy()
    out.paste(b, (0, 0), Image.fromarray(m.astype(np.uint8) * 255))
    return out

# audio from the approved v3 clip (timing unchanged, whoosh at card start)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i',
                os.path.expanduser('~/workspace/your_files/upnext-timing-v3.mp4'),
                '-vn', '-c:a', 'pcm_s16le', '/tmp/upnext_trans/audio.wav'],
               check=True)

EFFECTS = ['slideright', 'slideleft', 'circleopen', 'diagtl',
           'vertopen', 'horizopen']
for fx in EFFECTS:
    frames = []
    for k, fi in enumerate(trans_idx):
        ut = fi / FPS - CARD_START
        pr = ease(ut / TRANS)
        frames.append(trans1280(a_frames[k], b_frames[k], fx, pr))
    frames[len(frames) // 2].save(f'/tmp/upnext_trans/check_{fx}_mid.jpg')
    pipe_mp4(f'/tmp/upnext_trans/trans-{fx}.mp4', frames)
    with open('/tmp/upnext_trans/list.txt', 'w') as f:
        f.write("file '/tmp/upnext_trans/pre.mp4'\n")
        f.write(f"file '/tmp/upnext_trans/trans-{fx}.mp4'\n")
        f.write("file '/tmp/upnext_trans/post.mp4'\n")
    final = os.path.expanduser(f'~/workspace/your_files/upnext-trans-{fx}.mp4')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0',
                    '-i', '/tmp/upnext_trans/list.txt',
                    '-i', '/tmp/upnext_trans/audio.wav',
                    '-map', '0:v', '-map', '1:a',
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '16',
                    '-preset', 'fast', '-r', str(FPS),
                    '-c:a', 'aac', '-b:a', '160k', '-shortest', final],
                   check=True)
    print('DONE', final, flush=True)
print('ALL DONE')
