#!/usr/bin/env python3
"""Pill design variants A (reference 3D/glass + wide soft shadow) and
B (full glassmorphism) for new video system. Demo image + ~15s clip each."""
import os, math, subprocess, wave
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
RD=ImageDraw.Draw
# scaled draw wrapper (logical coords)
class SD:
    def __init__(self,im): self.d=RD(im)
    def _b(self,b): return [v*S for v in b]
    def rounded_rectangle(self,box,radius=0,**kw):
        if 'width' in kw: kw['width']=max(1,int(round(kw['width']*S)))
        self.d.rounded_rectangle(self._b(box),radius=radius*S,**kw)
    def ellipse(self,box,**kw):
        if 'width' in kw: kw['width']=max(1,int(round(kw['width']*S)))
        self.d.ellipse(self._b(box),**kw)
    def polygon(self,pts,**kw): self.d.polygon([(x*S,y*S) for x,y in pts],**kw)
    def line(self,pts,**kw):
        if 'width' in kw: kw['width']=max(1,int(round(kw['width']*S)))
        self.d.line([(x*S,y*S) for x,y in pts],**kw)
    def arc(self,box,a,b,**kw):
        if 'width' in kw: kw['width']=max(1,int(round(kw['width']*S)))
        self.d.arc(self._b(box),a,b,**kw)
    def text(self,xy,t,**kw): self.d.text((xy[0]*S,xy[1]*S),t,**kw)
    def textlength(self,t,font=None): return self.d.textlength(t,font=font)/S

P=dict(rank=1,name='MapleGrace 5-Pack Bamboo Organizer',cat='BEST BAMBOO',rating='4.7',count='(106)',
  features=['Built-in Slide Cutter','Magnetic Lids','No Assembly Required','Fits Snack to Gallon Bags'])
DIR=os.path.expanduser('~/workspace/ref-design/ziplock/ziplock-bag-organizer/B0H9RC8PWB')
IMGS=[os.path.join(DIR,f'B0H9RC8PWB_img_{i}.jpg') for i in [0,0,0]]
CARD_W,CARD_H=560,648; CARD_X,CARD_Y=640-CARD_W//2,360-CARD_H//2

def blurred_bg(path):
    im=Image.open(path).convert('RGB')
    sc=max(W/im.width,H/im.height)
    im=im.resize((int(im.width*sc)+1,int(im.height*sc)+1),Image.LANCZOS)
    x=(im.width-W)//2; y=(im.height-H)//2
    im=im.crop((x,y,x+W,y+H)).filter(ImageFilter.GaussianBlur(26*S))
    return ImageEnhance.Brightness(im).enhance(0.62).convert('RGBA')
