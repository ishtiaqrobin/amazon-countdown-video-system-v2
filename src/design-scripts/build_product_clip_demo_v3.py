#!/usr/bin/env python3
"""Single-product demo clip: tall image card (minimal top/bottom padding per
user screenshots 2026-12-28), zoom starts from full-card framing, faster
smooth zoom, 5 images with crossfades, full overlay set."""
import os, math, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W,H,FPS=2560,1440,30
S=2; LW,LH=1280,720
BASE=os.path.expanduser('~/workspace/ref-design/demo')
FB=os.path.join(BASE,'fonts/extras/ttf/Inter-Bold.ttf')
FR=os.path.join(BASE,'fonts/extras/ttf/Inter-Regular.ttf')
def font(s,b=True): return ImageFont.truetype(FB if b else FR,int(s*S))
def tw(d,t,f): return d.textlength(t,font=f)
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
def lerp(a,b,x): return a+(b-a)*x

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

P=dict(rank=3,name='Automatic Milk Frother',cat='BEST FOR COFFEE LOVERS',rating='4.3',count='(2.3K+)',
  features=['Hot and Cold Froth','One-Touch Operation','Non-Stick Interior','Easy to Clean'],
  lines=['Number 3. Automatic Milk Frother.',
         'It makes rich hot or cold froth for lattes and cappuccinos in minutes.',
         'One-touch operation keeps your morning routine simple.',
         'The non-stick interior helps prevent milk from sticking.',
         'And it cleans up quickly after every use.'])
DIR=os.path.expanduser('~/workspace/drive-queue/work/automatic-milk-frother/extracted/automatic-milk-frother/B003LXY2HA')
IMG_IDX=[0,1,3,4,2]  # 5 images: hero, lifestyle, close-up, hero alt, hero alt 2
IMGS=[os.path.join(DIR,f'B003LXY2HA_img_{i}.jpg') for i in IMG_IDX]

# ---------- TTS ----------
from kokoro_onnx import Kokoro
md=os.path.expanduser('~/workspace/kokoro-models')
kok=Kokoro(os.path.join(md,'kokoro-v1.0.onnx'),os.path.join(md,'voices-v1.0.bin'))
SR=24000
def tts(text):
    s,sr=kok.create(text,voice='af_heart',speed=1.0,lang='en-us')
    return np.asarray(s,dtype=np.float32)
line_audio=[tts(t) for t in P['lines']]
line_durs=[len(a)/SR for a in line_audio]
GAP=0.28; starts=[]; cur=0.25
for d in line_durs: starts.append(cur); cur+=d+GAP
voice_end=cur-GAP
SEG=max(27.0, voice_end+6.5)
pill_times=[starts[i+1] for i in range(4)]
cta_time=pill_times[1]+0.6
sub_time=SEG-7.5
print('voice_end',voice_end,'SEG',SEG,'pill_times',pill_times,flush=True)

# ---------- geometry: tall card, minimal top/bottom padding (screenshots) ----------
CARD_W,CARD_H=560,648          # logical; top=36, bottom=684 (5% padding)
CARD_X,CARD_Y=640-CARD_W//2,360-CARD_H//2
ZOOM_MAX=1.20                  # image itself scales freely (not clipped in fixed card)

def blurred_bg(path,dark=0.62,blur=26):
    im=Image.open(path).convert('RGB')
    scale=max(W/im.width,H/im.height)
    im=im.resize((int(im.width*scale)+1,int(im.height*scale)+1),Image.LANCZOS)
    x=(im.width-W)//2; y=(im.height-H)//2
    im=im.crop((x,y,x+W,y+H)).filter(ImageFilter.GaussianBlur(blur*S))
    return ImageEnhance.Brightness(im).enhance(dark).convert('RGBA')

