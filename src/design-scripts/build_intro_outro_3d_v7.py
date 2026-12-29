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
def pill_A(img,box,r,c_top,c_bot,border=ACCENT,bw=1,shadow=True):
    w,h=round(box[2]-box[0]),round(box[3]-box[1])
    key=(w,h,r,c_top,c_bot,border,bw,shadow)
    if key not in _pill_cache:
        layer=Image.new('RGBA',((w+98)*S,(h+98)*S),(0,0,0,0))
        lb=[43,35,43+w,35+h]
        if shadow: wide_shadow(layer,lb,r)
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
    cw,ch=800,300; x0=(LW-cw)//2; y0=(LH-ch)//2
    pill_A(im,[x0,y0,x0+cw,y0+ch],24,(24,52,84),(6,16,34),border=ACCENT,bw=1)
    d=ImageDraw.Draw(im)
    t="2027 BUYER'S GUIDE"; f=font(17); pw=222
    pill_A(im,[LW//2-pw/2,y0+30,LW//2+pw/2,y0+64],17,(32,205,225),(70,100,230),border=ACCENT,bw=0.5,shadow=False)
    d=ImageDraw.Draw(im); d.text((LW//2,y0+47),t,font=f,fill='white',anchor='mm')
    d.text((LW//2,y0+122),'THE 5 BEST CHEF',font=font(46),fill=ACCENT,anchor='mm')
    d.text((LW//2,y0+176),'KNIFE SETS 2027',font=font(46),fill=ACCENT,anchor='mm')
    d.text((LW//2,y0+230),"Discover the best products for your lifestyle. We've",font=font(20,False),fill='white',anchor='mm')
    d.text((LW//2,y0+258),'curated the top selections just for you.',font=font(20,False),fill='white',anchor='mm')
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
# Outro bg layers (user 2026-12-29): #1 product image blurred + lightened
# (opacity 100%) underneath, solid #2A7588 overlay at 75% opacity on top,
# so product light tint shows through ~25% -> gradient-like, not flat solid.
TEAL_OPACITY=0.80
def outro_bg():
    im=Image.open(IMG).convert('RGB')
    scale=max(W/im.width,H/im.height)
    im=im.resize((int(im.width*scale)+1,int(im.height*scale)+1),Image.LANCZOS)
    x=(im.width-W)//2; y=(im.height-H)//2
    im=im.crop((x,y,x+W,y+H)).filter(ImageFilter.GaussianBlur(48*S))
    im=ImageEnhance.Brightness(im).enhance(1.15)
    im=ImageEnhance.Color(im).enhance(0.85)
    base=im.convert('RGBA')  # product tint layer, opacity 100%
    overlay=Image.new('RGBA',(W,H),(42,117,136,int(255*TEAL_OPACITY)))
    base.alpha_composite(overlay)
    return base
OUTRO_BG=outro_bg()
def frame_outro(tt):
    img=OUTRO_BG.copy()
    e=ease(tt/0.65); dy=60*(1-e)
    layer=Image.new('RGBA',(W,H),(0,0,0,0))
    cw,ch=800,250; x0=(LW-cw)//2; y0=(LH-ch)//2+dy
    pill_A(layer,[x0,y0,x0+cw,y0+ch],24,(38,48,78),(8,12,26),border=(255,255,255),bw=1)
    d=ImageDraw.Draw(layer)
    t='CHECK LINKS IN DESCRIPTION'; f=font(17); pw=304
    pill_A(layer,[LW//2-pw/2,y0+30,LW//2+pw/2,y0+64],17,(143,168,200),(61,111,224),border=(255,255,255),bw=0.5,shadow=False)
    d=ImageDraw.Draw(layer); d.text((LW//2,y0+47),t,font=f,fill='white',anchor='mm')
    lines=['THANKS FOR WATCHING! CHECK THE','LINKS IN DESCRIPTION FOR MORE','DETAILS AND BEST PRICES.']
    for i,l in enumerate(lines): d.text((LW//2,y0+112+i*44),l,font=font(33,False),fill='white',anchor='mm')
    if e<0.999: layer.putalpha(layer.split()[3].point(lambda v:int(v*e)))
    img.alpha_composite(layer)
    return img


out_dir=os.path.expanduser('~/workspace/your_files')
intro=frame_intro(2.0).convert('RGB').resize((LW,LH),Image.LANCZOS)
outro=frame_outro(2.0).convert('RGB').resize((LW,LH),Image.LANCZOS)
intro.save(os.path.join(out_dir,'intro-3d-v7.png'))
outro.save(os.path.join(out_dir,'outro-3d-v7.png'))

# ---- Figma-style annotations ----
from PIL import ImageFont as IF
AF=IF.truetype(FB,15); AFS=IF.truetype(FR,13)
RED=(255,45,120); CY=(0,230,230); YL=(255,210,0)
def label(d,x,y,text,color=RED,anchor='lm'):
    bb=d.textbbox((x,y),text,font=AF,anchor=anchor)
    d.rounded_rectangle([bb[0]-6,bb[1]-3,bb[2]+6,bb[3]+3],radius=4,fill=(10,10,18),outline=color,width=1)
    d.text((x,y),text,font=AF,fill='white',anchor=anchor)
def hdim(d,x1,x2,y,text,color=RED,ly=None):
    d.line([(x1,y),(x2,y)],fill=color,width=2)
    for x in (x1,x2): d.line([(x,y-6),(x,y+6)],fill=color,width=2)
    label(d,(x1+x2)/2,ly if ly is not None else y-14,text,color,'mm')
def vdim(d,x,y1,y2,text,color=RED,lx=None,anchor='rm'):
    d.line([(x,y1),(x,y2)],fill=color,width=2)
    for y in (y1,y2): d.line([(x-6,y),(x+6,y)],fill=color,width=2)
    label(d,lx if lx is not None else x-10,(y1+y2)/2,text,color,anchor)
def leader(d,x1,y1,x2,y2,text,color=YL,anchor='lm'):
    d.line([(x1,y1),(x2,y2)],fill=color,width=2); d.ellipse([x1-4,y1-4,x1+4,y1+4],fill=color)
    label(d,x2,y2,text,color,anchor)

# INTRO card 240,210 800x300; pill 529,240 222x34; title centers 332/386 (54)
# subtitle centers 440/468 (20px, 28 spacing); pill bottom 274 -> title top 315 = 41 (was 47, -6)
im=intro.copy(); d=RD(im)
hdim(d,240,1040,185,'800')
vdim(d,205,210,510,'300')
vdim(d,505,210,240,'30',CY)
hdim(d,529,751,225,'222',CY,ly=225)
vdim(d,775,240,274,'34',CY,lx=785,anchor='lm')
leader(d,529,257,430,257,'pad 24',CY,'rm')
leader(d,241,225,120,120,'radius 24',YL,'mm')
leader(d,1035,360,1150,300,'border 1px #07faf9',YL,'mm')
leader(d,745,250,1150,390,'pill r17 \u00b7 border 0.5px',CY,'mm')
leader(d,640,257,1150,440,'pill text 17 bold \u00b7 no shadow',CY,'mm')
for yy in (332,386,440,468):
    d.line([(930,yy),(1010,yy)],fill=RED,width=1)
vdim(d,995,332,386,'54',RED,lx=1005,anchor='lm')
vdim(d,995,440,468,'28',RED,lx=1005,anchor='lm')
leader(d,760,332,150,560,'title 46 bold #07faf9',YL,'mm')
leader(d,760,454,150,620,'subtitle 20',YL,'mm')
vdim(d,300,274,315,'41 (-6)',RED,lx=290)
vdim(d,300,468,510,'42',RED,lx=290)
label(d,640,545,'gradient #183454 \u2192 #061022 \u00b7 pill #20cde1 \u2192 #4664e6',YL,'mm')
im.save(os.path.join(out_dir,'intro-3d-v7-annotated.png'))

# OUTRO card 240,235 800x250; pill 488,265 304x34; lines 347,391,435
im=outro.copy(); d=RD(im)
hdim(d,240,1040,210,'800')
vdim(d,205,235,485,'250')
vdim(d,462,235,265,'30',CY)
hdim(d,488,792,250,'304',CY,ly=250)
vdim(d,816,265,299,'34',CY,lx=826,anchor='lm')
leader(d,488,282,390,282,'pad 24',CY,'rm')
leader(d,241,250,110,120,'radius 24',YL,'mm')
leader(d,1035,360,1150,300,'border white 1px',YL,'mm')
leader(d,786,275,1150,390,'pill r17 · border 0.5px',CY,'mm')
leader(d,640,282,1150,440,'pill text 17 · no shadow',CY,'mm')
for yy in (347,391,435): d.line([(930,yy),(1010,yy)],fill=RED,width=1)
vdim(d,995,347,391,'44',RED,lx=1005,anchor='lm')
vdim(d,995,391,435,'44',RED,lx=1005,anchor='lm')
leader(d,800,391,150,580,'text 33 · 3 lines',YL,'mm')
vdim(d,260,299,347,'48',RED,lx=250)
vdim(d,260,435,485,'50',RED,lx=250)
label(d,640,525,'card gradient #26304e → #080c1a',YL,'mm')
label(d,640,560,'BG layer 1: #1 product image blurred+light tint · opacity 100%',CY,'mm')
label(d,640,595,'BG layer 2: solid #2A7588 overlay · opacity 80% (product shows ~20%)',CY,'mm')
leader(d,90,90,300,90,'bg: product tint + teal 80%',CY,'lm')
im.save(os.path.join(out_dir,'outro-3d-v7-annotated.png'))
print('DONE v7 outro bg layers: product 100%, teal overlay 80%')
