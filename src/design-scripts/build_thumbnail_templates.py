#!/usr/bin/env python3
"""Thumbnail templates A/B/C matching new 3D pill design. 1280x720 logical, 2x render."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
from scipy import ndimage

S = 2; LW, LH = 1280, 720; W, H = LW*S, LH*S
BASE = os.path.expanduser('~/workspace/ref-design/demo')
FB = os.path.join(BASE, 'fonts/extras/ttf/Inter-Bold.ttf')
FX = os.path.join(BASE, 'fonts/extras/ttf/Inter-ExtraBold.ttf')
OUT = os.path.expanduser('~/workspace/your_files')
SET = os.path.expanduser('~/workspace/drive-queue/work/chef-knife-set/extracted/chef-knife-set')
P1 = os.path.join(SET, 'B0D9B96TBX/B0D9B96TBX_img_0.jpg')   # #1 Astercook
P5 = os.path.join(SET, 'B0B6QBT4FH/B0B6QBT4FH_img_0.jpg')   # #5 Wusthof
CYAN = (7, 250, 249)

def font(s, x=False): return ImageFont.truetype(FX if x else FB, int(s*S))

def cutout(path):
    """Remove white bg: near-white pixels connected to border become transparent."""
    im = Image.open(path).convert('RGB')
    a = np.asarray(im).astype(int)
    near = (a.min(axis=2) > 242)
    lab, _ = ndimage.label(near)
    border = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(border))
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    # feather edges
    alpha = np.asarray(Image.fromarray(alpha).filter(ImageFilter.GaussianBlur(1.2)))
    out = im.convert('RGBA'); out.putalpha(Image.fromarray(alpha))
    return out.crop(out.getbbox())

def bg():
    """Deep photographic bg: blurred product, darkened, teal-navy gradient + vignette."""
    im = Image.open(P1).convert('RGB')
    im = im.resize((W, int(W*im.height/im.width)))
    im = im.crop((0, (im.height-H)//2, W, (im.height-H)//2+H))
    im = im.filter(ImageFilter.GaussianBlur(38*S))
    im = ImageEnhance.Brightness(im).enhance(0.42)
    im = ImageEnhance.Color(im).enhance(0.55)
    # teal-navy diagonal tint
    y, x = np.mgrid[0:H, 0:W]
    t = (x/W*0.55 + y/H*0.45)
    top = np.array([10, 42, 58.]); bot = np.array([4, 10, 30.])
    tint = (top[None, None, :]*(1-t[:, :, None]) + bot[None, None, :]*t[:, :, None])
    arr = np.asarray(im).astype(float)*0.45 + tint*0.55
    # vignette
    cx, cy = W/2, H/2
    d = np.sqrt(((x-cx)/(W*0.72))**2 + ((y-cy)/(H*0.78))**2)
    arr *= np.clip(1.12 - 0.55*d**2, 0.35, 1)[:, :, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert('RGBA')

def shadow(img, box, r, blur=15, alpha=170, dy=14, dx=6):
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle(
        [box[0]+dx*S, box[1]+dy*S, box[2]+dx*S, box[3]+dy*S], radius=r*S, fill=(0, 0, 0, alpha))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur*S)))

def pill(img, box, r, c_top, c_bot, border=(255, 255, 255), bw=0.5, gloss_a=34, sh=True):
    """3D pill: vertical gradient + gloss + wide soft shadow + thin border. box logical."""
    x0, y0, x1, y1 = [int(v*S) for v in box]; w, h = x1-x0, y1-y0
    if sh: shadow(img, [x0, y0, x1, y1], r)
    t = np.linspace(0, 1, h)[:, None]
    grad = (np.array(c_top)*(1-t) + np.array(c_bot)*t).astype(np.uint8)
    layer = Image.fromarray(np.repeat(grad[:, None, :], w, axis=1)).convert('RGBA')
    # gloss highlight top
    g = np.clip(1-np.linspace(0, 1, h)*2.2, 0, 1)**1.5*gloss_a
    gl = np.zeros((h, w, 4), np.uint8); gl[:, :, :3] = 255; gl[:, :, 3] = g[:, None].astype(np.uint8)
    layer.alpha_composite(Image.fromarray(gl))
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w-1, h-1], radius=r*S, fill=255)
    layer.putalpha(m)
    img.alpha_composite(layer, (x0, y0))
    if border:
        ImageDraw.Draw(img).rounded_rectangle([x0, y0, x1, y1], radius=r*S,
                                              outline=border+(255,), width=max(1, int(bw*S)))

def text(img, xy, s, fnt, fill='white', anchor='la', stroke=0, sh=True):
    d = ImageDraw.Draw(img)
    if sh:
        d.text((xy[0]*S+3*S, xy[1]*S+4*S), s, font=fnt, fill=(0, 0, 0, 190),
               anchor=anchor, stroke_width=stroke*S, stroke_fill=(0, 0, 0, 190))
    d.text((xy[0]*S, xy[1]*S), s, font=fnt, fill=fill, anchor=anchor,
           stroke_width=stroke*S, stroke_fill=(0, 0, 0, 255) if stroke else None)

def paste_product(img, prod, cx, cy, max_h, glow=None, max_w=None):
    p = prod.copy()
    p.thumbnail((int((max_w or max_h*1.6)*S), int(max_h*S)), Image.LANCZOS)
    x, y = int(cx*S-p.width/2), int(cy*S-p.height/2)
    if glow:
        g = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ga = p.split()[3].point(lambda v: int(v*0.55))
        gl = Image.new('RGBA', p.size, glow+(255,)); gl.putalpha(ga)
        g.alpha_composite(gl, (x, y))
        img.alpha_composite(g.filter(ImageFilter.GaussianBlur(26*S)))
    # drop shadow
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sa = p.split()[3].point(lambda v: int(v*0.6))
    sl = Image.new('RGBA', p.size, (0, 0, 0, 255)); sl.putalpha(sa)
    sh.alpha_composite(sl, (x+8*S, y+14*S))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(13*S)))
    img.alpha_composite(p, (x, y))
    return p.width/S, p.height/S

prod1 = cutout(P1); prod5 = cutout(P5)

# ---------- A: big number + product ----------
img = bg()
paste_product(img, prod1, 955, 368, 640, max_w=610)
# huge 5, purple gradient via mask
f5 = font(430, x=True)
mask = Image.new('L', (520*S, 520*S), 0)
ImageDraw.Draw(mask).text((260*S, 268*S), '5', font=f5, fill=255, anchor='mm',
                           stroke_width=4*S)
t = np.linspace(0, 1, mask.height)[:, None]
grad = (np.array([180, 92, 255.])*(1-t) + np.array([92, 16, 205.])*t).astype(np.uint8)
num = Image.fromarray(np.repeat(grad[:, None, :], mask.width, axis=1)).convert('RGBA')
num.putalpha(mask)
sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
sl = Image.new('RGBA', num.size, (0, 0, 0, 255)); sl.putalpha(mask.point(lambda v: int(v*0.65)))
sh.alpha_composite(sl, (int(-8*S)+7*S, int(88*S)+12*S))
img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14*S)))
img.alpha_composite(num, (int(-8*S), int(88*S)))
text(img, (385, 205), 'BEST', font(84, x=True), anchor='lm', stroke=2)
text(img, (385, 300), 'CHEF KNIFE', font(76, x=True), fill=CYAN, anchor='lm', stroke=2)
text(img, (385, 395), 'SETS', font(84, x=True), anchor='lm', stroke=2)
pill(img, [58, 598, 428, 664], 33, (255, 190, 60), (240, 110, 0), bw=0.5)
text(img, (243, 631), "2027 BUYER'S GUIDE", font(31, x=True), anchor='mm', sh=False)
img.resize((LW, LH), Image.LANCZOS).save(os.path.join(OUT, 'thumbnail-template-a.png'))

# ---------- B: TOP 5 badge, text left, product right ----------
img = bg()
paste_product(img, prod1, 945, 372, 660)
pill(img, [52, 52, 332, 138], 24, (150, 60, 245), (92, 16, 205), border=(255, 255, 255), bw=2.5)
# inner inset line
ImageDraw.Draw(img).rounded_rectangle([66*S, 66*S, 318*S, 124*S], radius=16*S,
                                      outline=(255, 255, 255, 255), width=max(1, int(0.6*S)))
text(img, (192, 95), '★ TOP 5', font(52, x=True), anchor='mm', sh=False)
text(img, (54, 232), 'BEST CHEF', font(88, x=True), anchor='lm', stroke=2)
text(img, (54, 332), 'KNIFE SETS', font(88, x=True), fill=CYAN, anchor='lm', stroke=2)
text(img, (54, 428), 'of 2027', font(64, x=True), anchor='lm', stroke=2)
pill(img, [52, 540, 512, 612], 36, (255, 190, 60), (240, 110, 0), bw=0.5)
text(img, (282, 576), 'SHARP PICKS INSIDE →', font(32, x=True), anchor='mm', sh=False)
img.resize((LW, LH), Image.LANCZOS).save(os.path.join(OUT, 'thumbnail-template-b.png'))

# ---------- C: versus ----------
img = bg()
# split tint: left cyan-ish, right purple-ish
ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(ov)
d.polygon([(0, 0), (W*0.56, 0), (W*0.44, H), (0, H)], fill=(7, 120, 130, 70))
d.polygon([(W*0.56, 0), (W, 0), (W, H), (W*0.44, H)], fill=(92, 16, 205, 62))
img.alpha_composite(ov)
paste_product(img, prod1, 300, 440, 470)
paste_product(img, prod5, 972, 440, 470, max_w=560)
text(img, (640, 92), 'WHICH KNIFE SET', font(76, x=True), anchor='mm', stroke=2)
text(img, (640, 172), 'WINS?', font(76, x=True), fill=CYAN, anchor='mm', stroke=2)
# VS orange circle 3D
pill(img, [552, 322, 728, 498], 88, (255, 190, 60), (240, 110, 0), border=(255, 255, 255), bw=3)
text(img, (640, 410), 'VS', font(84, x=True), anchor='mm', sh=False)
pill(img, [128, 618, 472, 676], 29, (38, 48, 78), (8, 12, 26), border=CYAN, bw=1)
text(img, (300, 647), '#1 ASTERCOOK', font(30, x=True), anchor='mm', sh=False)
pill(img, [808, 618, 1152, 676], 29, (38, 48, 78), (8, 12, 26), border=(150, 60, 245), bw=1)
text(img, (980, 647), '#5 WÜSTHOF', font(30, x=True), anchor='mm', sh=False)
img.resize((LW, LH), Image.LANCZOS).save(os.path.join(OUT, 'thumbnail-template-c.png'))
print('done')
