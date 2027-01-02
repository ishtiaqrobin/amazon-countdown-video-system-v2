#!/usr/bin/env python3
import os, math, subprocess, json, wave, re
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W,H,FPS=2560,1440,30
S=2  # supersample factor; logical space stays 1280x720
LW,LH=1280,720
import argparse, random
_ap=argparse.ArgumentParser(); _ap.add_argument('--script',required=True); _ap.add_argument('--out',required=True); _ap.add_argument('--work',required=True); ARGS=_ap.parse_args()
CFG=json.load(open(os.path.expanduser(ARGS.script))); SCRIPT_DIR=os.path.dirname(os.path.abspath(os.path.expanduser(ARGS.script)))
def _p(x):
    x=os.path.expanduser(x); return x if os.path.isabs(x) else os.path.join(SCRIPT_DIR,x)
BASE=os.path.abspath(os.path.expanduser(ARGS.work))
os.makedirs(BASE,exist_ok=True)
_FD=os.environ.get('COUNTDOWN_FONT_DIR',os.path.expanduser('~/workspace/ref-design/demo/fonts/extras/ttf'))
FB=os.path.join(_FD,'Inter-Bold.ttf')
FR=os.path.join(_FD,'Inter-Regular.ttf')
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

PRODUCTS=CFG['products']
for p in PRODUCTS:
    p['imgs']=[_p(i) for i in p['images'][:3]]
    p['clip']=_p(p['clip']) if p.get('clip') else None
    p.setdefault('rating',None); p.setdefault('count','')
    if p['rating'] is not None: p['rating']=str(p['rating'])

# ---------- TTS ----------
from kokoro_onnx import Kokoro
md=os.environ.get('KOKORO_MODEL_DIR',os.path.expanduser('~/workspace/kokoro-models'))
kok=Kokoro(os.path.join(md,'kokoro-v1.0.onnx'),os.path.join(md,'voices-v1.0.bin'))
SR=24000
import hashlib
TTS_CACHE=os.environ.get('COUNTDOWN_TTS_CACHE',os.path.expanduser('~/workspace/ref-design/demo/tts_cache')); os.makedirs(TTS_CACHE,exist_ok=True); os.makedirs(BASE,exist_ok=True)
def tts(text):
    key=hashlib.md5(text.encode()).hexdigest()
    path=os.path.join(TTS_CACHE,key+'.npy')
    if os.path.exists(path): return np.load(path)
    s,sr=kok.create(text,voice='af_heart',speed=1.0,lang='en-us')
    a=np.asarray(s,dtype=np.float32); np.save(path,a); return a
