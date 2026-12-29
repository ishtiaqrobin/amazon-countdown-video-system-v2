#!/usr/bin/env python3
"""Intro clip v5 (2026-12-29): card rises from ORIGINAL 75px below centre
over 0.65s (as full final video); only 67ms (2 frames) head trimmed
so card is visible from frame 1. Mirrors build_full_final.py
frame_intro/draw_intro_card exactly; renders intro (10.145s) + start of
channel intro, total 12s, audio taken from the final full video."""
import os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W,H,FPS=2560,1440,30
S=2; LW,LH=1280,720
BASE=os.path.expanduser('~/workspace/ref-design/demo')
FB=os.path.join(BASE,'fonts/extras/ttf/Inter-Bold.ttf')
FR=os.path.join(BASE,'fonts/extras/ttf/Inter-Regular.ttf')
def font(s,b=True): return ImageFont.truetype(FB if b else FR,int(s*S))
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
def lerp(a,b,x): return a+(b-a)*x

_RealDraw=ImageDraw.Draw
class SD:
    def __init__(self,im): self.d=_RealDraw(im)
    def _box(self,b): return [v*S for v in b]
    def rounded_rectangle(self,box,radius=0,**kw):
        if 'width' in kw: kw['width']=max(1,int(round(kw['width']*S)))
        self.d.rounded_rectangle(self._box(box),radius=radius*S,**kw)
    def text(self,xy,t,**kw): self.d.text((xy[0]*S,xy[1]*S),t,**kw)
    def textlength(self,t,font=None): return self.d.textlength(t,font=font)/S
ImageDraw.Draw=lambda im: SD(im)

