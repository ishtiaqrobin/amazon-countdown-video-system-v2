#!/usr/bin/env python3
"""Intro+Outro 3D redesign (user 2026-12-29).
Intro card: gradient bg + 3D (wide soft shadow, vertical gradient, gloss,
thin border) like product pills; '2027 BUYER'S GUIDE' pill also 3D.
Outro card + pill same 3D style. Accent #07faf9 for borders + title text.
Locked intro timing kept: opaque frame 1, rise 75px/0.65s, exit fade+gap
original. Outputs intro/outro images + intro->channel intro + outro clip."""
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
ACCENT=(7,250,249)  # #07faf9

_RealDraw=ImageDraw.Draw
RD=_RealDraw
class SD:
    def __init__(self,im): self.d=_RealDraw(im)
    def _box(self,b): return [v*S for v in b]
    def rounded_rectangle(self,box,radius=0,**kw):
        if 'width' in kw: kw['width']=max(1,int(round(kw['width']*S)))
        self.d.rounded_rectangle(self._box(box),radius=radius*S,**kw)
    def text(self,xy,t,**kw): self.d.text((xy[0]*S,xy[1]*S),t,**kw)
    def textlength(self,t,font=None): return self.d.textlength(t,font=font)/S
ImageDraw.Draw=lambda im: SD(im)

# ---- 3D pill style, copied from build_full_final.py pill_A ----
_ws_cache={}
def wide_shadow(img,box,r):
    blur,alpha,off=15,170,14; m=int((blur*3+4)*S)
    x0,y0=int((box[0]+6)*S)-m,int((box[1]+off)*S)-m
    x1,y1=int((box[2]+6)*S)+m,int((box[3]+off)*S)+m
    cx0,cy0=max(0,x0),max(0,y0); cx1,cy1=min(img.width,x1),min(img.height,y1)
    if cx1<=cx0 or cy1<=cy0: return
    key=(x1-x0,y1-y0,r)
    if key not in _ws_cache:
        s=Image.new('RGBA',(x1-x0,y1-y0),(0,0,0,0))
        RD(s).rounded_rectangle([m,m,x1-x0-m,y1-y0-m],radius=r*S,fill=(0,0,0,alpha))
        _ws_cache[key]=s.filter(ImageFilter.GaussianBlur(blur*S))
    img.alpha_composite(_ws_cache[key].crop((cx0-x0,cy0-y0,cx1-x0,cy1-y0)),(cx0,cy0))

def vgrad(img,box,r,c_top,c_bot,alpha=255):
    x0,y0,x1,y1=[int(v*S) for v in box]; w,h=x1-x0,y1-y0
    if w<=0 or h<=0: return
    t=np.linspace(0,1,h)[:,None]
    g=np.zeros((h,w,4),dtype=np.uint8)
    for j in range(3): g[:,:,j]=(c_top[j]+(c_bot[j]-c_top[j])*t).astype(np.uint8)
    g[:,:,3]=alpha
    m=Image.new('L',(w,h),0); RD(m).rounded_rectangle([0,0,w-1,h-1],radius=r*S,fill=255)
    layer=Image.fromarray(g); layer.putalpha(m.point(lambda v:int(v*alpha/255)))
    img.alpha_composite(layer,(x0,y0))

def gloss(img,box,r,strength=34):
    x0,y0,x1,y1=[int(v*S) for v in box]; w,h=x1-x0,y1-y0
    if w<=0 or h<=0: return
    t=np.linspace(0,1,h)[:,None]
    a=(np.clip(1-t*2.2,0,1)**1.5*strength).astype(np.uint8)
    g=np.zeros((h,w,4),dtype=np.uint8); g[:,:,:3]=255; g[:,:,3]=a
    m=Image.new('L',(w,h),0); RD(m).rounded_rectangle([0,0,w-1,h-1],radius=r*S,fill=255)
    layer=Image.fromarray(g)
    la=np.array(layer)[:,:,3].astype(int)*np.array(m).astype(int)//255
    layer.putalpha(Image.fromarray(la.astype(np.uint8)))
    img.alpha_composite(layer,(x0,y0))