bgs=[blurred_bg(i) for i in IMGS]
cards=[]
for path in IMGS:
    src=Image.new('RGB',(CARD_W*4,CARD_H*4),(255,255,255))
    im=Image.open(path).convert('RGB')
    sc=max(CARD_W*4/im.width,CARD_H*4/im.height)
    im=im.resize((int(im.width*sc)+1,int(im.height*sc)+1),Image.LANCZOS)
    src.paste(im,((CARD_W*4-im.width)//2,(CARD_H*4-im.height)//2)); cards.append(src)
SH_M=60
_sh=Image.new('RGBA',((CARD_W+2*SH_M)*S,(CARD_H+2*SH_M)*S),(0,0,0,0))
RD(_sh).rounded_rectangle([SH_M*S,(SH_M+8)*S,(SH_M+CARD_W)*S,(SH_M+8+CARD_H)*S],radius=12*S,fill=(0,0,0,110))
SHADOW_SPRITE=_sh.filter(ImageFilter.GaussianBlur(14*S))

def base(si,loc):
    b=bgs[si].copy()
    e=loc*0.65+(loc*loc*(3-2*loc))*0.35
    zoom=lerp(1.0,1.18,e) if si%2==0 else lerp(1.18,1.0,e)
    ow,oh=int(round(CARD_W*S*zoom)),int(round(CARD_H*S*zoom)); a=4.0/(S*zoom)
    im=cards[si].transform((ow,oh),Image.AFFINE,(a,0,CARD_W*2-ow/2*a,0,a,CARD_H*2-oh/2*a),Image.BICUBIC)
    sw,sh=int(round((CARD_W+2*SH_M)*S*zoom)),int(round((CARD_H+2*SH_M)*S*zoom))
    b.alpha_composite(SHADOW_SPRITE.resize((sw,sh),Image.BICUBIC),((W-sw)//2,(H-sh)//2))
    b.paste(im,((W-ow)//2,(H-oh)//2)); return b

# ---------- pill painters ----------
def wide_shadow(img,box,r):
    """Light, wide, soft shadow (reference style)."""
    blur,alpha,off=15,170,14; m=int((blur*3+4)*S)
    x0,y0=int((box[0]+6)*S)-m,int((box[1]+off)*S)-m
    x1,y1=int((box[2]+6)*S)+m,int((box[3]+off)*S)+m
    # clip to canvas
    cx0,cy0=max(0,x0),max(0,y0); cx1,cy1=min(W,x1),min(H,y1)
    if cx1<=cx0 or cy1<=cy0: return
    s=Image.new('RGBA',(x1-x0,y1-y0),(0,0,0,0))
    RD(s).rounded_rectangle([m,m,x1-x0-m,y1-y0-m],radius=r*S,fill=(0,0,0,alpha))
    s=s.filter(ImageFilter.GaussianBlur(blur*S))
    img.alpha_composite(s.crop((cx0-x0,cy0-y0,cx1-x0,cy1-y0)),(cx0,cy0))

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

def gloss(img,box,r,strength=70):
    """Top highlight band + bright top edge = subtle 3D/glass feel."""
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
    pass  # no white top bar/edge line (user feedback 2026-12-29)

def pill_A(img,box,r,c_top,c_bot,border=(255,255,255),bw=1):
    wide_shadow(img,box,r)
    vgrad(img,box,r,c_top,c_bot,alpha=217)  # 85% opacity pill bg
    gloss(img,box,r,26)
    if border:
        if bw<1:  # sub-pixel border: 1 logical px outline at bw alpha
            ov=Image.new('RGBA',img.size,(0,0,0,0))
            SD(ov).rounded_rectangle(box,radius=r,outline=border+(int(255*bw),),width=1)
            img.alpha_composite(ov)
        else:
            SD(img).rounded_rectangle(box,radius=r,outline=border+(255,),width=bw)

def pill_B(img,box,r,blurred,tint=(18,24,44),tint_alpha=118):
    """Full glassmorphism: frosted translucent, bright edge, soft shadow."""
    wide_shadow(img,box,r)
    x0,y0,x1,y1=[int(v*S) for v in box]
    cx0,cy0=max(0,x0),max(0,y0); cx1,cy1=min(W,x1),min(H,y1)
    if cx1<=cx0 or cy1<=cy0: return
    crop=blurred.crop((cx0,cy0,cx1,cy1)).convert('RGBA')
    crop=ImageEnhance.Brightness(crop).enhance(1.12)
    overlay=Image.new('RGBA',crop.size,tint+(tint_alpha,))
    crop.alpha_composite(overlay)
    # diagonal sheen
    w,h=crop.size
    yy,xx=np.mgrid[0:h,0:w]
    sheen=(np.clip(1-(xx/w*0.6+yy/h*0.9),0,1)**2*46).astype(np.uint8)
    sh=np.zeros((h,w,4),dtype=np.uint8); sh[:,:,:3]=255; sh[:,:,3]=sheen
    crop.alpha_composite(Image.fromarray(sh))
    m=Image.new('L',(w,h),0)
    RD(m).rounded_rectangle([cx0-x0,cy0-y0,cx1-x0-1,cy1-y0-1],radius=r*S,fill=255)
    crop.putalpha(m)
    img.alpha_composite(crop,(cx0,cy0))
    d=SD(img)
    d.rounded_rectangle(box,radius=r,outline=(255,255,255,215),width=2)
    inset=min(r,14)
    d.line([(box[0]+inset,box[1]+2.5),(box[2]-inset,box[1]+2.5)],fill=(255,255,255,220),width=1.5)

def star(d,cx,cy,r,fill):
    pts=[]
    for i in range(10):
        ang=-math.pi/2+i*math.pi/5; rad=r if i%2==0 else r*0.45
        pts.append((cx+rad*math.cos(ang),cy+rad*math.sin(ang)))
    d.polygon(pts,fill=fill)
def stars(d,x,y,r,rating):
    full=int(float(rating))
    for i in range(5): star(d,x+i*(r*2.25),y,r,(255,194,28) if i<full else (160,170,185))
ICON_COLORS=[(18,183,106),(28,143,224),(255,138,30),(139,47,247)]
def draw_icon(d,kind,cx,cy):
    if kind==0: d.line([(cx-8,cy),(cx-2,cy+7),(cx+9,cy-8)],fill='white',width=4)
    elif kind==1: d.polygon([(cx+3,cy-12),(cx-8,cy+2),(cx-1,cy+2),(cx-3,cy+12),(cx+8,cy-2),(cx+1,cy-2)],fill='white')
    elif kind==2: star(d,cx,cy,11,'white')
    else: d.polygon([(cx,cy-12),(cx+10,cy-7),(cx+10,cy+3),(cx,cy+13),(cx-10,cy+3),(cx-10,cy-7)],fill='white')

# --- Lucide bell / bell-ring (user-supplied SVG paths, viewBox 0 0 24 24) ---
import re
LUCIDE_BELL=["M10.268 21a2 2 0 0 0 3.464 0",
 "M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326"]
LUCIDE_BELL_RING=["M10.268 21a2 2 0 0 0 3.464 0",
 "M22 8c0-2.3-.8-4.3-2-6",
 "M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326",
 "M4 2C2.8 3.7 2 5.7 2 8"]

def _arc_pts(p0,rx,ry,phi,laf,sf,p1,n=48):
    # SVG endpoint -> center arc conversion (phi=0 in these paths)
    x1,y1=p0; x2,y2=p1
    dx,dy=(x1-x2)/2,(y1-y2)/2
    lam=(dx/rx)**2+(dy/ry)**2
    if lam>1: rx*=math.sqrt(lam); ry*=math.sqrt(lam)
    num=rx*rx*ry*ry-rx*rx*dy*dy-ry*ry*dx*dx
    den=rx*rx*dy*dy+ry*ry*dx*dx
    co=math.sqrt(max(0,num/den)) if den else 0
    if laf==sf: co=-co
    cx=co*rx*dy/ry+(x1+x2)/2; cy=-co*ry*dx/rx+(y1+y2)/2
    def ang(ux,uy,vx,vy):
        a=math.acos(max(-1,min(1,(ux*vx+uy*vy)/math.hypot(ux,uy)/math.hypot(vx,vy))))
        return -a if ux*vy-uy*vx<0 else a
    t1=ang(1,0,(x1-cx)/rx,(y1-cy)/ry)
    dt=ang((x1-cx)/rx,(y1-cy)/ry,(x2-cx)/rx,(y2-cy)/ry)
    if not sf and dt>0: dt-=2*math.pi
    if sf and dt<0: dt+=2*math.pi
    return [(cx+rx*math.cos(t1+dt*i/n),cy+ry*math.sin(t1+dt*i/n)) for i in range(n+1)]

def _cubic(p0,p1,p2,p3,n=40):
    return [tuple((1-t)**3*p0[k]+3*(1-t)**2*t*p1[k]+3*(1-t)*t*t*p2[k]+t**3*p3[k] for k in (0,1))
            for t in [i/n for i in range(n+1)]]

def _parse_path(dstr):
    toks=re.findall(r'[MmAaCcHh]|-?\d*\.?\d+(?:e-?\d+)?',dstr)
    i=0; cmd=None; cur=(0,0); pts=[]
    def num():
        nonlocal i; v=float(toks[i]); i+=1; return v
    while i<len(toks):
        if re.match(r'[A-Za-z]',toks[i]): cmd=toks[i]; i+=1
        if cmd=='M': cur=(num(),num()); pts=[cur]; cmd='L'
        elif cmd=='h': cur=(cur[0]+num(),cur[1]); pts.append(cur)
        elif cmd in ('a','A'):
            rx,ry,phi,laf,sf=num(),num(),num(),int(num()),int(num())
            x,y=num(),num(); end=(cur[0]+x,cur[1]+y) if cmd=='a' else (x,y)
            pts+=_arc_pts(cur,rx,ry,phi,laf,sf,end)[1:]; cur=end
        elif cmd in ('c','C'):
            vals=[num() for _ in range(6)]
            if cmd=='c': p1=(cur[0]+vals[0],cur[1]+vals[1]); p2=(cur[0]+vals[2],cur[1]+vals[3]); end=(cur[0]+vals[4],cur[1]+vals[5])
            else: p1=(vals[0],vals[1]); p2=(vals[2],vals[3]); end=(vals[4],vals[5])
            pts+=_cubic(cur,p1,p2,end)[1:]; cur=end
        else: raise ValueError('unsupported '+str(cmd))
    return pts

def draw_bell(img,cx,cy,color,arcs=False,size=30.0):
    """Lucide bell (arcs=False, white) / bell-ring (arcs=True, gold), stroke only."""
    paths=LUCIDE_BELL_RING if arcs else LUCIDE_BELL
    k=size/24.0; ox,oy=cx-size/2,cy-size/2
    d=RD(img); wdt=max(1,int(round(2*k*S)))
    for dstr in paths:
        pts=[((ox+x*k)*S,(oy+y*k)*S) for x,y in _parse_path(dstr)]
        d.line(pts,fill=color+(255,),width=wdt,joint='curve')
        for px,py in (pts[0],pts[-1]):  # round caps
            r=wdt/2; d.ellipse([px-r,py-r,px+r,py+r],fill=color+(255,))

def slide_x(final,w,start,tt,dur=0.45):
    return None if tt<start else lerp(-w-40,final,ease((tt-start)/dur))
def slide_r(final,w,start,tt,dur=0.45):
    return None if tt<start else lerp(LW+40,final,ease((tt-start)/dur))

SEG=15.0; SLOT=SEG/3
PILL_T=[1.5,3.0,4.5,6.0]; CTA_T=3.6; SUB_T=9.5; ACT_T=12.4; EXIT_T=14.0

def frame(tt,style):
    si=min(2,int(tt/SLOT)); loc=(tt-si*SLOT)/SLOT
    img=base(si,min(loc,1.0))
    # crossfade switch
    for k in range(2):
        bnd=(k+1)*SLOT
        if bnd-0.35<=tt<bnd+0.35:
            img=Image.blend(base(k,1.0),base(k+1,0.0),ease((tt-(bnd-0.35))/0.7)); break
    blurred=img.filter(ImageFilter.GaussianBlur(14*S)) if style=='B' else None
    def ex(delay): return ease((tt-(EXIT_T+delay))/0.5)
    def paint(box,r,a_top,a_bot,tint=(18,24,44),tint_alpha=118,border=(255,255,255),bw=1):
        if style=='A': pill_A(img,box,r,a_top,a_bot,border,bw)
        else: pill_B(img,box,r,blurred,tint,tint_alpha)
    d=SD(img)
    # rank pill (purple)
    x=slide_x(40,112,0.15,tt)
    if x is not None:
        x-=300*ex(0.0); box=[x,40,x+112,92]
        paint(box,26,(139,47,247),(76,10,168),tint=(94,20,201),tint_alpha=150)
        d=SD(img); star(d,x+30,66,11,(255,211,77))
        d.text((x+72,66),f"#{P['rank']}",font=font(30),fill='white',anchor='mm')
    # category + rating (restored, pill final v10)
    x=slide_x(168,520,0.3,tt)
    if x is not None:
        x-=800*ex(0.05); cf=font(19); cw=d.textlength(P['cat'],font=cf)+36
        pw=6+cw+26+125+d.textlength(f"{P['rating']} {P['count']}",font=font(20))+26
        paint([x,40,x+pw,92],26,(38,48,78),(8,12,26),bw=0.5)
        paint([x+6,46,x+6+cw,86],20,(255,190,60),(240,110,0),tint=(255,122,0),tint_alpha=165,border=None)
        d=SD(img); d.text((x+6+cw/2,66),P['cat'],font=cf,fill='white',anchor='mm')
        sx=x+6+cw+26; stars(d,sx,66,11,P['rating'])
        d.text((sx+125,66),P['rating'],font=font(20),fill=(255,205,60),anchor='lm')
        d.text((sx+125+d.textlength(P['rating']+' ',font=font(20)),66),P['count'],font=font(20),fill=(160,170,185),anchor='lm')
    # channel pill -> subscribe
    if tt<SUB_T+0.45:
        x=slide_r(965,275,0.35,tt)
        if tt>=SUB_T: x=lerp(965,LW+40,ease((tt-SUB_T)/0.45))
        if x is not None:
            paint([x,40,x+275,96],28,(42,36,96),(12,8,42),bw=0.5)  # channel: white 0.5px
            d=SD(img); d.ellipse([x+8,48,x+48,88],fill=(22,99,217))  # 40x40 circle, 8px pad
            if style=='A': gloss(img,[x+8,48,x+48,88],20,80)
            d=SD(img); d.polygon([(x+24,58),(x+24,78),(x+40,68)],fill='white')
            d.text((x+60,68),'SMART PICKS',font=font(27),fill='white',anchor='lm')
    if tt>=SUB_T+0.5:
        st=tt-(SUB_T+0.5); x=lerp(LW+40,949,ease(st/0.45))+460*ex(0.1)  # width 291 (-3 more), right edge aligned
        if tt<ACT_T:
            paint([x,40,x+291,96],28,(255,84,64),(190,8,0),tint=(214,15,6),tint_alpha=170)
            d=SD(img); d.rounded_rectangle([x+15,56,x+49,80],radius=7,fill='white')  # smaller YT icon 34x24
            d.polygon([(x+28.5,61.5),(x+28.5,74.5),(x+39.5,68)],fill=(214,15,6))
            d.text((x+62,68),'SUBSCRIBE',font=font(27),fill='white',anchor='lm')
            d.ellipse([x+243,48,x+283,88],fill=(38,74,72))  # 40x40 dark circle, 8px pad
            draw_bell(img,x+263,68,(255,255,255))
        else:
            paint([x,40,x+291,96],28,(38,48,78),(8,12,26),border=(14,200,175))
            d=SD(img); d.ellipse([x+8,48,x+48,88],fill=(18,183,106))  # 40x40, 8px pad
            d.line([(x+19,68),(x+26,75),(x+39,60)],fill='white',width=4)
            d.text((x+58,68),'SUBSCRIBED',font=font(26),fill='white',anchor='lm')
            d.ellipse([x+243,48,x+283,88],fill=(38,74,72))  # 40x40 bg circle restored, 8px pad
            draw_bell(img,x+263,68,(255,196,0),arcs=True,size=26.0)  # gold bell-ring, slightly smaller inside circle
    # feature pills
    for i,(feat,pt) in enumerate(zip(P['features'],PILL_T)):
        f=font(21); w=int(d.textlength(feat,font=f))+92; x=slide_x(40,w,pt,tt)
        if x is None: continue
        x-=(w+110)*ex(0.05*i); y=140+i*66; col=ICON_COLORS[i]
        paint([x,y,x+w,y+54],14,(38,48,78),(8,12,26),border=tuple(int(c*0.9) for c in col),bw=0.5)  # feature: colored 0.5px
        d=SD(img); d.rounded_rectangle([x+3.5,y+9,x+9.5,y+45],radius=3,fill=col)  # FINAL A8 feature bar
        d.ellipse([x+16,y+9,x+52,y+45],fill=col)
        if style=='A': gloss(img,[x+16,y+9,x+52,y+45],18,90)
        d=SD(img); draw_icon(d,i,x+34,y+27)
        d.text((x+64,y+27),feat,font=f,fill='white',anchor='lm')
    # name bar
    f=font(29); w=int(d.textlength(P['name'],font=f))+56; x=slide_x(40,w,0.6,tt)
    if x is not None:
        x-=(w+110)*ex(0.08); y=576
        paint([x,y,x+w,y+58],14,(38,48,78),(8,12,26),bw=0.5)  # title: white 0.5px
        d=SD(img); d.rounded_rectangle([x+11,y+11,x+17,y+47],radius=3,fill=(28,155,214))  # FINAL A9 title bar
        d.text((x+29.5,y+29),P['name'],font=f,fill='white',anchor='lm')
    # CTA
    if tt>=CTA_T:
        e=ease((tt-CTA_T)/0.55); y=lerp(LH+20,644,e)+180*ex(0.14)
        t_="Check Description Links for Today's Best Deal & Price"; f=font(20)
        w=int(d.textlength(t_,font=f))+110; x=40
        paint([x,y,x+w,y+46],23,(255,190,60),(240,110,0),tint=(255,122,0),tint_alpha=170,bw=0.5)  # CTA: white 0.5px
        d=SD(img)
        d.polygon([(x+24,y+18),(x+38,y+18),(x+40,y+34),(x+22,y+34)],fill='white')
        d.arc([x+26.5,y+10.5,x+35.5,y+19.5],180,360,fill='white',width=2.5)
        d.text((x+52,y+23),t_,font=f,fill='white',anchor='lm')
        ax=x+w-23; d.ellipse([ax-16,y+7,ax+16,y+39],outline='white',width=3,fill=(242,140,40))  # lighter orange fill, right padding 7 = top/bottom 7
        d.line([(ax-8,y+23),(ax+7,y+23)],fill='white',width=4)
        d.line([(ax+1,y+15),(ax+9,y+23),(ax+1,y+31)],fill='white',width=4)
    return img

SR=24000
def make_audio(path):
    mix=np.zeros(int(SEG*SR)+SR,dtype=np.float32)
    def pop():
        n=int(0.14*SR); t=np.arange(n)/SR
        return (np.sin(2*np.pi*(620+500*t/0.14)*t)*np.exp(-t*28)*0.16).astype(np.float32)
    def ding():
        n=int(0.9*SR); t=np.arange(n)/SR
        return ((np.sin(2*np.pi*1568*t)*0.5+np.sin(2*np.pi*2093*t)*0.3+np.sin(2*np.pi*2637*t)*0.18)*np.exp(-t*5)*0.35).astype(np.float32)
    for pt in PILL_T:
        a=pop(); s=int(pt*SR); mix[s:s+len(a)]+=a
    a=ding(); s=int(ACT_T*SR); mix[s:s+len(a)]+=a
    with wave.open(path,'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(mix,-1,1)*32767).astype(np.int16).tobytes())


OUT=os.path.expanduser('~/workspace/your_files')
import subprocess
ff=subprocess.Popen(['ffmpeg','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','24',
 '-i','-','-c:v','libx264','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',
 os.path.join(OUT,'transparent-pills-clip.mp4')],stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
for i in range(192):
    tt=0.5+i/24
    fr=frame(tt,'A').convert('RGB').resize((1280,720),Image.LANCZOS)
    ff.stdin.write(fr.tobytes())
    if i%48==0: print(i,flush=True)
ff.stdin.close(); ff.wait(); print('clip done',ff.returncode,flush=True)
