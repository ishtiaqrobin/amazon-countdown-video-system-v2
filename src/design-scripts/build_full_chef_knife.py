#!/usr/bin/env python3
import os, math, subprocess, json, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W,H,FPS=2560,1440,30
S=2  # supersample factor; logical space stays 1280x720
LW,LH=1280,720
BASE=os.path.expanduser('~/workspace/ref-design/demo')
os.makedirs(BASE,exist_ok=True)
FB=os.path.expanduser('~/workspace/ref-design/demo/fonts/extras/ttf/Inter-Bold.ttf')
FR=os.path.expanduser('~/workspace/ref-design/demo/fonts/extras/ttf/Inter-Regular.ttf')
def font(s,b=True): return ImageFont.truetype(FB if b else FR,int(s*S))
def tw(d,t,f): return d.textlength(t,font=f)
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
def lerp(a,b,x): return a+(b-a)*x


# --- scaled ImageDraw: accepts logical 1280x720 coords, draws at 2x ---
_RealDraw=ImageDraw.Draw
class SD:
    def __init__(self,im): self.d=_RealDraw(im)
    def _box(self,b): return [v*S for v in b]
    def _pts(self,pts): return [(x*S,y*S) for x,y in pts]
    def rounded_rectangle(self,box,radius=0,**kw):
        if 'width' in kw: kw['width']=max(1,int(round(kw['width']*S)))
        self.d.rounded_rectangle(self._box(box),radius=radius*S,**kw)
    def rectangle(self,box,**kw):
        if 'width' in kw: kw['width']=max(1,int(round(kw['width']*S)))
        self.d.rectangle(self._box(box),**kw)
    def ellipse(self,box,**kw):
        if 'width' in kw: kw['width']=max(1,int(round(kw['width']*S)))
        self.d.ellipse(self._box(box),**kw)
    def polygon(self,pts,**kw): self.d.polygon(self._pts(pts),**kw)
    def line(self,pts,**kw):
        if 'width' in kw: kw['width']=max(1,int(round(kw['width']*S)))
        self.d.line(self._pts(pts),**kw)
    def arc(self,box,start,end,**kw):
        if 'width' in kw: kw['width']=max(1,int(round(kw['width']*S)))
        self.d.arc(self._box(box),start,end,**kw)
    def text(self,xy,t,**kw):
        if 'stroke_width' in kw: kw['stroke_width']=int(round(kw['stroke_width']*S))
        self.d.text((xy[0]*S,xy[1]*S),t,**kw)
    def textlength(self,t,font=None): return self.d.textlength(t,font=font)/S
ImageDraw.Draw=lambda im: SD(im)