_pill_cache={}
def pill_A(img,box,r,c_top,c_bot,border=ACCENT,bw=1):
    w,h=round(box[2]-box[0]),round(box[3]-box[1])
    key=(w,h,r,c_top,c_bot,border,bw)
    if key not in _pill_cache:
        layer=Image.new('RGBA',((w+98)*S,(h+98)*S),(0,0,0,0))
        lb=[43,35,43+w,35+h]
        wide_shadow(layer,lb,r)
        vgrad(layer,lb,r,c_top,c_bot)
        gloss(layer,lb,r,34)
        if border:
            if bw<1:
                ov=Image.new('RGBA',layer.size,(0,0,0,0))
                SD(ov).rounded_rectangle(lb,radius=r,outline=border+(int(255*bw),),width=1)
                layer.alpha_composite(ov)
            else:
                SD(layer).rounded_rectangle(lb,radius=r,outline=border+(255,),width=bw)
        _pill_cache[key]=layer
    layer=_pill_cache[key]
    dx,dy=int(round((box[0]-43)*S)),int(round((box[1]-35)*S))
    cx0,cy0=max(0,dx),max(0,dy); cx1,cy1=min(img.width,dx+layer.width),min(img.height,dy+layer.height)
    if cx1<=cx0 or cy1<=cy0: return
    img.alpha_composite(layer.crop((cx0-dx,cy0-dy,cx1-dx,cy1-dy)),(cx0,cy0))

def blurred_bg(path,dark=0.42,blur=32):
    im=Image.open(path).convert('RGB')
    scale=max(W/im.width,H/im.height)
    im=im.resize((int(im.width*scale)+1,int(im.height*scale)+1),Image.LANCZOS)
    x=(im.width-W)//2; y=(im.height-H)//2
    im=im.crop((x,y,x+W,y+H)).filter(ImageFilter.GaussianBlur(blur*S))
    im=ImageEnhance.Brightness(im).enhance(dark)
    return im.convert('RGBA')

IMG=os.path.expanduser('~/workspace/drive-queue/work/chef-knife-set/extracted/chef-knife-set/B0D9B96TBX/B0D9B96TBX_img_0.jpg')
intro_bg=blurred_bg(IMG)