def rr(d,box,r,**kw): d.rounded_rectangle(box,radius=r,**kw)
def grad_pill(img,box,c1,c2):
    x0,y0,x1,y1=[int(v*S) for v in box]; w,h=x1-x0,y1-y0
    g=np.zeros((h,w,3),dtype=np.uint8)
    for i in range(w):
        f=i/max(1,w-1); g[:,i]=[lerp(c1[j],c2[j],f) for j in range(3)]
    m=Image.new('L',(w,h),0); _RealDraw(m).rounded_rectangle([0,0,w-1,h-1],radius=h//2,fill=255)
    img.paste(Image.fromarray(g),(x0,y0),m)
_shadow_cache={}
def shadow(img,box,r=16,blur=14,alpha=110,off=8):
    m=int((blur*3+4)*S)
    x0,y0=int(box[0]*S)-m,int((box[1]+off)*S)-m
    x1,y1=int(box[2]*S)+m,int((box[3]+off)*S)+m
    key=(x1-x0,y1-y0,r,blur,alpha)
    if key not in _shadow_cache:
        s=Image.new('RGBA',(x1-x0,y1-y0),(0,0,0,0)); d=_RealDraw(s)
        d.rounded_rectangle([m,m,x1-x0-m,y1-y0-m],radius=r*S,fill=(0,0,0,alpha))
        _shadow_cache[key]=s.filter(ImageFilter.GaussianBlur(blur*S))
    img.alpha_composite(_shadow_cache[key],(x0,y0))
def blurred_bg(path,dark=0.55,blur=28):
    blur=blur*S
    im=Image.open(path).convert('RGB')
    scale=max(W/im.width,H/im.height)
    im=im.resize((int(im.width*scale)+1,int(im.height*scale)+1),Image.LANCZOS)
    x=(im.width-W)//2; y=(im.height-H)//2
    im=im.crop((x,y,x+W,y+H)).filter(ImageFilter.GaussianBlur(blur))
    im=ImageEnhance.Brightness(im).enhance(dark)
    return im.convert('RGBA')

IMG=os.path.expanduser('~/workspace/drive-queue/work/chef-knife-set/extracted/chef-knife-set/B0D9B96TBX/B0D9B96TBX_img_0.jpg')
intro_bg=blurred_bg(IMG,0.42,32)

# Pre-render the card (with shadow) once on a transparent layer at dy=0,
# then composite shifted/scaled-alpha per frame (identical visual).
def render_card_layer():
    im=Image.new('RGBA',(W,H),(0,0,0,0))
    d=ImageDraw.Draw(im); cw,ch=710,300; x0=(LW-cw)//2; y0=(LH-ch)//2
    shadow(im,[x0,y0,x0+cw,y0+ch],18)
    d=ImageDraw.Draw(im)
    rr(d,[x0,y0,x0+cw,y0+ch],18,fill=(7,20,32,235),outline=(18,135,156),width=3)
    t="2027 BUYER'S GUIDE"; f=font(17); pw=d.textlength(t,font=f)+44
    grad_pill(im,[LW//2-pw/2,y0+34,LW//2+pw/2,y0+68],(28,192,210),(85,112,232))
    d=ImageDraw.Draw(im); d.text((LW//2,y0+51),t,font=f,fill='white',anchor='mm')
    d.text((LW//2,y0+128),'THE 5 BEST CHEF',font=font(46),fill=(50,228,244),anchor='mm')
    d.text((LW//2,y0+182),'KNIFE SETS 2027',font=font(46),fill=(50,228,244),anchor='mm')
    d.text((LW//2,y0+238),"Discover the best products for your lifestyle. We've",font=font(19,False),fill='white',anchor='mm')
    d.text((LW//2,y0+266),'curated the top selections just for you.',font=font(19,False),fill='white',anchor='mm')
    return im
CARD=render_card_layer()
# crop to card+shadow bbox for fast compositing
BBOX=CARD.getbbox()
CARD_CROP=CARD.crop(BBOX)
print('card bbox',BBOX,flush=True)

INTRO_DUR=10.145333333333333
TRIM=2/30  # 67ms head trim only
def frame_intro(tt):
    tt=tt+TRIM
    if tt<0.65:
        e=ease(tt/0.65); dy=75*(1-e); alpha=1  # v4: fully opaque from frame 1, no fade-in
    elif tt>INTRO_DUR-0.75:
        e=ease((tt-(INTRO_DUR-0.75))/1.05); dy=280*e; alpha=1  # v5: no fade, card exits fully below screen
    else:
        dy,alpha=0,1
    img=intro_bg.copy()
    layer=CARD_CROP
    if alpha<0.999:
        layer=layer.copy()
        layer.putalpha(layer.split()[3].point(lambda v:int(v*alpha)))
    img.alpha_composite(layer,(BBOX[0],BBOX[1]+int(round(dy*S))))
    return img

CHAN_DIR=os.path.join(BASE,'v2_chanframes')
_chan={}
def frame_chan(tt):
    i=min(int(tt*FPS),169)
    if i not in _chan:
        _chan.clear()
        _chan[i]=Image.open(os.path.join(CHAN_DIR,f'{i+1:04d}.jpg')).convert('RGBA')
    return _chan[i].copy()

TOTAL=14.0; XF=0.55  # v5: channel intro starts overlapping card exit, no empty screen
silent=os.path.join(BASE,'intro_clip_v5_silent.mp4')
proc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24',
 '-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-vf','scale=1280:720:flags=lanczos',
 '-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-preset','fast',silent],
 stdin=subprocess.PIPE)
for fi in range(int(TOTAL*FPS)):
    t=fi/FPS
    if t<INTRO_DUR-XF:
        img=frame_intro(t)
    elif t<INTRO_DUR:
        # overlap: channel intro already playing behind, opaque card exits over it
        bg=frame_chan(t-(INTRO_DUR-XF))
        # blend blurred intro bg -> channel intro quickly at overlap start
        intro_img=frame_intro(t)
        # card-only layer: re-render intro over chan bg by alpha compositing card crop
        tt=t+TRIM
        e=ease((tt-(INTRO_DUR-0.75))/1.05); dy=280*e
        img=Image.blend(intro_img,bg,ease((t-(INTRO_DUR-XF))/XF))
        img.alpha_composite(CARD_CROP,(BBOX[0],BBOX[1]+int(round(dy*S))))
    elif t<INTRO_DUR+0.35:
        # card continues exiting down over playing channel intro until fully out
        img=frame_chan(t-(INTRO_DUR-XF))
        tt=t+TRIM
        e=ease((tt-(INTRO_DUR-0.75))/1.05); dy=280*e
        img.alpha_composite(CARD_CROP,(BBOX[0],BBOX[1]+int(round(dy*S))))
    else:
        img=frame_chan(t-(INTRO_DUR-XF))
    proc.stdin.write(img.convert('RGB').tobytes())
proc.stdin.close(); proc.wait()
print('silent done',flush=True)

out=os.path.expanduser('~/workspace/your_files/intro-clip-fixed-v5-2026-12-29.mp4')
full=os.path.expanduser('~/workspace/your_files/smart-picks-new-system-full-final-2026-12-29.mp4')
# audio splice: intro audio up to overlap start, then channel-intro audio from its start
a1=os.path.join(BASE,'intro_v5_a1.wav'); a2=os.path.join(BASE,'intro_v5_a2.wav')
subprocess.run(['ffmpeg','-y','-v','error','-ss',str(TRIM),'-t',str(INTRO_DUR-XF),'-i',full,'-vn','-ar','48000','-ac','2',a1],check=True)
subprocess.run(['ffmpeg','-y','-v','error','-ss',str(INTRO_DUR),'-t',str(TOTAL-(INTRO_DUR-XF)),'-i',full,'-vn','-ar','48000','-ac','2',a2],check=True)
alist=os.path.join(BASE,'intro_v5_alist.txt')
open(alist,'w').write(f"file '{a1}'\nfile '{a2}'\n")
subprocess.run(['ffmpeg','-y','-v','error','-i',silent,'-f','concat','-safe','0','-i',alist,
 '-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','160k','-shortest',out],check=True)
print('DONE',out)