PRODUCTS=[
 dict(rank=5,name='Wüsthof Classic 2-Piece Knife Set',cat='BEST PREMIUM PICK',rating=None,count='',
   dir='~/workspace/drive-queue/work/chef-knife-set/extracted/chef-knife-set/B0B6QBT4FH',prefix='B0B6QBT4FH',
   features=['6-Inch Hollow Edge Chef Knife','3.5-Inch Paring Knife','Precision Forged, 58 HRC','Full Tang, Triple Riveted'],
   lines=['Number 5. Voost-hof Classic 2-Piece Knife Set. Tired of dull blades that crush instead of slice?',
   'This German-made pair covers the two knives most cooks reach for daily: a 6-inch hollow edge chef knife and a 3.5-inch paring knife.',
   'Each blade is precision forged from a single block of high carbon stainless steel, tempered to 58 on the Rockwell scale.',
   'The hollow edge helps food release from the blade, so cheese, potatoes, and cured meats slice cleanly.',
   'Full tang construction with triple-riveted handles keeps the balance steady in hand.',
   'If you want fewer, better knives instead of a crowded block, this is the premium starting point.']),
 dict(rank=4,name='DRGSKL 6-Piece Knife Set with Bag',cat='BEST JAPANESE STYLE',rating=None,count='',
   dir='~/workspace/drive-queue/work/chef-knife-set/extracted/chef-knife-set/B0F3X91HKM',prefix='B0F3X91HKM',
   features=['6-Piece Japanese Set','ATS-34 Steel Blades','Walnut Wood Handles','Carry Bag Included'],
   lines=['Number 4. D R G S K L 6-Piece Knife Set with Bag. Want Japanese precision without a full block on the counter?',
   'The set covers the core kitchen tasks with six pieces, including chef, santoku, and utility profiles.',
   'Blades are forged from ATS-34 steel, a grade known for holding a keen edge through heavy prep.',
   'A dual-tech black shield coating adds a dark, protective finish across each blade.',
   'Hand-polished walnut handles are shaped for comfort and control during long cutting sessions.',
   'It arrives in gift-ready packaging with a carry bag, so storage and transport stay simple.']),
 dict(rank=3,name='Brewin Professional 3-Piece Knife Set',cat='BEST COMPACT SET',rating=None,count='',
   dir='~/workspace/drive-queue/work/chef-knife-set/extracted/chef-knife-set/B09YQXJDX5',prefix='B09YQXJDX5',
   features=['Chef, Santoku and Utility','56+ Rockwell Hardness','German 1.4116 Steel','Full Tang ABS Handles'],
   lines=['Number 3. Brewin Professional 3-Piece Knife Set. Tired of bulky blocks full of knives you never touch?',
   'Three essentials do the work: a chef knife, a santoku, and a utility knife for everyday prep.',
   'Edges are hand-finished to 56-plus Rockwell hardness, so they stay sharp through daily use.',
   'The blades use high-carbon 1.4116 German stainless steel for rust and stain resistance.',
   'Triple-riveted ABS handles with a full tang give balanced, confident control.',
   'For small kitchens and focused cooks, this compact trio covers nearly every cutting job.']),
 dict(rank=2,name='Brewin Chefilosophi 5-Piece Knife Set',cat='MOST ELEGANT DESIGN',rating=None,count='',
   dir='~/workspace/drive-queue/work/chef-knife-set/extracted/chef-knife-set/B09YQY517H',prefix='B09YQY517H',
   features=['5-Piece Complete Set','Red Pakkawood Handles','56+ Rockwell Hardness','Balanced Ergonomic Grip'],
   lines=['Number 2. Brewin Chefilosophi 5-Piece Knife Set. Want a set that looks as good as it cuts?',
   'Five knives cover the full range of kitchen prep, from heavy chopping to fine detail work.',
   'The stainless blades score 56-plus on the Rockwell scale for durable, lasting sharpness.',
   'Elegant red pakkawood handles give the set a premium look on any counter.',
   'Each knife is balanced for an ergonomic grip that stays comfortable through long sessions.',
   'It is the pick for cooks who want professional performance with real design character.']),
 dict(rank=1,name='Astercook 13-Piece Knife Set',cat='BEST OVERALL',rating=None,count='',
   dir='~/workspace/drive-queue/work/chef-knife-set/extracted/chef-knife-set/B0D9B96TBX',prefix='B0D9B96TBX',
   features=['13 Pieces with Blade Guards','Anti-Rust Coating','Dishwasher Safe','Lifetime Warranty'],
   lines=['Number 1. Astercook 13-Piece Knife Set. Tired of hunting for the right knife for every job?',
   'Thirteen pieces cover everything: chef, slicing, santoku, bread, utility, and paring knives, plus kitchen shears and six blade guards.',
   'A healthy anti-rust coating protects the high carbon stainless blades from oxidation.',
   'The non-stick finish keeps blades clean, and the set is dishwasher safe for easy cleanup.',
   'Individual blade guards make storage safe and compact, at home or in an RV.',
   'Complete, protected, and backed by a lifetime warranty, it earns our top spot for 2027.']),
]
CLIP_WIN={5:(2,14),4:(1,20),3:(18,30),2:(12,36),1:(3,18)}
for p in PRODUCTS:
    p['clip']=os.path.join(os.path.expanduser(p['dir']),p['prefix']+'_video.mp4')
    d=os.path.expanduser(p['dir'])
    p['imgs']=[os.path.join(d,f"{p['prefix']}_img_{i}.jpg") for i in (0,1,2)]

# ---------- TTS ----------
from kokoro_onnx import Kokoro
md=os.path.expanduser('~/workspace/kokoro-models')
kok=Kokoro(os.path.join(md,'kokoro-v1.0.onnx'),os.path.join(md,'voices-v1.0.bin'))
SR=24000
def tts(text):
    s,sr=kok.create(text,voice='af_heart',speed=1.0,lang='en-us')
    return np.asarray(s,dtype=np.float32)