# ---------- intro card (3D) ----------
# card 710x300 r18, gradient (24,52,84)->(6,16,34), border #07faf9 1px
# pill h34 r17 top-pad 34 side-pad 22, gradient (32,205,225)->(70,100,230),
# border #07faf9 0.5px, text 17 bold white; title 46 bold #07faf9;
# subtitle 19 regular white
def render_intro_card():
    im=Image.new('RGBA',(W,H),(0,0,0,0))
    cw,ch=710,300; x0=(LW-cw)//2; y0=(LH-ch)//2
    pill_A(im,[x0,y0,x0+cw,y0+ch],18,(24,52,84),(6,16,34),border=ACCENT,bw=1)
    d=ImageDraw.Draw(im)
    t="2027 BUYER'S GUIDE"; f=font(17); pw=d.textlength(t,font=f)+44
    pill_A(im,[LW//2-pw/2,y0+34,LW//2+pw/2,y0+68],17,(32,205,225),(70,100,230),border=ACCENT,bw=0.5)
    d=ImageDraw.Draw(im); d.text((LW//2,y0+51),t,font=f,fill='white',anchor='mm')
    d.text((LW//2,y0+128),'THE 5 BEST CHEF',font=font(46),fill=ACCENT,anchor='mm')
    d.text((LW//2,y0+182),'KNIFE SETS 2027',font=font(46),fill=ACCENT,anchor='mm')
    d.text((LW//2,y0+238),"Discover the best products for your lifestyle. We've",font=font(19,False),fill='white',anchor='mm')
    d.text((LW//2,y0+266),'curated the top selections just for you.',font=font(19,False),fill='white',anchor='mm')
    print('intro pill width',round(pw,1))
    return im
CARD=render_intro_card(); BBOX=CARD.getbbox(); CARD_CROP=CARD.crop(BBOX)

INTRO_DUR=10.145333333333333; TRIM=2/30
def frame_intro(tt):
    tt=tt+TRIM
    if tt<0.65:
        e=ease(tt/0.65); dy=75*(1-e); alpha=1
    elif tt>INTRO_DUR-0.75:
        e=ease((tt-(INTRO_DUR-0.75))/0.75); dy=175*e; alpha=1-e
    else:
        dy,alpha=0,1
    img=intro_bg.copy(); layer=CARD_CROP
    if alpha<0.999:
        layer=layer.copy(); layer.putalpha(layer.split()[3].point(lambda v:int(v*alpha)))
    img.alpha_composite(layer,(BBOX[0],BBOX[1]+int(round(dy*S))))
    return img

CHAN_DIR=os.path.join(BASE,'v2_chanframes'); _chan={}
def frame_chan(tt):
    i=min(int(tt*FPS),169)
    if i not in _chan:
        _chan.clear(); _chan[i]=Image.open(os.path.join(CHAN_DIR,f'{i+1:04d}.jpg')).convert('RGBA')
    return _chan[i].copy()

# ---------- outro (3D) ----------
# bg solid teal (43,122,141); card 820x250 r18 gradient (38,48,78)->(8,12,26)
# border WHITE 2px (existing color; #07faf9 is intro-only per clarification);
# pill h34 r17 top-pad 30 side-pad 24, gradient existing blue
# (143,168,200)->(61,111,224), border white 0.5px, text 17 bold white;
# lines 33 regular white, 44px spacing
def frame_outro(tt):
    img=Image.new('RGBA',(W,H),(43,122,141,255))
    e=ease(tt/0.65); dy=60*(1-e)
    layer=Image.new('RGBA',(W,H),(0,0,0,0))
    cw,ch=820,250; x0=(LW-cw)//2; y0=(LH-ch)//2+dy
    pill_A(layer,[x0,y0,x0+cw,y0+ch],18,(38,48,78),(8,12,26),border=(255,255,255),bw=2)
    d=ImageDraw.Draw(layer)
    t='CHECK LINKS IN DESCRIPTION'; f=font(17); pw=d.textlength(t,font=f)+48
    pill_A(layer,[LW//2-pw/2,y0+30,LW//2+pw/2,y0+64],17,(143,168,200),(61,111,224),border=(255,255,255),bw=0.5)
    d=ImageDraw.Draw(layer); d.text((LW//2,y0+47),t,font=f,fill='white',anchor='mm')
    lines=['THANKS FOR WATCHING! CHECK THE','LINKS IN DESCRIPTION FOR MORE','DETAILS AND BEST PRICES.']
    for i,l in enumerate(lines): d.text((LW//2,y0+112+i*44),l,font=font(33,False),fill='white',anchor='mm')
    if e<0.999: layer.putalpha(layer.split()[3].point(lambda v:int(v*e)))
    img.alpha_composite(layer)
    return img

# ---------- stills ----------
out_dir=os.path.expanduser('~/workspace/your_files')
frame_intro(2.0).convert('RGB').resize((LW,LH),Image.LANCZOS).save(os.path.join(out_dir,'intro-3d-2026-12-29.png'))
frame_outro(2.0).convert('RGB').resize((LW,LH),Image.LANCZOS).save(os.path.join(out_dir,'outro-3d-2026-12-29.png'))
print('stills done',flush=True)

# ---------- clip: intro -> channel intro (2s) -> outro (5s) ----------
CHAN_T=2.0; OUTRO_T=5.0; TOTAL=INTRO_DUR+CHAN_T+OUTRO_T; XF=0.3
silent=os.path.join(BASE,'intro_outro_3d_silent.mp4')
proc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24',
 '-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-vf','scale=1280:720:flags=lanczos',
 '-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-preset','fast',silent],
 stdin=subprocess.PIPE)
for fi in range(int(TOTAL*FPS)):
    t=fi/FPS
    if t<INTRO_DUR:
        img=frame_intro(min(t,INTRO_DUR-1/FPS))
        if t>INTRO_DUR-XF:
            img=Image.blend(img,frame_chan(0.0),ease((t-(INTRO_DUR-XF))/XF))
    elif t<INTRO_DUR+CHAN_T:
        img=frame_chan(t-INTRO_DUR)
    else:
        img=frame_outro(t-INTRO_DUR-CHAN_T)
    proc.stdin.write(img.convert('RGB').tobytes())
proc.stdin.close(); proc.wait()
print('silent done',flush=True)

out=os.path.join(out_dir,'intro-outro-3d-clip-2026-12-29.mp4')
full=os.path.join(out_dir,'smart-picks-new-system-full-final-2026-12-29.mp4')
# audio: intro+chan from full (offset by trim), outro from full outro start 218.180
subprocess.run(['ffmpeg','-y','-v','error','-i',silent,
 '-ss',str(TRIM),'-t',str(INTRO_DUR+CHAN_T),'-i',full,
 '-ss','218.180333','-t',str(OUTRO_T),'-i',full,
 '-filter_complex','[1:a][2:a]concat=n=2:v=0:a=1[a]',
 '-map','0:v','-map','[a]','-c:v','copy','-c:a','aac','-b:a','160k','-shortest',out],check=True)
print('DONE',out)