bgs=[blurred_bg(i) for i in IMGS]
cards=[]
for path in IMGS:  # 4x source, cover-fill the tall card (zoom starts at this framing)
    src=Image.new('RGB',(CARD_W*4,CARD_H*4),(255,255,255))
    im=Image.open(path).convert('RGB')
    sc=max(CARD_W*4/im.width,CARD_H*4/im.height)
    im=im.resize((int(im.width*sc)+1,int(im.height*sc)+1),Image.LANCZOS)
    src.paste(im,((CARD_W*4-im.width)//2,(CARD_H*4-im.height)//2))
    cards.append(src)

# precomputed card shadow layer
def make_shadow(box,r=12,blur=14,alpha=110,off=8):
    layer=Image.new('RGBA',(W,H),(0,0,0,0)); d=_RealDraw(layer)
    d.rounded_rectangle([(box[0])*S,(box[1]+off)*S,box[2]*S,(box[3]+off)*S],
                        radius=r*S,fill=(0,0,0,alpha))
    return layer.filter(ImageFilter.GaussianBlur(blur*S))
CARD_SHADOW=make_shadow([CARD_X,CARD_Y,CARD_X+CARD_W,CARD_Y+CARD_H])
# shadow sprite that scales WITH the image (image zooms as a whole object)
SH_M=60
_sh=Image.new('RGBA',((CARD_W+2*SH_M)*S,(CARD_H+2*SH_M)*S),(0,0,0,0))
_RealDraw(_sh).rounded_rectangle([SH_M*S,(SH_M+8)*S,(SH_M+CARD_W)*S,(SH_M+8+CARD_H)*S],
                                 radius=12*S,fill=(0,0,0,110))
SHADOW_SPRITE=_sh.filter(ImageFilter.GaussianBlur(14*S))

def rr(d,box,r,**kw): d.rounded_rectangle(box,radius=r,**kw)
def grad_pill(img,box,c1,c2):
    x0,y0,x1,y1=[int(v*S) for v in box]; w,h=x1-x0,y1-y0
    xs=np.linspace(0,1,w)
    g=np.zeros((h,w,3),dtype=np.uint8)
    for j in range(3): g[:,:,j]=(c1[j]+(c2[j]-c1[j])*xs).astype(np.uint8)[None,:]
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
def shadow(img,box,r=16,blur=14,alpha=110,off=8):
    m=int((blur*3+4)*S)
    x0,y0=int(box[0]*S)-m,int((box[1]+off)*S)-m
    x1,y1=int(box[2]*S)+m,int((box[3]+off)*S)+m
    s=Image.new('RGBA',(x1-x0,y1-y0),(0,0,0,0)); d=_RealDraw(s)
    d.rounded_rectangle([m,m,x1-x0-m,y1-y0-m],radius=r*S,fill=(0,0,0,alpha))
    img.alpha_composite(s.filter(ImageFilter.GaussianBlur(blur*S)),(x0,y0))

ICON_COLORS=[(18,183,106),(28,143,224),(255,138,30),(139,47,247)]
def draw_icon(d,kind,cx,cy):
    if kind==0: d.line([(cx-8,cy),(cx-2,cy+7),(cx+9,cy-8)],fill='white',width=4,joint='curve')
    elif kind==1: d.polygon([(cx+3,cy-12),(cx-8,cy+2),(cx-1,cy+2),(cx-3,cy+12),(cx+8,cy-2),(cx+1,cy-2)],fill='white')
    elif kind==2: star(d,cx,cy,11,'white')
    else: d.polygon([(cx,cy-12),(cx+10,cy-7),(cx+10,cy+3),(cx,cy+13),(cx-10,cy+3),(cx-10,cy-7)],fill='white')
def slide_x(final,w,start,tt,dur=0.45):
    if tt<start: return None
    return lerp(-w-30,final,ease((tt-start)/dur))
def slide_r(final,w,start,tt,dur=0.45):
    if tt<start: return None
    return lerp(LW+30,final,ease((tt-start)/dur))

NIMG=len(IMGS); SLOT=SEG/NIMG
def base(si,loc):
    """loc 0..1 within image slot. The IMAGE ITSELF zooms in/out as a whole
    over the blurred background -- NOT clipped inside a fixed card box
    (user clarification 2026-12-28, like current production zoompan where
    the whole image scales and its edges move outward). Starts at the
    screenshot framing (560x648, 36px top/bottom padding); zoom-in grows
    the image rectangle beyond that area, zoom-out shrinks it back.
    Even slots zoom in, odd slots zoom out. Subpixel affine on 4x source."""
    b=bgs[si].copy()
    e=loc*0.65+(loc*loc*(3-2*loc))*0.35  # mostly linear, soft ends
    zoom=lerp(1.0,ZOOM_MAX,e) if si%2==0 else lerp(ZOOM_MAX,1.0,e)
    ow,oh=int(round(CARD_W*S*zoom)),int(round(CARD_H*S*zoom))
    a=4.0/(S*zoom)
    im=cards[si].transform((ow,oh),Image.AFFINE,
        (a,0,CARD_W*2-ow/2*a, 0,a,CARD_H*2-oh/2*a),Image.BICUBIC)
    sw,sh=int(round((CARD_W+2*SH_M)*S*zoom)),int(round((CARD_H+2*SH_M)*S*zoom))
    b.alpha_composite(SHADOW_SPRITE.resize((sw,sh),Image.BICUBIC),
                      ((W-sw)//2,(H-sh)//2))
    b.paste(im,((W-ow)//2,(H-oh)//2))
    return b

# Varied image-switch effects, from current production TRANSITIONS set
# (countdown_builder.py random xfade, T=0.7s). One different effect per switch.
TRANS=['slideright','circleopen','diagtl','vertopen']
TDUR=0.7
_yy,_xx=np.mgrid[0:H,0:W]
def apply_transition(a,b,kind,p):
    """p eased 0..1. a=old base, b=new base (RGBA 2x)."""
    if kind=='slideright':  # both frames slide, new enters from left
        out=Image.new('RGBA',(W,H))
        out.paste(a,(int(p*W),0)); out.paste(b,(int((p-1)*W),0))
        return out
    if kind=='circleopen':
        r=p*math.hypot(W,H)/2
        m=Image.fromarray((((_xx-W/2)**2+(_yy-H/2)**2)<=r*r).astype(np.uint8)*255)
    elif kind=='diagtl':  # diagonal wipe from top-left
        m=Image.fromarray(((_xx/W+_yy/H)/2<=p).astype(np.uint8)*255)
    elif kind=='vertopen':  # opens from centre vertical band
        m=Image.fromarray((np.abs(_xx-W/2)<=p*W/2).astype(np.uint8)*255)
    else:
        return Image.blend(a,b,p)
    out=a.copy(); out.paste(b,(0,0),m); return out

def frame(tt):
    si=min(NIMG-1,int(tt/SLOT)); loc=(tt-si*SLOT)/SLOT
    img=base(si,min(loc,1.0))
    # transition centred on each slot boundary
    for k in range(NIMG-1):
        bnd=(k+1)*SLOT
        if bnd-TDUR/2<=tt<bnd+TDUR/2:
            p=ease((tt-(bnd-TDUR/2))/TDUR)
            old=base(k,min((tt-k*SLOT)/SLOT,1.0))
            new=base(k+1,max(0.0,(tt-bnd)/SLOT))
            img=apply_transition(old,new,TRANS[k],p)
            break
    def ex(delay): return ease((tt-(SEG-0.95+delay))/0.55)
    d=ImageDraw.Draw(img)
    # rank pill
    x=slide_x(40,110,0.1,tt)
    if x is not None:
        x-=280*ex(0.0)
        rr(d,[x,40,x+112,92],26,fill=(94,20,201),outline=(255,255,255),width=3)
        star(d,x+30,66,11,(255,211,77)); d.text((x+72,66),f"#{P['rank']}",font=font(30),fill='white',anchor='mm')
    # category + rating
    x=slide_x(168,520,0.28,tt)
    if x is not None:
        x-=760*ex(0.06)
        cf=font(19); cw=tw(d,P['cat'],cf)+36
        pw=6+cw+26+125+tw(d,f"{P['rating']} {P['count']}",font(20))+26
        rr(d,[x,40,x+pw,92],26,fill=(10,15,30,238),outline=(150,160,180),width=2)
        grad_pill(img,[x+6,46,x+6+cw,86],(255,176,30),(255,122,0)); d=ImageDraw.Draw(img)
        d.text((x+6+cw/2,66),P['cat'],font=cf,fill='white',anchor='mm')
        sx=x+6+cw+26; stars(d,sx,66,11,P['rating'])
        d.text((sx+5*25,66),f"{P['rating']} {P['count']}",font=font(20),fill=(255,194,28),anchor='lm')
    # channel pill -> subscribe sequence
    if tt<sub_time+0.45:
        x=slide_r(965,275,0.3,tt)
        if tt>=sub_time: x=lerp(965,LW+30,ease((tt-sub_time)/0.45))
        if x is not None:
            rr(d,[x,40,x+275,96],28,fill=(16,12,46,242),outline=(255,255,255),width=2)
            d.ellipse([x+10,48,x+58,88],fill=(22,99,217))
            d.polygon([(x+28,58),(x+28,78),(x+45,68)],fill='white')
            d.text((x+68,68),'SMART PICKS',font=font(27),fill='white',anchor='lm')
    if tt>=sub_time+0.5:
        st=tt-(sub_time+0.5); x=lerp(LW+30,940,ease(st/0.45))+440*ex(0.1)
        if st<0.45+2.4:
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
    for i,(feat,pt) in enumerate(zip(P['features'],pill_times)):
        f=font(21); w=int(tw(d,feat,f))+92; x=slide_x(40,w,pt,tt)
        if x is None: continue
        x-=(w+90)*ex(0.05*i); y=140+i*66; col=ICON_COLORS[i]
        shadow(img,[x,y,x+w,y+54],12,10,80,5); d=ImageDraw.Draw(img)
        rr(d,[x,y,x+w,y+54],12,fill=(10,15,30,240),outline=(150,160,180),width=2)
        d.rounded_rectangle([x,y,x+7,y+54],radius=3,fill=col)
        d.ellipse([x+16,y+9,x+52,y+45],fill=col); draw_icon(d,i,x+34,y+27)
        d.text((x+64,y+27),feat,font=f,fill='white',anchor='lm')
    # name bar (overlaps card bottom, as in screenshots)
    f=font(29); w=int(tw(d,P['name'],f))+56; x=slide_x(40,w,0.55,tt)
    if x is not None:
        y=596+170*ex(0.08)
        shadow(img,[x,y,x+w,y+58],12,12,90,6); d=ImageDraw.Draw(img)
        rr(d,[x,y,x+w,y+58],12,fill=(10,15,30,242),outline=(150,160,180),width=2)
        d.rounded_rectangle([x+14,y+11,x+20,y+47],radius=3,fill=(28,155,214))
        d.text((x+34,y+29),P['name'],font=f,fill='white',anchor='lm')
    # CTA rises late, no sound
    if tt>=cta_time:
        e=ease((tt-cta_time)/0.55); y=lerp(LH+20,664,e)+170*ex(0.14)
        t_="Check Description Links for Today's Best Deal & Price"; f=font(20)
        w=int(tw(d,t_,f))+118; x=40
        grad_pill(img,[x,y,x+w,y+46],(255,176,30),(255,122,0)); d=ImageDraw.Draw(img)
        d.polygon([(x+22,y+16),(x+40,y+16),(x+42,y+36),(x+20,y+36)],fill='white')
        d.arc([x+25,y+8,x+37,y+20],180,360,fill='white',width=3)
        d.text((x+52,y+23),t_,font=f,fill='white',anchor='lm')
        ax=x+w-30; d.ellipse([ax-16,y+7,ax+16,y+39],outline='white',width=3,fill=(214,96,0))
        d.line([(ax-8,y+23),(ax+7,y+23)],fill='white',width=4)
        d.line([(ax+1,y+15),(ax+9,y+23),(ax+1,y+31)],fill='white',width=4,joint='curve')
    return img

# ---------- render ----------
silent=os.path.join(BASE,'clip_demo_v3_silent.mp4')
proc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24',
 '-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-vf','scale=1280:720:flags=lanczos',
 '-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-preset','medium',silent],
 stdin=subprocess.PIPE)
nframes=int(round(SEG*FPS))
for fi in range(nframes):
    proc.stdin.write(frame(fi/FPS).convert('RGB').tobytes())
    if fi%150==0: print('frame',fi,'/',nframes,flush=True)
proc.stdin.close(); proc.wait()
print('video done',flush=True)

# ---------- audio ----------
mix=np.zeros(int(SEG*SR)+SR,dtype=np.float32)
for st,a in zip(starts,line_audio):
    s=int(st*SR); mix[s:s+len(a)]+=a*0.95
def pop():
    n=int(0.14*SR); t=np.arange(n)/SR
    return (np.sin(2*np.pi*(620+500*t/0.14)*t)*np.exp(-t*28)*0.16).astype(np.float32)
def ding():
    n=int(0.9*SR); t=np.arange(n)/SR
    return ((np.sin(2*np.pi*1568*t)*0.5+np.sin(2*np.pi*2093*t)*0.3+
             np.sin(2*np.pi*2637*t)*0.18)*np.exp(-t*5)*0.35).astype(np.float32)
for pt in pill_times:
    a=pop(); s=int(pt*SR); mix[s:s+len(a)]+=a
a=ding(); s=int((sub_time+0.5+0.45+2.4)*SR); mix[s:s+len(a)]+=a  # only on activation
mt=np.arange(len(mix))/SR
music=np.zeros(len(mix),dtype=np.float32)
for f0 in (130.81,164.81,196.00,246.94):
    music+=0.16*np.sin(2*np.pi*f0*mt)*(0.75+0.25*np.sin(2*np.pi*0.07*mt+f0))
notes=[523.25,587.33,659.25,783.99,659.25,587.33]
for k in range(int(SEG//2)+1):
    st=int(k*2.0*SR); nn=int(1.8*SR); tt2=np.arange(nn)/SR
    pluck=0.5*np.sin(2*np.pi*notes[k%len(notes)]*tt2)*np.exp(-tt2*2.2)
    seg=music[st:st+nn]; seg+=pluck[:len(seg)]
fade=int(2*SR); music[:fade]*=np.linspace(0,1,fade); music[-fade:]*=np.linspace(1,0,fade)
# background music much lower: RMS ~-38dB under voice (barely audible)
voice_rms=float(np.sqrt(np.mean(mix**2))); music_rms=float(np.sqrt(np.mean(music**2)))
gain=voice_rms*(10**(-38/20))/music_rms
print('music gain',gain,'voice_rms',voice_rms,flush=True)
mix+=music*gain
wav=os.path.join(BASE,'clip_demo_v3_mix.wav')
with wave.open(wav,'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(mix,-1,1)*32767).astype(np.int16).tobytes())
out=os.path.expanduser('~/workspace/your_files/smart-picks-new-system-product-clip-demo-v3-2026-12-28.mp4')
subprocess.run(['ffmpeg','-y','-v','error','-i',silent,'-i',wav,'-map','0:v','-map','1:a',
 '-c:v','copy','-af','loudnorm=I=-16:TP=-1.5:LRA=11','-c:a','aac','-b:a','160k',
 '-shortest',out],check=True)
print('DONE',out,'SEG',SEG,'SLOT',SLOT)