def save_wav(path,a,sr=SR):
    a=np.clip(a,-1,1)
    with wave.open(path,'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr)
        w.writeframes((a*32767).astype(np.int16).tobytes())

# Card text is fixed in draw_intro_card/draw_outro_card, so the voice must
# read it verbatim — never a paraphrase from script-v2.json (2027-01-02 fix:
# scripts said "Top selections, curated just for you" while the card reads
# "We've curated the top selections just for you").
INTRO_SUBTITLE="Discover the best products for your lifestyle. We've curated the top selections just for you."
def normalize_intro_voice(text):
    head=re.split(r'Discover the best products',text,flags=re.I)[0].strip()
    return (head+' '+INTRO_SUBTITLE).strip() if head else INTRO_SUBTITLE
intro_voice=tts(normalize_intro_voice(CFG['intro_voice']))
outro_voice=tts('Thanks for watching! Check the links in description for more details and best prices.')
def strip_number_prefix(text):
    # Approved 2026-12-30: counter number is spoken over the UP NEXT card,
    # so the segment voiceover must not repeat "Number N:".
    t=re.sub(r'^\s*Number\s+\d+(?:\s*,\s*our top pick)?\s*:\s*','',text,flags=re.I)
    return t[:1].upper()+t[1:] if t else t
for p in PRODUCTS:
    p['number_text']='Number 1, our top pick.' if p['rank']==1 else f"Number {p['rank']}."
    p['number_audio']=tts(p['number_text'])
    p['number_dur']=len(p['number_audio'])/SR
    p['lines']=[strip_number_prefix(p['lines'][0])]+list(p['lines'][1:])
    p['line_audio']=[tts(t) for t in p['lines']]
    p['line_durs']=[len(a)/SR for a in p['line_audio']]
print('tts done',len(intro_voice)/SR,[p['line_durs'] for p in PRODUCTS],len(outro_voice)/SR,flush=True)

# ---------- timeline ----------
GAP=0.28
intro_dur=0.35+len(intro_voice)/SR+0.031+0.52
CHAN_INTRO=_p(CFG.get('channel_intro','~/workspace/ref-design/demo/channel-intro-original-drive.mp4'))
chan_dur=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',CHAN_INTRO],capture_output=True,text=True).stdout.strip() or 5.667)
t=intro_dur+chan_dur
events=[]  # (time, kind) sfx
voice_tracks=[(0.35,intro_voice)]
scenes=[('intro',0,intro_dur),('chan',intro_dur,chan_dur)]
for p in PRODUCTS:
    # Approved 2026-12-30 (option 2): UP NEXT 1.5s for #5-#2, 2.0s for #1
    # (its counter voice "Number 1, our top pick." runs ~1.56s).
    p['upnext_dur']=2.0 if p['rank']==1 else 1.5
    p['upnext_start']=t; scenes.append(('upnext',t,p['upnext_dur']))
    # Counter number spoken as the cards start entering; whoosh ducked to
    # 35% under the voice so the number stays clearly audible.
    voice_tracks.append((t,p['number_audio']))
    events.append((t,'whoosh',0.35)); t+=p['upnext_dur']
    # Product voiceover starts the moment the product clip/segment starts.
    starts=[]; cur=t
    for a,d in zip(p['line_audio'],p['line_durs']):
        starts.append(cur); voice_tracks.append((cur,a)); cur+=d+GAP
    p['line_starts']=[s-(t) for s in starts]  # relative segment
    # NEW timing (user 2026-12-29): voiceover end = segment end.
    # Pill exit starts exactly as voiceover ends, NO gap; segment length
    # is voiceover-driven (+0.85s exit window only).
    voice_end=(starts[-1]+p['line_durs'][-1])-t
    p['voice_end']=voice_end
    seg_dur=voice_end+0.92
    p['seg_start']=t; p['seg_dur']=seg_dur
    p['pill_times']=[starts[i+1]-t for i in range(4)]
    for pt in p['pill_times']: events.append((t+pt,'pop'))
    p['cta_time']=p['pill_times'][1]+0.6
    # Subscribe activates 3.5s BEFORE voiceover ends; pill enters ~6.85s
    # before end (channel exit -> enter 0.5 -> slide 0.45 -> hold 2.4).
    p['act_time']=voice_end-3.5
    p['sub_time']=p['act_time']-3.35
    events.append((t+p['act_time'],'ding'))
    print('seg rank',p['rank'],'voice_end',round(voice_end,2),'seg_dur',round(seg_dur,2),'sub',round(p['sub_time'],2),'act',round(p['act_time'],2),flush=True)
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
    p['has_clip']=bool(p.get('clip')) and os.path.exists(p['clip'])
    if p['has_clip']:
        _d=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',p['clip']],capture_output=True,text=True).stdout.strip()
        p['has_clip']=(_d.replace('.','',1).isdigit() and float(_d)>2.0)
    slot=p['seg_dur']/4; p['clip_dirs']=[]
    if not p['has_clip']: p['clip_cache']={}; continue
    for si,win in enumerate(p.get('clip_windows') or [(1,),(1,)]):
        cdir=os.path.join(BASE,f"clip{p['rank']}_{si}"); os.makedirs(cdir,exist_ok=True)
        # cover full frame; portrait clips get blurred-fill sides via split
        vf=(f"fps={FPS},split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
            f"boxblur=40:2,eq=brightness=-0.25[bg];[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2")
        subprocess.run(['ffmpeg','-y','-v','error','-ss',str(win[0] if isinstance(win,(list,tuple)) else win),'-t',str(slot+0.5),'-i',p['clip'],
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
    ACCENT=(7,250,249)
    def fn(im):
        cw,ch=800,300; x0=(LW-cw)//2; y0=(LH-ch)//2+dy
        pill_A(im,[x0,y0,x0+cw,y0+ch],24,(24,52,84),(6,16,34),border=ACCENT,bw=1)
        t=CFG.get("intro_pill","2027 BUYER'S GUIDE"); f=font(17); pw=222
        pill_A(im,[LW//2-pw/2,y0+30,LW//2+pw/2,y0+64],17,(32,205,225),(70,100,230),border=ACCENT,bw=0.5,shadow=False)
        d=ImageDraw.Draw(im); d.text((LW//2,y0+47),t,font=f,fill='white',anchor='mm')
        d.text((LW//2,y0+122),CFG['intro_lines'][0],font=font(46),fill=ACCENT,anchor='mm')
        d.text((LW//2,y0+176),CFG['intro_lines'][1],font=font(46),fill=ACCENT,anchor='mm')
        d.text((LW//2,y0+230),"Discover the best products for your lifestyle. We've",font=font(20,False),fill='white',anchor='mm')
        d.text((LW//2,y0+258),'curated the top selections just for you.',font=font(20,False),fill='white',anchor='mm')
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
    # User fix 2026-12-29 (v3): ORIGINAL rise (75px below centre, 0.65s);
    # only 67ms (2 frames) head trimmed via tt offset so the card is
    # visible from the first frame — no blank blurred head.
    tt=tt+2/30
    if tt<0.65:
        e=ease(tt/0.65); dy=75*(1-e); alpha=1  # v4 2026-12-29: card fully opaque from first frame, no fade-in
    elif tt>intro_dur-0.52:
        u=max(0,min(1,(tt-(intro_dur-0.52))/0.52)); e=u*u*(3-2*u); dy=60*e; alpha=1  # card down 60px, opaque, shadow with card
    else: dy,alpha=0,1
    draw_intro_card(img,dy,alpha); return img

def frame_upnext(p,tt):
    img=p['upbg'].copy(); d=ImageDraw.Draw(img)
    lp=ease((tt-0.1)/max(0.1,p.get('upnext_dur',1.5)-0.2))  # bars traverse the whole UP NEXT, no static tail
    if 0<lp<1:
        lw=790; x=lerp(LW,LW-lw-840,lp)
        d.rounded_rectangle([x,150,x+lw,154],radius=2,fill=(106,31,242))
        x2=lerp(-lw,LW-60,lp)
        d.rounded_rectangle([x2,562,x2+lw,566],radius=2,fill=(61,155,214))
    top=p['rank']==1
    CY,CH=250,220
    e=ease(tt/0.5); rx=lerp(-260,165,e); rw=215
    wide_shadow(img,[rx,CY,rx+rw,CY+CH],24)
    grad_rr(img,[rx,CY,rx+rw,CY+CH],24,(150,60,245),(92,16,205))
    gloss(img,[rx,CY,rx+rw,CY+CH],24,34)
    d=ImageDraw.Draw(img)
    rr(d,[rx,CY,rx+rw,CY+CH],24,outline=(255,255,255),width=2.5)
    ov=Image.new('RGBA',img.size,(0,0,0,0))
    ImageDraw.Draw(ov).rounded_rectangle([rx+14,CY+14,rx+rw-14,CY+CH-14],radius=16,outline=(255,255,255,153),width=1)
    img.alpha_composite(ov); d=ImageDraw.Draw(img)
    cx=rx+rw/2
    if top:
        d.polygon([(cx-23,CY+70),(cx-23,CY+44),(cx-8,CY+58),(cx,CY+38),(cx+8,CY+58),(cx+23,CY+44),(cx+23,CY+70)],fill=(255,196,0))
        for dx,dy in ((-23,40),(0,34),(23,40)): d.ellipse([cx+dx-4,CY+dy-4,cx+dx+4,CY+dy+4],fill=(255,196,0))
    else:
        star(d,cx,CY+44,20,(255,211,77))
    d.text((cx,CY+117),f"#{p['rank']}",font=font(62),fill='white',anchor='mm')
    d.text((cx,CY+CH-30),'TOP PICK' if top else 'COUNTDOWN',font=font(17),fill='white',anchor='mm')
    e2=ease(tt/0.5); cx0=lerp(LW+40,410,e2); cw=705
    wide_shadow(img,[cx0,CY,cx0+cw,CY+CH],24)
    grad_rr(img,[cx0,CY,cx0+cw,CY+CH],24,(38,48,78),(8,12,26))
    gloss(img,[cx0,CY,cx0+cw,CY+CH],24,34)
    d=ImageDraw.Draw(img)
    rr(d,[cx0,CY,cx0+cw,CY+CH],24,outline=(124,80,220),width=1)
    pad,bw=16,188
    rr(d,[cx0+pad,CY+pad,cx0+pad+bw,CY+pad+bw],16,fill=(255,255,255))
    thumb=contain_img(p['imgs'][0],156,156)
    img.paste(thumb,(int((cx0+pad)*S+(bw*S-thumb.width)//2),int((CY+pad)*S+(bw*S-thumb.height)//2)))
    d=ImageDraw.Draw(img); tx=cx0+pad+bw+26
    if top:
        d.text((tx,CY+26),f"OUR #1 TOP PICK  \u2022  {p['cat']}",font=font(19),fill=(255,194,28))
    else:
        d.text((tx,CY+26),f"UP NEXT  \u2022  {p['cat']}",font=font(19),fill=(61,185,232))
    words=p['name'].split(); lines=[]; cur=''
    for w_ in words:
        if tw(d,cur+' '+w_,font(30))<cw-(tx-cx0)-24: cur=(cur+' '+w_).strip()
        else: lines.append(cur); cur=w_
    lines.append(cur); lines=lines[:3]
    for i,l in enumerate(lines): d.text((tx,CY+60+i*38),l,font=font(30),fill='white')
    if p['rating']:
        ry=CY+60+(len(lines)-1)*38+30+14+10
        frac=float(p['rating'])-int(float(p['rating']))
        for i in range(5):
            sx=tx+10+i*23
            star(d,sx,ry,10,(90,98,115))
            if i<int(float(p['rating'])):
                star(d,sx,ry,10,(255,205,60))
            elif frac>0:
                ov=Image.new('RGBA',img.size,(0,0,0,0)); od=ImageDraw.Draw(ov)
                star(od,sx,ry,10,(255,205,60))
                clip=Image.new('L',img.size,0)
                _RealDraw(clip).rectangle([int((sx-10)*S),int((ry-10)*S),int((sx-10+20*frac)*S),int((ry+10)*S)],fill=255)
                ov.putalpha(Image.composite(ov.split()[3],Image.new('L',img.size,0),clip))
                img.alpha_composite(ov)
        d=ImageDraw.Draw(img)
        d.text((tx+5*23+11,ry),f"{p['rating']}/5 Customer Rating",font=font(17,False),fill=(232,237,244),anchor='lm')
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

_ws_cache={}
RD=_RealDraw
def wide_shadow(img,box,r):
    """Light, wide, soft shadow (reference style)."""
    blur,alpha,off=15,170,14; m=int((blur*3+4)*S)
    x0,y0=int((box[0]+6)*S)-m,int((box[1]+off)*S)-m
    x1,y1=int((box[2]+6)*S)+m,int((box[3]+off)*S)+m
    # clip to canvas
    cx0,cy0=max(0,x0),max(0,y0); cx1,cy1=min(W,x1),min(H,y1)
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

_gloss_cache={}
def gloss(img,box,r,strength=70):
    _k=(round(box[2]-box[0]),round(box[3]-box[1]),r,strength)
    if _k in _gloss_cache:
        _l=_gloss_cache[_k]; img.alpha_composite(_l,(int(box[0]*S),int(box[1]*S))); return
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
    _gloss_cache[_k]=layer; img.alpha_composite(layer,(x0,y0))
    pass  # no white top bar/edge line (user feedback 2026-12-29)

_pill_cache={}
def pill_A(img,box,r,c_top,c_bot,border=(255,255,255),bw=1,shadow=True,alpha=255):
    w,h=round(box[2]-box[0]),round(box[3]-box[1])
    key=(w,h,r,c_top,c_bot,border,bw,shadow,alpha)
    if key not in _pill_cache:
        # layer with shadow margin: left 43, top 35, right 55, bottom 63 (logical)
        layer=Image.new('RGBA',((w+98)*S,(h+98)*S),(0,0,0,0))
        lb=[43,35,43+w,35+h]
        if shadow: wide_shadow(layer,lb,r)
        vgrad(layer,lb,r,c_top,c_bot,alpha=alpha)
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
    # clip to canvas
    cx0,cy0=max(0,dx),max(0,dy); cx1,cy1=min(W,dx+layer.width),min(H,dy+layer.height)
    if cx1<=cx0 or cy1<=cy0: return
    img.alpha_composite(layer.crop((cx0-dx,cy0-dy,cx1-dx,cy1-dy)),(cx0,cy0))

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


def frame_seg(p,tt):
    seg=p['seg_dur']; idx=min(3,int(tt/seg*4)); local=(tt-idx*seg/4)/(seg/4)
    # pill exits: SAME direction they entered, SAME duration/easing as
    # entrance (0.45s slides, 0.55s CTA rise), small stagger
    def ex(delay,dur=0.70): return ease((tt-(p['voice_end']+delay))/dur)
    def base(si,loc):
        if si in (1,2) or not p['has_clip']:
            si_img=(si-1) if p['has_clip'] else si%3
            # tall card framing; the IMAGE ITSELF zooms in/out freely over
            # blurred bg (not clipped in a fixed box), faster smooth zoom
            b=p['bgs'][si_img].copy()
            e=loc*0.65+(loc*loc*(3-2*loc))*0.35
            zoom=lerp(1.20,1.0,e) if si%2==1 else lerp(1.0,1.20,e)
            zoom=round(zoom,3); ow,oh=int(round(CARD_W*S*zoom)),int(round(CARD_H*S*zoom))
            _ck=(si_img,zoom); p.setdefault('_card_cache',{})
            if _ck not in p['_card_cache']:
                if len(p['_card_cache'])>24: p['_card_cache'].clear()
                a=4.0/(S*zoom)
                p['_card_cache'][_ck]=p['cards'][si_img].transform((ow,oh),Image.AFFINE,(a,0,CARD_W*2-ow/2*a,0,a,CARD_H*2-oh/2*a),Image.BICUBIC)
            im=p['_card_cache'][_ck]
            shadow(b,[640-ow//(2*S),360-oh//(2*S),640+ow//(2*S),360+oh//(2*S)],12)
            b.paste(im,((W-ow)//2,(H-oh)//2))
            return b
        return clip_frame(p,0 if si==0 else 3,loc*(seg/4))  # full-bleed supplier clip
    # varied transition effects at image/video slot switches
    _fx=['slideright','slideleft','circleopen','diagtl','vertopen','horizopen']; SLOT_FX={p['rank']:[random.Random(hash((CFG.get('slug',''),p['rank'],k))&0xffffffff).choice(_fx) for k in range(3)] for p in PRODUCTS}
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
    def paint(box,r,c_top,c_bot,border=(255,255,255),bw=1):
        pill_A(img,box,r,c_top,c_bot,border,bw,alpha=230)  # 90% opacity pills
    # rank pill (white border 1px)
    x=slide_x(40,112,0.1,tt)
    if x is not None:
        x-=300*ex(0.0)
        paint([x,40,x+112,92],26,(139,47,247),(76,10,168))
        d=ImageDraw.Draw(img); star(d,x+30,66,11,(255,211,77))
        d.text((x+72,66),f"#{p['rank']}",font=font(30),fill='white',anchor='mm')
    # category + rating pill (gold rating, grey count)
    x=slide_x(168,620,0.28,tt)
    if x is not None:
        x-=800*ex(0.06)
        cf=font(19); cw=tw(d,p['cat'],cf)+36
        pw=6+cw+14 if not p['rating'] else 6+cw+26+125+tw(d,f"{p['rating']} {p['count']}",font(20))+26
        paint([x,40,x+pw,92],26,(38,48,78),(8,12,26),bw=0.5)
        paint([x+6,46,x+6+cw,86],20,(255,190,60),(240,110,0),border=None)
        d=ImageDraw.Draw(img); d.text((x+6+cw/2,66),p['cat'],font=cf,fill='white',anchor='mm')
        sx=x+6+cw+26
        if p['rating']: stars(d,sx,66,11,p['rating'])
        if p['rating']:
            d.text((sx+125,66),p['rating'],font=font(20),fill=(255,205,60),anchor='lm')
            d.text((sx+125+tw(d,p['rating']+' ',font(20)),66),p['count'],font=font(20),fill=(160,170,185),anchor='lm')
    # channel pill (white 0.5px) -> subscribe
    sub_start=p['sub_time']
    if tt<sub_start+0.45:
        x=slide_r(965,275,0.3,tt)
        if tt>=sub_start: x=lerp(965,LW+40,ease((tt-sub_start)/0.45))
        if x is not None:
            paint([x,40,x+275,96],28,(42,36,96),(12,8,42),bw=0.5)
            d=ImageDraw.Draw(img); d.ellipse([x+8,48,x+48,88],fill=(22,99,217))
            gloss(img,[x+8,48,x+48,88],20,80)
            d=ImageDraw.Draw(img); d.polygon([(x+24,58),(x+24,78),(x+40,68)],fill='white')
            d.text((x+60,68),CFG.get('channel_name','SMART PICKS'),font=font(27),fill='white',anchor='lm')
    if tt>=sub_start+0.5:
        st=tt-(sub_start+0.5); x=lerp(LW+40,949,ease(st/0.45))+460*ex(0.1)
        if tt<p['act_time']:
            paint([x,40,x+291,96],28,(255,84,64),(190,8,0))  # white 1px
            d=ImageDraw.Draw(img); d.rounded_rectangle([x+15,56,x+49,80],radius=7,fill='white')
            d.polygon([(x+28.5,61.5),(x+28.5,74.5),(x+39.5,68)],fill=(214,15,6))
            d.text((x+62,68),'SUBSCRIBE',font=font(27),fill='white',anchor='lm')
            d.ellipse([x+243,48,x+283,88],fill=(38,74,72))
            draw_bell(img,x+263,68,(255,255,255))
        else:
            paint([x,40,x+291,96],28,(38,48,78),(8,12,26),border=(14,200,175))  # teal 1px
            d=ImageDraw.Draw(img); d.ellipse([x+8,48,x+48,88],fill=(18,183,106))
            d.line([(x+19,68),(x+26,75),(x+39,60)],fill='white',width=4,joint='curve')
            d.text((x+58,68),'SUBSCRIBED',font=font(26),fill='white',anchor='lm')
            d.ellipse([x+243,48,x+283,88],fill=(38,74,72))
            draw_bell(img,x+263,68,(255,196,0),arcs=True,size=26.0)
    # feature pills (colored border 0.5px, locked bar x+3.5 w6 h36)
    for i,(feat,pt) in enumerate(zip(p['features'],p['pill_times'])):
        f=font(21); w=int(tw(d,feat,f))+92; x=slide_x(40,w,pt,tt)
        if x is None: continue
        x-=(w+110)*ex(0.05*i); y=140+i*66; col=ICON_COLORS[i]
        paint([x,y,x+w,y+54],14,(38,48,78),(8,12,26),border=tuple(int(c*0.9) for c in col),bw=0.5)
        d=ImageDraw.Draw(img); d.rounded_rectangle([x+3.5,y+9,x+9.5,y+45],radius=3,fill=col)
        d.ellipse([x+16,y+9,x+52,y+45],fill=col)
        gloss(img,[x+16,y+9,x+52,y+45],18,90)
        d=ImageDraw.Draw(img); draw_icon(d,i,x+34,y+27)
        d.text((x+64,y+27),feat,font=f,fill='white',anchor='lm')
    # title pill (white 0.5px, raised 20px: y=576, locked bar x+11)
    f=font(29); w=int(tw(d,p['name'],f))+56; x=slide_x(40,w,0.55,tt)
    if x is not None:
        x-=(w+110)*ex(0.08); y=576
        paint([x,y,x+w,y+58],14,(38,48,78),(8,12,26),bw=0.5)
        d=ImageDraw.Draw(img); d.rounded_rectangle([x+11,y+11,x+17,y+47],radius=3,fill=(28,155,214))
        d.text((x+29.5,y+29),p['name'],font=f,fill='white',anchor='lm')
    # CTA (white 0.5px, raised 20px: y=644, silent rise)
    if tt>=p['cta_time']:
        e=ease((tt-p['cta_time'])/0.55); y=lerp(LH+20,644,e)+180*ex(0.14,0.70)
        t_="Check Description Links for Today's Best Deal & Price"; f=font(20)
        w=int(tw(d,t_,f))+110; x=40
        paint([x,y,x+w,y+46],23,(255,190,60),(240,110,0),bw=0.5)
        d=ImageDraw.Draw(img)
        d.polygon([(x+24,y+18),(x+38,y+18),(x+40,y+34),(x+22,y+34)],fill='white')
        d.arc([x+26.5,y+10.5,x+35.5,y+19.5],180,360,fill='white',width=2.5)
        d.text((x+52,y+23),t_,font=f,fill='white',anchor='lm')
        ax=x+w-23; d.ellipse([ax-16,y+7,ax+16,y+39],outline='white',width=3,fill=(242,140,40))
        d.line([(ax-8,y+23),(ax+7,y+23)],fill='white',width=4)
        d.line([(ax+1,y+15),(ax+9,y+23),(ax+1,y+31)],fill='white',width=4,joint='curve')
    return img

def _outro_bg():
    yy,xx=np.mgrid[0:H,0:W]
    t=(xx/W*0.35+yy/H*0.65)
    stops=[(0.0,(49,126,146)),(0.45,(42,117,136)),(1.0,(34,100,116))]
    g=np.zeros((H,W,4),dtype=np.uint8)
    for j in range(3):
        g[:,:,j]=np.interp(t,[s_[0] for s_ in stops],[s_[1][j] for s_ in stops]).astype(np.uint8)
    g[:,:,3]=255
    return Image.fromarray(g)
OUTRO_BG=_outro_bg()
def frame_outro(tt):
    img=OUTRO_BG.copy()
    e=ease(tt/0.65); dy=60*(1-e)
    layer=Image.new('RGBA',(W,H),(0,0,0,0))
    cw,ch=800,250; x0=(LW-cw)//2; y0=(LH-ch)//2+dy
    pill_A(layer,[x0,y0,x0+cw,y0+ch],24,(38,48,78),(8,12,26),border=(255,255,255),bw=1)
    t='CHECK LINKS IN DESCRIPTION'; f=font(17); pw=304
    pill_A(layer,[LW//2-pw/2,y0+30,LW//2+pw/2,y0+64],17,(143,168,200),(61,111,224),border=(255,255,255),bw=0.5,shadow=False)
    d=ImageDraw.Draw(layer); d.text((LW//2,y0+47),t,font=f,fill='white',anchor='mm')
    lines=['THANKS FOR WATCHING! CHECK THE','LINKS IN DESCRIPTION FOR MORE','DETAILS AND BEST PRICES.']
    for i,l in enumerate(lines): d.text((LW//2,y0+112+i*44),l,font=font(33,False),fill='white',anchor='mm')
    if e<0.999: layer.putalpha(layer.split()[3].point(lambda v:int(v*e)))
    img.alpha_composite(layer)
    return img

# ---------- render video: single pass, eased crossfade between scenes ----------
chan_dir=os.path.join(BASE,'v2_chanframes'); os.makedirs(chan_dir,exist_ok=True)
subprocess.run(['ffmpeg','-y','-v','error','-i',CHAN_INTRO,
 '-vf',f'scale={W}:{H}:flags=lanczos,fps={FPS}','-q:v','2',os.path.join(chan_dir,'%04d.jpg')],check=True)
_chan_cache={}
def frame_chan(tt):
    i=min(int(tt*FPS),int(chan_dur*FPS)-1)
    if i not in _chan_cache:
        _chan_cache.clear()
        _chan_cache[i]=Image.open(os.path.join(chan_dir,f'{i+1:04d}.jpg')).convert('RGBA')
    return _chan_cache[i].copy()

scene_fns=[(intro_dur,frame_intro),(chan_dur,frame_chan)]
for p in PRODUCTS:
    scene_fns.append((p['upnext_dur'],(lambda p: (lambda tt: frame_upnext(p,tt)))(p)))
    scene_fns.append((p['seg_dur'],(lambda p: (lambda tt: frame_seg(p,tt)))(p)))
scene_fns.append((outro_dur,frame_outro))
starts=[]; _t=0.0
for dur,_ in scene_fns: starts.append(_t); _t+=dur
silent=os.path.join(BASE,'silent.mp4')
XF=0.3
_fx2=['slideright','slideleft','circleopen','diagtl','vertopen','horizopen']; ENTER_FX={i:random.Random(hash((CFG.get('slug',''),i))&0xffffffff).choice(_fx2) for i in range(2,len(scene_fns)-1)}
nframes=int(round(TOTAL*FPS))
def make_frame(fi):
    t=fi/FPS
    si=max(i for i,st in enumerate(starts) if t>=st-1e-9)
    dur,fn=scene_fns[si]; lt=t-starts[si]
    for bi,kind in ENTER_FX.items():
        bnd=starts[bi]
        if bnd-0.35<=t<bnd+0.35:
            pr=ease((t-(bnd-0.35))/0.7)
            old=scene_fns[bi-1][1](min(t-starts[bi-1],scene_fns[bi-1][0]-1/FPS))
            new=scene_fns[bi][1](max(0.0,t-bnd))
            return apply_transition(old,new,kind,pr)
    img=fn(min(lt,dur-1/FPS))
    xf=0.15 if si==0 else XF
    if si<len(scene_fns)-1 and (si+1) not in ENTER_FX and lt>dur-xf:
        img=Image.blend(img,scene_fns[si+1][1](0.0),ease((lt-(dur-xf))/xf))
    return img
# chunked by scene: resumable after SIGTERM (skip complete chunks)
chunk_dir=os.path.join(BASE,'chunks'); os.makedirs(chunk_dir,exist_ok=True)
bounds=[int(round(st*FPS)) for st in starts]+[nframes]
chunk_files=[]
for ci in range(len(scene_fns)):
    cf=os.path.join(chunk_dir,f'chunk{ci:02d}.mp4'); chunk_files.append(cf)
    want=bounds[ci+1]-bounds[ci]
    if os.path.exists(cf):
        _n=subprocess.run(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=nb_read_frames','-of','csv=p=0',cf],capture_output=True,text=True).stdout.strip()
        if _n.isdigit() and int(_n)>=want-1: print('chunk skip',ci,flush=True); continue
    proc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-vf','scale=1280:720:flags=lanczos','-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-preset','fast',cf+'.part.mp4'],stdin=subprocess.PIPE)
    for fi in range(bounds[ci],bounds[ci+1]):
        proc.stdin.write(make_frame(fi).convert('RGB').tobytes())
        if fi%300==0: print('frame',fi,'/',nframes,flush=True)
    proc.stdin.close(); proc.wait(); os.replace(cf+'.part.mp4',cf); print('chunk done',ci,flush=True)
_lst=os.path.join(chunk_dir,'list.txt'); open(_lst,'w').write(''.join(f"file '{c}'\n" for c in chunk_files))
subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',_lst,'-c','copy',silent],check=True)
print('video done',flush=True)

# ---------- audio ----------
total_samp=int(TOTAL*SR)+SR
mix=np.zeros(total_samp,dtype=np.float32)
for start,a in voice_tracks:
    s=int(start*SR); mix[s:s+len(a)]+=a*0.95
# channel intro audio
subprocess.run(['ffmpeg','-y','-v','error','-i',CHAN_INTRO,'-vn','-ar',str(SR),'-ac','1',os.path.join(BASE,'chan.wav')],check=True)
with wave.open(os.path.join(BASE,'chan.wav')) as w:
    ca=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768
ca=ca.copy(); _f=int(0.15*SR); ca[:_f]*=np.linspace(0,1,_f,dtype=np.float32)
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
for ev in events:
    start,kind=ev[0],ev[1]; gain=ev[2] if len(ev)>2 else 1.0
    a=SFX[kind]*gain; s=int(start*SR); mix[s:s+len(a)]+=a
# NO background music (user 2026-12-29)
save_wav(os.path.join(BASE,'mix.wav'),mix)
out=os.path.abspath(os.path.expanduser(ARGS.out)); os.makedirs(os.path.dirname(out),exist_ok=True)
subprocess.run(['ffmpeg','-y','-v','error','-i',silent,'-i',os.path.join(BASE,'mix.wav'),
 '-map','0:v','-map','1:a','-c:v','copy','-af','loudnorm=I=-16:TP=-1.5:LRA=11','-c:a','aac','-b:a','160k','-shortest',out],check=True)
print('DONE',out,TOTAL)
json.dump({'total':TOTAL,'scenes':scenes,'upnext':[{'rank':p['rank'],'start':p['upnext_start'],'dur':p['upnext_dur'],'number_text':p['number_text'],'number_dur':p['number_dur'],'gap_after_number':round(p['upnext_dur']-p['number_dur'],3)} for p in PRODUCTS],'chapters':[{'start':0,'title':'Intro'}]+[{'start':p['upnext_start'],'title':f"#{p['rank']} {p['name']}"} for p in PRODUCTS]+[{'start':scenes[-1][1],'title':'Outro'}]},open(os.path.join(BASE,'timeline.json'),'w'))
def ts(x): return f"{int(x//60):02d}:{int(x%60):02d}"
chap=[f"{ts(0)} Intro"]
for p in PRODUCTS: chap.append(f"{ts(p['upnext_start'])} #{p['rank']} {p['name']}")
chap.append(f"{ts(scenes[-1][1])} Outro")
open(os.path.join(BASE,'chapters.txt'),'w').write('\n'.join(chap)+'\n')
print('chapters',chap)
print('SEG_DURS',[(p['rank'],round(p['seg_dur'],2),round(p['voice_end'],2)) for p in PRODUCTS])