def save_wav(path,a,sr=SR):
    a=np.clip(a,-1,1)
    with wave.open(path,'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr)
        w.writeframes((a*32767).astype(np.int16).tobytes())

intro_voice=tts("The 5 best chef knife sets 2027. Discover the best products for your lifestyle. We've curated the top selections just for you.")
outro_voice=tts("Thanks for watching! Check the links in description for more details and best prices.")
for p in PRODUCTS:
    p['line_audio']=[tts(t) for t in p['lines']]
    p['line_durs']=[len(a)/SR for a in p['line_audio']]
print('tts done',len(intro_voice)/SR,[p['line_durs'] for p in PRODUCTS],len(outro_voice)/SR,flush=True)

# ---------- timeline ----------
GAP=0.28
intro_dur=len(intro_voice)/SR+1.1
chan_dur=5.667
t=intro_dur+chan_dur
events=[]  # (time, kind) sfx
voice_tracks=[(0.35,intro_voice)]
scenes=[('intro',0,intro_dur),('chan',intro_dur,chan_dur)]
for p in PRODUCTS:
    p['upnext_start']=t; scenes.append(('upnext',t,2.3)); events.append((t+0.08,'whoosh')); t+=2.3
    starts=[]; cur=t+0.25
    for a,d in zip(p['line_audio'],p['line_durs']):
        starts.append(cur); voice_tracks.append((cur,a)); cur+=d+GAP
    p['line_starts']=[s-(t) for s in starts]  # relative segment
    seg_dur=(cur-t)+2.2+(2.5 if p['rank']==1 else 0)  # #1 longer
    p['seg_start']=t; p['seg_dur']=seg_dur
    p['pill_times']=[starts[i+1]-t for i in range(4)]
    for pt in p['pill_times']: events.append((t+pt,'pop'))
    p['cta_time']=p['pill_times'][1]+0.6
    p['sub_time']=seg_dur-7.5
    events.append((t+p['sub_time']+0.5+2.4,'ding'))
    scenes.append(('seg',t,seg_dur)); t+=seg_dur
outro_dur=len(outro_voice)/SR+1.4
voice_tracks.append((t+0.4,outro_voice))
scenes.append(('outro',t,outro_dur)); t+=outro_dur
TOTAL=t
print('total',TOTAL,scenes,flush=True)

# ---------- drawing helpers ----------
def rr(d,box,r,**kw): d.rounded_rectangle(box,radius=r,**kw)
def grad_pill(img,box,c1,c2):
    x0,y0,x1,y1=[int(v*S) for v in box]; w,h=x1-x0,y1-y0
    g=np.zeros((h,w,3),dtype=np.uint8)
    for i in range(w):
        f=i/max(1,w-1); g[:,i]=[lerp(c1[j],c2[j],f) for j in range(3)]
    m=Image.new('L',(w,h),0); _RealDraw(m).rounded_rectangle([0,0,w-1,h-1],radius=h//2,fill=255)
    img.paste(Image.fromarray(g),(x0,y0),m)
def star(d,cx,cy,r,fill):
    pts=[]
    for i in range(10):
        ang=-math.pi/2+i*math.pi/5; rad=r if i%2==0 else r*0.45
        pts.append((cx+rad*math.cos(ang),cy+rad*math.sin(ang)))
    d.polygon(pts,fill=fill)
def stars(d,x,y,r,rating):
    full=int(float(rating))
    for i in range(5):
        star(d,x+i*(r*2.25),y,r,(255,194,28) if i<full else (138,148,162))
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
def overlay_alpha(img,draw_fn,alpha):
    if alpha>=0.999: draw_fn(img); return
    layer=Image.new('RGBA',(W,H),(0,0,0,0)); draw_fn(layer)
    a=layer.split()[3].point(lambda v:int(v*alpha)); layer.putalpha(a)
    img.alpha_composite(layer)
def blurred_bg(path,dark=0.55,blur=28):
    blur=blur*S
    im=Image.open(path).convert('RGB')
    scale=max(W/im.width,H/im.height)
    im=im.resize((int(im.width*scale)+1,int(im.height*scale)+1),Image.LANCZOS)
    x=(im.width-W)//2; y=(im.height-H)//2
    im=im.crop((x,y,x+W,y+H)).filter(ImageFilter.GaussianBlur(blur))
    im=ImageEnhance.Brightness(im).enhance(dark)
    return im.convert('RGBA')
def contain_img(path,bw,bh):
    bw,bh=bw*S,bh*S
    im=Image.open(path).convert('RGB'); s=min(bw/im.width,bh/im.height)
    return im.resize((max(1,int(im.width*s)),max(1,int(im.height*s))),Image.LANCZOS)

# extract full-bleed clip frames (slots 0 and 2; slot 1 = image zoom)
for p in PRODUCTS:
    slot=p['seg_dur']/4; p['clip_dirs']=[]
    for si,win in enumerate(CLIP_WIN[p['rank']]):
        cdir=os.path.join(BASE,f"full_clip{p['rank']}_{si}"); os.makedirs(cdir,exist_ok=True)
        # cover full frame; portrait clips get blurred-fill sides via split
        vf=(f"fps={FPS},split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
            f"boxblur=40:2,eq=brightness=-0.25[bg];[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2")
        subprocess.run(['ffmpeg','-y','-v','error','-ss',str(win),'-t',str(slot+0.5),'-i',p['clip'],
         '-vf',vf,'-q:v','3',os.path.join(cdir,'%04d.jpg')],check=True)
        p['clip_dirs'].append(cdir)
    p['clip_cache']={}
def clip_frame(p,slot_idx,local_t):
    cdir=p['clip_dirs'][0 if slot_idx==0 else 1]
    i=int(local_t*FPS)
    key=(slot_idx,i)
    if key not in p['clip_cache']:
        p['clip_cache'].clear()
        path=os.path.join(cdir,f'{i+1:04d}.jpg')
        while not os.path.exists(path) and i>0:
            i-=1; path=os.path.join(cdir,f'{i+1:04d}.jpg')
        p['clip_cache'][key]=Image.open(path).convert('RGBA')
    return p['clip_cache'][key].copy()

# precompute bgs
CARD_W,CARD_H=560,648  # logical, centered; 36px top/bottom padding (screenshots)
for p in PRODUCTS:
    p['bgs']=[blurred_bg(i,0.62,26) for i in p['imgs']]
    p['cards']=[]
    for i in p['imgs']:
        src=Image.new('RGB',(CARD_W*4,CARD_H*4),(255,255,255))
        im=Image.open(i).convert('RGB')
        sc=max(CARD_W*4/im.width,CARD_H*4/im.height)
        im=im.resize((int(im.width*sc),int(im.height*sc)),Image.LANCZOS)
        src.paste(im,((CARD_W*4-im.width)//2,(CARD_H*4-im.height)//2))
        p['cards'].append(src)
    p['upbg']=blurred_bg(p['imgs'][0],0.5,30)
intro_bg=blurred_bg(PRODUCTS[4]['imgs'][0],0.42,32)

# ---------- scene renderers ----------
def draw_intro_card(img,dy,alpha):
    def fn(im):
        d=ImageDraw.Draw(im); cw,ch=710,300; x0=(LW-cw)//2; y0=(LH-ch)//2+dy
        shadow(im,[x0,y0,x0+cw,y0+ch],18)
        rr(d,[x0,y0,x0+cw,y0+ch],18,fill=(7,20,32,235),outline=(18,135,156),width=3)
        t="2027 BUYER'S GUIDE"; f=font(17); pw=tw(d,t,f)+44
        grad_pill(im,[LW//2-pw/2,y0+34,LW//2+pw/2,y0+68],(28,192,210),(85,112,232))
        d=ImageDraw.Draw(im); d.text((LW//2,y0+51),t,font=f,fill='white',anchor='mm')
        d.text((LW//2,y0+128),'THE 5 BEST CHEF',font=font(46),fill=(50,228,244),anchor='mm')
        d.text((LW//2,y0+182),'KNIFE SETS 2027',font=font(46),fill=(50,228,244),anchor='mm')
        d.text((LW//2,y0+238),"Discover the best products for your lifestyle. We've",font=font(19,False),fill='white',anchor='mm')
        d.text((LW//2,y0+266),'curated the top selections just for you.',font=font(19,False),fill='white',anchor='mm')
    overlay_alpha(img,fn,alpha)


def grad_rr(img,box,r,c1,c2,vertical=True):
    x0,y0,x1,y1=[int(v*S) for v in box]; w,h=x1-x0,y1-y0
    xs=np.linspace(0,1,h if vertical else w)
    g=np.zeros((h,w,3),dtype=np.uint8)
    for j in range(3):
        col=(c1[j]+(c2[j]-c1[j])*xs).astype(np.uint8)
        g[:,:,j]=col[:,None] if vertical else col[None,:]
    m=Image.new('L',(w,h),0); _RealDraw(m).rounded_rectangle([0,0,w-1,h-1],radius=int(r*S),fill=255)
    img.paste(Image.fromarray(g),(x0,y0),m)

_yy,_xx=np.mgrid[0:H,0:W]
def apply_transition(a,b,kind,p):
    """Varied switch effects, same family as production xfade set."""
    if kind=='slideright':
        out=Image.new('RGBA',(W,H)); out.paste(a,(int(p*W),0)); out.paste(b,(int((p-1)*W),0)); return out
    if kind=='slideleft':
        out=Image.new('RGBA',(W,H)); out.paste(a,(int(-p*W),0)); out.paste(b,(int((1-p)*W),0)); return out
    if kind=='circleopen':
        r=p*math.hypot(W,H)/2
        m=Image.fromarray((((_xx-W/2)**2+(_yy-H/2)**2)<=r*r).astype(np.uint8)*255)
    elif kind=='diagtl':
        m=Image.fromarray(((_xx/W+_yy/H)/2<=p).astype(np.uint8)*255)
    elif kind=='vertopen':
        m=Image.fromarray((np.abs(_xx-W/2)<=p*W/2).astype(np.uint8)*255)
    elif kind=='horizopen':
        m=Image.fromarray((np.abs(_yy-H/2)<=p*H/2).astype(np.uint8)*255)
    else:
        return Image.blend(a,b,p)
    out=a.copy(); out.paste(b,(0,0),m); return out

def frame_intro(tt):
    img=intro_bg.copy()
    if tt<0.65:
        e=ease(tt/0.65); dy=75*(1-e); alpha=e
    elif tt>intro_dur-0.75:
        e=ease((tt-(intro_dur-0.75))/0.75); dy=175*e; alpha=1-e
    else: dy,alpha=0,1
    draw_intro_card(img,dy,alpha); return img

def frame_upnext(p,tt):
    """Match user screenshot 2026-12-28: purple-gradient rank card (white
    border + inner line, gold crown/star), dark navy card thin purple
    border, white rounded image box with equal padding all sides, fixed
    card height (empty space stays below Customer Rating on short titles)."""
    img=p['upbg'].copy(); d=ImageDraw.Draw(img)
    lp=ease((tt-0.25)/1.5)
    if 0<lp<1:
        lw=790; x=lerp(LW,LW-lw-840,lp)
        d.rounded_rectangle([x,150,x+lw,154],radius=2,fill=(106,31,242))
        x2=lerp(-lw,LW-60,lp)
        d.rounded_rectangle([x2,562,x2+lw,566],radius=2,fill=(61,155,214))
    top=p['rank']==1
    CY,CH=250,220  # fixed height, both cards equal, same top line
    # rank card slides from left, final 165..380
    e=ease(tt/0.5); rx=lerp(-260,165,e); rw=215
    shadow(img,[rx,CY,rx+rw,CY+CH],22)
    grad_rr(img,[rx,CY,rx+rw,CY+CH],22,(150,60,245),(92,16,205))
    d=ImageDraw.Draw(img)
    rr(d,[rx,CY,rx+rw,CY+CH],22,outline=(255,255,255),width=3)
    rr(d,[rx+8,CY+8,rx+rw-8,CY+CH-8],16,outline=(255,255,255),width=1)
    cx=rx+rw/2
    if top:
        d.polygon([(cx-30,CY+62),(cx-30,CY+28),(cx-11,CY+46),(cx,CY+20),(cx+11,CY+46),(cx+30,CY+28),(cx+30,CY+62)],fill=(255,196,0))
        for dx,dy in ((-30,24),(0,16),(30,24)): d.ellipse([cx+dx-4,CY+dy-4,cx+dx+4,CY+dy+4],fill=(255,196,0))
    else:
        star(d,cx,CY+42,20,(255,211,77))
    d.text((cx,CY+118),f"#{p['rank']}",font=font(62),fill='white',anchor='mm')
    d.text((cx,CY+CH-30),'TOP PICK' if top else 'COUNTDOWN',font=font(19),fill='white',anchor='mm')
    # product card slides from right, final 405..1115, same height/top
    e2=ease((tt-0.12)/0.5); cx0=lerp(LW+40,405,e2); cw=710
    shadow(img,[cx0,CY,cx0+cw,CY+CH],18)
    d=ImageDraw.Draw(img)
    rr(d,[cx0,CY,cx0+cw,CY+CH],18,fill=(13,18,32,245),outline=(124,80,220),width=2)
    # white image box: equal 20px padding on all sides of card interior
    pad=20; bw=CH-2*pad  # 180x180
    rr(d,[cx0+pad,CY+pad,cx0+pad+bw,CY+pad+bw],16,fill=(255,255,255))
    thumb=contain_img(p['imgs'][0],bw-24,bw-24)  # equal inner padding too
    img.paste(thumb,(int((cx0+pad)*S+(bw*S-thumb.width)//2),int((CY+pad)*S+(bw*S-thumb.height)//2)))
    d=ImageDraw.Draw(img)
    tx=cx0+pad+bw+26
    if top:
        d.text((tx,CY+44),f"OUR #1 TOP PICK  \u2022  {p['cat']}",font=font(19),fill=(255,194,28))
    else:
        d.text((tx,CY+44),f"UP NEXT  \u2022  {p['cat']}",font=font(19),fill=(61,185,232))
    words=p['name'].split(); lines=[]; cur=''
    for w_ in words:
        if tw(d,cur+' '+w_,font(32))<cw-(tx-cx0)-24: cur=(cur+' '+w_).strip()
        else: lines.append(cur); cur=w_
    lines.append(cur)
    for i,l in enumerate(lines[:2]): d.text((tx,CY+80+i*40),l,font=font(32),fill='white')
    if p['rating']:
        sy=CY+80+len(lines[:2])*40+14
        stars(d,tx+12,sy,12,p['rating'])
        d.text((tx+12+5*27+4,sy),f"{p['rating']}/5 Customer Rating",font=font(19,False),fill=(232,237,244),anchor='lm')
    return img

ICON_COLORS=[(18,183,106),(28,143,224),(255,138,30),(139,47,247)]
def draw_icon(d,kind,cx,cy):
    if kind==0: d.line([(cx-8,cy),(cx-2,cy+7),(cx+9,cy-8)],fill='white',width=4,joint='curve')
    elif kind==1: d.polygon([(cx+3,cy-12),(cx-8,cy+2),(cx-1,cy+2),(cx-3,cy+12),(cx+8,cy-2),(cx+1,cy-2)],fill='white')
    elif kind==2: star(d,cx,cy,11,'white')
    else: d.polygon([(cx,cy-12),(cx+10,cy-7),(cx+10,cy+3),(cx,cy+13),(cx-10,cy+3),(cx-10,cy-7)],fill='white')

def slide_x(final,w,start,tt,dur=0.45):
    if tt<start: return None
    e=ease((tt-start)/dur); return lerp(-w-30,final,e)
def slide_r(final,w,start,tt,dur=0.45):
    if tt<start: return None
    e=ease((tt-start)/dur); return lerp(LW+30,final,e)

def frame_seg(p,tt):
    seg=p['seg_dur']; idx=min(3,int(tt/seg*4)); local=(tt-idx*seg/4)/(seg/4)
    # pill exits: SAME direction they entered, SAME duration/easing as
    # entrance (0.45s slides, 0.55s CTA rise), small stagger
    def ex(delay,dur=0.45): return ease((tt-(seg-0.8+delay))/dur)
    def base(si,loc):
        if si in (1,2):
            # tall card framing; the IMAGE ITSELF zooms in/out freely over
            # blurred bg (not clipped in a fixed box), faster smooth zoom
            b=p['bgs'][si-1].copy()
            e=loc*0.65+(loc*loc*(3-2*loc))*0.35
            zoom=lerp(1.20,1.0,e) if si==1 else lerp(1.0,1.20,e)
            ow,oh=int(round(CARD_W*S*zoom)),int(round(CARD_H*S*zoom))
            a=4.0/(S*zoom)
            im=p['cards'][si-1].transform((ow,oh),Image.AFFINE,
                (a,0,CARD_W*2-ow/2*a, 0,a,CARD_H*2-oh/2*a),Image.BICUBIC)
            shadow(b,[640-ow//(2*S),360-oh//(2*S),640+ow//(2*S),360+oh//(2*S)],12)
            b.paste(im,((W-ow)//2,(H-oh)//2))
            return b
        return clip_frame(p,0 if si==0 else 3,loc*(seg/4))  # full-bleed supplier clip
    # varied transition effects at image/video slot switches
    SLOT_FX={5:['vertopen','slideleft','circleopen'],4:['horizopen','slideright','diagtl'],3:['circleopen','vertopen','slideleft'],2:['diagtl','horizopen','slideright'],1:['slideright','circleopen','vertopen']}
    img=None
    for k in range(3):
        bnd=(k+1)*seg/4
        if bnd-0.35<=tt<bnd+0.35:
            pr=ease((tt-(bnd-0.35))/0.7)
            old=base(k,min(max((tt-k*seg/4)/(seg/4),0),1))
            new=base(k+1,min(max((tt-bnd)/(seg/4),0),1))
            img=apply_transition(old,new,SLOT_FX[p['rank']][k],pr)
            break
    if img is None: img=base(idx,local)
    d=ImageDraw.Draw(img)
    # rank pill
    x=slide_x(40,110,0.1,tt)
    if x is not None: x-=280*ex(0.0)  # exit left
    if x is not None:
        rr(d,[x,40,x+112,92],26,fill=(94,20,201),outline=(255,255,255),width=3)
        star(d,x+30,66,11,(255,211,77)); d.text((x+72,66),f"#{p['rank']}",font=font(30),fill='white',anchor='mm')
    # category+rating pill
    x=slide_x(168,520,0.28,tt)
    if x is not None: x-=760*ex(0.06)  # exit left
    if x is not None:
        cf=font(19); cw=tw(d,p['cat'],cf)+36
        pw=6+cw+6 if not p['rating'] else 6+cw+26+125+tw(d,f"{p['rating']} {p['count']}",font(20))+26
        rr(d,[x,40,x+pw,92],26,fill=(10,15,30,238),outline=(150,160,180),width=2)
        grad_pill(img,[x+6,46,x+6+cw,86],(255,176,30),(255,122,0)); d=ImageDraw.Draw(img)
        d.text((x+6+cw/2,66),p['cat'],font=cf,fill='white',anchor='mm')
        if p['rating']:
            sx=x+6+cw+26; stars(d,sx,66,11,p['rating'])
            d.text((sx+5*25,66),f"{p['rating']} {p['count']}",font=font(20),fill=(255,194,28),anchor='lm')
    # channel / subscribe top-right
    sub_start=p['sub_time']
    if tt<sub_start+0.45:
        x=slide_r(965,275,0.3,tt)
        if tt>=sub_start: x=lerp(965,LW+30,ease((tt-sub_start)/0.45))
        if x is not None:
            rr(d,[x,40,x+275,96],28,fill=(16,12,46,242),outline=(255,255,255),width=2)
            d.ellipse([x+10,48,x+58,88],fill=(22,99,217))
            d.polygon([(x+28,58),(x+28,78),(x+45,68)],fill='white')
            d.text((x+68,68),'SMART PICKS',font=font(27),fill='white',anchor='lm')
    if tt>=sub_start+0.5:
        st=tt-(sub_start+0.5); x=lerp(LW+30,940,ease(st/0.45))+440*ex(0.1)  # exit right
        subscribed=st>=0.45+2.4
        if not subscribed:
            rr(d,[x,40,x+300,96],28,fill=(214,15,6),outline=(255,255,255),width=2)
            rr(d,[x+16,56,x+56,80],7,fill='white'); d.polygon([(x+30,61),(x+30,75),(x+43,68)],fill=(214,15,6))
            d.text((x+66,68),'SUBSCRIBE',font=font(27),fill='white',anchor='lm')
            d.ellipse([x+244,48,x+290,88],fill=(93,100,110))
            d.polygon([(x+267,56),(x+258,72),(x+276,72)],fill='white'); d.ellipse([x+263,72,x+271,79],fill='white')
        else:
            rr(d,[x,40,x+300,96],28,fill=(10,15,30,245),outline=(14,159,138),width=2)
            d.ellipse([x+14,50,x+54,86],fill=(18,183,106))
            d.line([(x+24,68),(x+31,75),(x+45,60)],fill='white',width=4,joint='curve')
            d.text((x+64,68),'SUBSCRIBED',font=font(26),fill='white',anchor='lm')
            d.ellipse([x+244,48,x+290,88],fill=(138,122,74))
            d.polygon([(x+267,56),(x+258,72),(x+276,72)],fill=(255,211,77)); d.ellipse([x+263,72,x+271,79],fill=(255,211,77))
    # feature pills
    for i,(feat,pt) in enumerate(zip(p['features'],p['pill_times'])):
        f=font(21); w=int(tw(d,feat,f))+92; x=slide_x(40,w,pt,tt)
        if x is None: continue
        x-=(w+90)*ex(0.05*i)  # exit left staggered
        y=140+i*66; col=ICON_COLORS[i]
        shadow(img,[x,y,x+w,y+54],12,10,80,5); d=ImageDraw.Draw(img)
        rr(d,[x,y,x+w,y+54],12,fill=(10,15,30,240),outline=(150,160,180),width=2)
        d.rounded_rectangle([x,y,x+7,y+54],radius=3,fill=col)
        d.ellipse([x+16,y+9,x+52,y+45],fill=col); draw_icon(d,i,x+34,y+27)
        d.text((x+64,y+27),feat,font=f,fill='white',anchor='lm')
    # name bar
    f=font(29); w=int(tw(d,p['name'],f))+56; x=slide_x(40,w,0.55,tt)
    if x is not None:
        x-=(w+90)*ex(0.08)  # exit left, same way it came in
        y=596
        shadow(img,[x,y,x+w,y+58],12,12,90,6); d=ImageDraw.Draw(img)
        rr(d,[x,y,x+w,y+58],12,fill=(10,15,30,242),outline=(150,160,180),width=2)
        d.rounded_rectangle([x+14,y+11,x+20,y+47],radius=3,fill=(28,155,214))
        d.text((x+34,y+29),p['name'],font=f,fill='white',anchor='lm')
    # CTA rises from below
    if tt>=p['cta_time']:
        e=ease((tt-p['cta_time'])/0.55); y=lerp(LH+20,664,e)+170*ex(0.14,0.55)  # exit down, entrance speed
        t_="Check Description Links for Today's Best Deal & Price"; f=font(20)
        w=int(tw(d,t_,f))+118; x=40
        grad_pill(img,[x,y,x+w,y+46],(255,176,30),(255,122,0)); d=ImageDraw.Draw(img)
        # white bag icon
        d.polygon([(x+22,y+16),(x+40,y+16),(x+42,y+36),(x+20,y+36)],fill='white')
        d.arc([x+25,y+8,x+37,y+20],180,360,fill='white',width=3)
        d.text((x+52,y+23),t_,font=f,fill='white',anchor='lm')
        ax=x+w-30; d.ellipse([ax-16,y+7,ax+16,y+39],outline='white',width=3,fill=(214,96,0))
        d.line([(ax-8,y+23),(ax+7,y+23)],fill='white',width=4); d.line([(ax+1,y+15),(ax+9,y+23),(ax+1,y+31)],fill='white',width=4,joint='curve')
    return img

def frame_outro(tt):
    img=Image.new('RGBA',(W,H),(43,122,141,255))
    e=ease(tt/0.65); dy=60*(1-e)
    def fn(im):
        d=ImageDraw.Draw(im); cw,ch=820,250; x0=(LW-cw)//2; y0=(LH-ch)//2+dy
        shadow(im,[x0,y0,x0+cw,y0+ch],18)
        rr(d,[x0,y0,x0+cw,y0+ch],18,fill=(10,15,30,245),outline=(255,255,255),width=2)
        t='CHECK LINKS IN DESCRIPTION'; f=font(17); pw=tw(d,t,f)+48
        grad_pill(im,[LW//2-pw/2,y0+30,LW//2+pw/2,y0+64],(143,168,200),(61,111,224))
        d=ImageDraw.Draw(im); d.text((LW//2,y0+47),t,font=f,fill='white',anchor='mm')
        lines=['THANKS FOR WATCHING! CHECK THE','LINKS IN DESCRIPTION FOR MORE','DETAILS AND BEST PRICES.']
        for i,l in enumerate(lines): d.text((LW//2,y0+112+i*44),l,font=font(33,False),fill='white',anchor='mm')
    overlay_alpha(img,fn,e)
    return img

# ---------- render video: single pass, eased crossfade between scenes ----------
chan_dir=os.path.join(BASE,'v2_chanframes'); os.makedirs(chan_dir,exist_ok=True)
subprocess.run(['ffmpeg','-y','-v','error','-i',os.path.join(BASE,'channel-intro-original-drive.mp4'),
 '-vf',f'scale={W}:{H}:flags=lanczos,fps={FPS}','-q:v','2',os.path.join(chan_dir,'%04d.jpg')],check=True)
_chan_cache={}
def frame_chan(tt):
    i=min(int(tt*FPS),169)
    if i not in _chan_cache:
        _chan_cache.clear()
        _chan_cache[i]=Image.open(os.path.join(chan_dir,f'{i+1:04d}.jpg')).convert('RGBA')
    return _chan_cache[i].copy()

scene_fns=[(intro_dur,frame_intro),(chan_dur,frame_chan)]
for p in PRODUCTS:
    scene_fns.append((2.3,(lambda p: (lambda tt: frame_upnext(p,tt)))(p)))
    scene_fns.append((p['seg_dur'],(lambda p: (lambda tt: frame_seg(p,tt)))(p)))
scene_fns.append((outro_dur,frame_outro))
starts=[]; _t=0.0
for dur,_ in scene_fns: starts.append(_t); _t+=dur
silent=os.path.join(BASE,'full_silent.mp4')
proc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-vf','scale=1280:720:flags=lanczos','-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-preset','fast',silent],stdin=subprocess.PIPE)
XF=0.3
# scene index -> effect used entering that scene (UP NEXT -> product segment,
# different effect per product, same family as image switches)
ENTER_FX={3:'slideright',5:'circleopen',7:'diagtl',9:'vertopen',11:'horizopen'}
nframes=int(round(TOTAL*FPS))
for fi in range(nframes):
    t=fi/FPS
    si=max(i for i,st in enumerate(starts) if t>=st-1e-9)
    dur,fn=scene_fns[si]; lt=t-starts[si]
    img=None
    # effect transition centred on boundary into a segment scene
    for bi,kind in ENTER_FX.items():
        bnd=starts[bi]
        if bnd-0.35<=t<bnd+0.35:
            pr=ease((t-(bnd-0.35))/0.7)
            old=scene_fns[bi-1][1](min(t-starts[bi-1],scene_fns[bi-1][0]-1/FPS))
            new=scene_fns[bi][1](max(0.0,t-bnd))
            img=apply_transition(old,new,kind,pr)
            break
    if img is None:
        img=fn(min(lt,dur-1/FPS))
        if si<len(scene_fns)-1 and (si+1) not in ENTER_FX and lt>dur-XF:
            alpha=ease((lt-(dur-XF))/XF)
            img=Image.blend(img,scene_fns[si+1][1](0.0),alpha)
    proc.stdin.write(img.convert('RGB').tobytes())
    if fi%300==0: print('frame',fi,'/',nframes,flush=True)
proc.stdin.close(); proc.wait()
print('video done',flush=True)

# ---------- audio ----------
total_samp=int(TOTAL*SR)+SR
mix=np.zeros(total_samp,dtype=np.float32)
for start,a in voice_tracks:
    s=int(start*SR); mix[s:s+len(a)]+=a*0.95
# channel intro audio
subprocess.run(['ffmpeg','-y','-v','error','-i',os.path.join(BASE,'channel-intro-original-drive.mp4'),'-vn','-ar',str(SR),'-ac','1',os.path.join(BASE,'chan.wav')],check=True)
with wave.open(os.path.join(BASE,'chan.wav')) as w:
    ca=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768
s=int(intro_dur*SR); mix[s:s+len(ca)]+=ca*0.8
# sfx synth
def whoosh():
    n=int(0.55*SR); t=np.arange(n)/SR; noise=np.random.default_rng(1).standard_normal(n).astype(np.float32)
    # simple moving-average lowpass with opening window
    out=np.zeros(n,dtype=np.float32); win=np.linspace(60,4,n).astype(int)
    c=np.cumsum(np.insert(noise,0,0))
    for i in range(n):
        a=max(0,i-win[i]); out[i]=(c[i+1]-c[a])/(i+1-a)
    env=np.sin(np.pi*t/0.55)**1.5
    return out*env*0.5
def pop():
    n=int(0.14*SR); t=np.arange(n)/SR
    return (np.sin(2*np.pi*(620+500*t/0.14)*t)*np.exp(-t*28)*0.16).astype(np.float32)
def ding():
    n=int(0.9*SR); t=np.arange(n)/SR
    return ((np.sin(2*np.pi*1568*t)*0.5+np.sin(2*np.pi*2093*t)*0.3+np.sin(2*np.pi*2637*t)*0.18)*np.exp(-t*5)*0.35).astype(np.float32)
SFX={'whoosh':whoosh(),'pop':pop(),'ding':ding()}
for start,kind in events:
    a=SFX[kind]; s=int(start*SR); mix[s:s+len(a)]+=a
# subtle copyright-safe ambient music (synthesized pad + plucks, ~-28dB under voice)
mt=np.arange(len(mix))/SR
music=np.zeros(len(mix),dtype=np.float32)
for f0 in (130.81,164.81,196.00,246.94):  # Cmaj7 pad
    music+=0.16*np.sin(2*np.pi*f0*mt)*(0.75+0.25*np.sin(2*np.pi*0.07*mt+f0))
notes=[523.25,587.33,659.25,783.99,659.25,587.33]
for k in range(int(TOTAL//2)+1):
    st=int(k*2.0*SR); nn=int(1.8*SR); tt2=np.arange(nn)/SR
    pluck=0.5*np.sin(2*np.pi*notes[k%len(notes)]*tt2)*np.exp(-tt2*2.2)
    music[st:st+nn]+=pluck[:max(0,min(nn,len(music)-st))]
fade=int(2*SR); music[:fade]*=np.linspace(0,1,fade); music[-fade:]*=np.linspace(1,0,fade)
voice_rms=float(np.sqrt(np.mean(np.concatenate([a for _,a in voice_tracks])**2)))
music_rms=float(np.sqrt(np.mean(music**2)))
gain=voice_rms*(10**(-38/20))/music_rms
print('music gain',gain,flush=True)
mix+=music*gain
save_wav(os.path.join(BASE,'full_mix.wav'),mix)
out=os.path.expanduser('~/workspace/your_files/smart-picks-new-system-full-chef-knife-set-2026-12-28.mp4')
subprocess.run(['ffmpeg','-y','-v','error','-i',silent,'-i',os.path.join(BASE,'full_mix.wav'),
 '-map','0:v','-map','1:a','-c:v','copy','-af','loudnorm=I=-16:TP=-1.5:LRA=11','-c:a','aac','-b:a','160k','-shortest',out],check=True)
print('DONE',out,TOTAL)
json.dump({'total':TOTAL,'scenes':scenes},open(os.path.join(BASE,'full_timeline.json'),'w'))
def ts(x): return f"{int(x//60):02d}:{int(x%60):02d}"
chap=[f"{ts(0)} Intro"]
for p in PRODUCTS: chap.append(f"{ts(p['upnext_start'])} #{p['rank']} {p['name']}")
chap.append(f"{ts(scenes[-1][1])} Outro")
open(os.path.expanduser('~/workspace/your_files/smart-picks-new-system-full-chef-knife-set-chapters.txt'),'w').write('\n'.join(chap)+'\n')
print('chapters',chap)
