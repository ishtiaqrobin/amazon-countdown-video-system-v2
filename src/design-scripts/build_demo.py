#!/usr/bin/env python3
import os, math, subprocess, json, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

W,H,FPS=1280,720,30
BASE=os.path.expanduser('~/workspace/ref-design/demo')
os.makedirs(BASE,exist_ok=True)
FB='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FR='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def font(s,b=True): return ImageFont.truetype(FB if b else FR,int(s))
def tw(d,t,f): return d.textlength(t,font=f)
def ease(x): x=max(0,min(1,x)); return 1-(1-x)**3
def lerp(a,b,x): return a+(b-a)*x

PRODUCTS=[
 dict(rank=3,name='Automatic Milk Frother',cat='BEST FOR COFFEE LOVERS',rating='4.3',count='(2.3K+)',
   dir='~/workspace/drive-queue/work/automatic-milk-frother/extracted/automatic-milk-frother/B003LXY2HA',prefix='B003LXY2HA',
   features=['Hot and Cold Froth','One-Touch Operation','Non-Stick Interior','Easy to Clean'],
   lines=['Number 3. Automatic Milk Frother.','It makes rich hot or cold froth for lattes and cappuccinos in minutes.','One-touch operation keeps your morning routine simple.','The non-stick interior helps prevent milk from sticking.','And it cleans up quickly after every use.']),
 dict(rank=2,name='Bread Machine',cat='BEST FOR FRESH BREAD',rating='4.5',count='(5.1K+)',
   dir='~/workspace/drive-queue/work/bread-machine/extracted/bread-machine/B087FB8SCK',prefix='B087FB8SCK',
   features=['Fresh Bread at Home','Multiple Bake Programs','Delay Start Timer','Non-Stick Bread Pan'],
   lines=['Number 2. Bread Machine.','Enjoy fresh homemade bread without kneading by hand.','Multiple bake programs cover white, whole wheat, and more.','A delay start timer lets you wake up to warm bread.','The non-stick pan releases each loaf cleanly.']),
 dict(rank=1,name='Air Fryer Toaster Oven',cat='BEST OVERALL',rating='4.7',count='(8.4K+)',
   dir='~/workspace/drive-queue/work/air-fryer-toaster-oven-combo/extracted/air-fryer-toaster-oven-combo/B0GVVJZDQV',prefix='B0GVVJZDQV',
   features=['Air Fry and Toast','Large Family Capacity','Fast Preheat','Easy-Clean Crumb Tray'],
   lines=['Number 1. Air Fryer Toaster Oven.','It air fries, toasts, bakes, and roasts in one countertop unit.','The large capacity fits family-size meals with ease.','Fast preheat means less waiting and quicker dinners.','A removable crumb tray makes cleanup simple.']),
]
for p in PRODUCTS:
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

intro_voice=tts("The 3 best kitchen gadgets 2027. Discover the best products for your lifestyle. We've curated the top selections just for you.")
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
    seg_dur=(cur-t)+2.2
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
    x0,y0,x1,y1=[int(v) for v in box]; w,h=x1-x0,y1-y0
    g=np.zeros((h,w,3),dtype=np.uint8)
    for i in range(w):
        f=i/max(1,w-1); g[:,i]=[lerp(c1[j],c2[j],f) for j in range(3)]
    m=Image.new('L',(w,h),0); ImageDraw.Draw(m).rounded_rectangle([0,0,w-1,h-1],radius=h//2,fill=255)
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
    s=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(s)
    d.rounded_rectangle([box[0],box[1]+off,box[2],box[3]+off],radius=r,fill=(0,0,0,alpha))
    img.alpha_composite(s.filter(ImageFilter.GaussianBlur(blur)))
def overlay_alpha(img,draw_fn,alpha):
    if alpha>=0.999: draw_fn(img); return
    layer=Image.new('RGBA',(W,H),(0,0,0,0)); draw_fn(layer)
    a=layer.split()[3].point(lambda v:int(v*alpha)); layer.putalpha(a)
    img.alpha_composite(layer)
def blurred_bg(path,dark=0.55,blur=28):
    im=Image.open(path).convert('RGB')
    scale=max(W/im.width,H/im.height)
    im=im.resize((int(im.width*scale)+1,int(im.height*scale)+1))
    x=(im.width-W)//2; y=(im.height-H)//2
    im=im.crop((x,y,x+W,y+H)).filter(ImageFilter.GaussianBlur(blur))
    im=ImageEnhance.Brightness(im).enhance(dark)
    return im.convert('RGBA')
def contain_img(path,bw,bh):
    im=Image.open(path).convert('RGB'); s=min(bw/im.width,bh/im.height)
    return im.resize((max(1,int(im.width*s)),max(1,int(im.height*s))))

# precompute bgs
for p in PRODUCTS:
    p['bgs']=[blurred_bg(i,0.62,26) for i in p['imgs']]
    p['upbg']=blurred_bg(p['imgs'][0],0.5,30)
intro_bg=blurred_bg(PRODUCTS[2]['imgs'][0],0.42,32)

# ---------- scene renderers ----------
def draw_intro_card(img,dy,alpha):
    def fn(im):
        d=ImageDraw.Draw(im); cw,ch=710,300; x0=(W-cw)//2; y0=(H-ch)//2+dy
        shadow(im,[x0,y0,x0+cw,y0+ch],18)
        rr(d,[x0,y0,x0+cw,y0+ch],18,fill=(7,20,32,235),outline=(18,135,156),width=2)
        t="2027 BUYER'S GUIDE"; f=font(17); pw=tw(d,t,f)+44
        grad_pill(im,[W//2-pw/2,y0+34,W//2+pw/2,y0+68],(28,192,210),(85,112,232))
        d=ImageDraw.Draw(im); d.text((W//2,y0+51),t,font=f,fill='white',anchor='mm')
        d.text((W//2,y0+128),'THE 3 BEST KITCHEN',font=font(46),fill=(50,228,244),anchor='mm')
        d.text((W//2,y0+182),'GADGETS 2027',font=font(46),fill=(50,228,244),anchor='mm')
        d.text((W//2,y0+238),"Discover the best products for your lifestyle. We've",font=font(19,False),fill='white',anchor='mm')
        d.text((W//2,y0+266),'curated the top selections just for you.',font=font(19,False),fill='white',anchor='mm')
    overlay_alpha(img,fn,alpha)

def frame_intro(tt):
    img=intro_bg.copy()
    if tt<0.65:
        e=ease(tt/0.65); dy=75*(1-e); alpha=e
    elif tt>intro_dur-0.75:
        e=ease((tt-(intro_dur-0.75))/0.75); dy=175*e; alpha=1-e
    else: dy,alpha=0,1
    draw_intro_card(img,dy,alpha); return img

def frame_upnext(p,tt):
    img=p['upbg'].copy(); d=ImageDraw.Draw(img)
    # line bars
    lp=ease((tt-0.25)/1.5)
    if 0<lp<1:
        lw=790; x=lerp(W,W-lw-840,lp)  # travels right->left across
        d.rounded_rectangle([x,150,x+lw,154],radius=2,fill=(106,31,242))
        x2=lerp(-lw,W-60,lp)
        d.rounded_rectangle([x2,562,x2+lw,566],radius=2,fill=(61,155,214))
    top=p['rank']==1
    # rank box slides from left, final x 165..385
    e=ease(tt/0.5); rx=lerp(-260,165,e); ry=215; rw,rh=220,290
    shadow(img,[rx,ry,rx+rw,ry+rh],20)
    d=ImageDraw.Draw(img)
    rr(d,[rx,ry,rx+rw,ry+rh],20,fill=(245,185,33) if top else (94,20,201),outline=(255,255,255),width=3)
    rr(d,[rx+9,ry+9,rx+rw-9,ry+rh-9],14,outline=(255,255,255,120),width=1)
    if top:
        cx=rx+rw/2
        d.polygon([(cx-34,ry+78),(cx-34,ry+38),(cx-12,ry+60),(cx,ry+30),(cx+12,ry+60),(cx+34,ry+38),(cx+34,ry+78)],fill=(255,240,180))
    else:
        star(d,rx+rw/2,ry+58,24,(255,211,77))
    d.text((rx+rw/2,ry+150),f"#{p['rank']}",font=font(74),fill='white',anchor='mm')
    d.text((rx+rw/2,ry+232),'TOP PICK' if top else 'COUNTDOWN',font=font(21),fill='white',anchor='mm')
    # card slides from right, final 425..1115
    e2=ease((tt-0.12)/0.5); cx0=lerp(W+40,425,e2); cy0=235; cw,ch=690,250
    shadow(img,[cx0,cy0,cx0+cw,cy0+ch],18)
    d=ImageDraw.Draw(img)
    rr(d,[cx0,cy0,cx0+cw,cy0+ch],18,fill=(12,17,30,242),outline=(90,63,174),width=2)
    thumb=contain_img(p['imgs'][0],185,185)
    bg=Image.new('RGBA',(200,200),(255,255,255,255))
    bg.paste(thumb,((200-thumb.width)//2,(200-thumb.height)//2))
    mask=Image.new('L',(200,200),0); ImageDraw.Draw(mask).rounded_rectangle([0,0,199,199],radius=14,fill=255)
    img.paste(bg,(int(cx0+25),int(cy0+25)),mask); d=ImageDraw.Draw(img)
    d.text((cx0+250,cy0+52),f"UP NEXT  •  {p['cat']}",font=font(19),fill=(61,185,232))
    # wrap name
    words=p['name'].split(); lines=[]; cur=''
    for w_ in words:
        if tw(d,cur+' '+w_,font(34))<405: cur=(cur+' '+w_).strip()
        else: lines.append(cur); cur=w_
    lines.append(cur)
    for i,l in enumerate(lines[:2]): d.text((cx0+250,cy0+92+i*42),l,font=font(34),fill='white')
    sy=cy0+92+len(lines[:2])*42+16
    stars(d,cx0+262,sy,13,p['rating'])
    d.text((cx0+262+5*29+4,sy),f"{p['rating']}/5 Customer Rating",font=font(20,False),fill=(232,237,244),anchor='lm')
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
    e=ease((tt-start)/dur); return lerp(W+30,final,e)

def frame_seg(p,tt):
    seg=p['seg_dur']; idx=min(2,int(tt/seg*3)); local=(tt-idx*seg/3)/(seg/3)
    img=p['bgs'][idx].copy()
    # center image card zoom in/out alternating
    zoom=lerp(1.0,1.09,local) if idx%2==0 else lerp(1.09,1.0,local)
    bw,bh=int(600*zoom),int(560*zoom)
    im=contain_img(p['imgs'][idx],bw,bh)
    cx,cy=800,360
    shadow(img,[cx-im.width//2,cy-im.height//2,cx+im.width//2,cy+im.height//2],12)
    img.paste(im,(cx-im.width//2,cy-im.height//2))
    d=ImageDraw.Draw(img)
    # rank pill
    x=slide_x(40,110,0.1,tt)
    if x is not None:
        rr(d,[x,40,x+112,92],26,fill=(94,20,201),outline=(255,255,255),width=2)
        star(d,x+30,66,11,(255,211,77)); d.text((x+72,66),f"#{p['rank']}",font=font(30),fill='white',anchor='mm')
    # category+rating pill
    x=slide_x(168,520,0.28,tt)
    if x is not None:
        rr(d,[x,40,x+540,92],26,fill=(10,15,30,238),outline=(255,255,255,60),width=1)
        cf=font(19); cw=tw(d,p['cat'],cf)+36
        grad_pill(img,[x+6,46,x+6+cw,86],(255,176,30),(255,122,0)); d=ImageDraw.Draw(img)
        d.text((x+6+cw/2,66),p['cat'],font=cf,fill='white',anchor='mm')
        sx=x+6+cw+26; stars(d,sx,66,11,p['rating'])
        d.text((sx+5*25,66),f"{p['rating']} {p['count']}",font=font(20),fill=(255,194,28),anchor='lm')
    # channel / subscribe top-right
    sub_start=p['sub_time']
    if tt<sub_start+0.45:
        x=slide_r(965,275,0.3,tt)
        if tt>=sub_start: x=lerp(965,W+30,ease((tt-sub_start)/0.45))
        if x is not None:
            rr(d,[x,40,x+275,96],28,fill=(16,12,46,242),outline=(255,255,255),width=2)
            d.ellipse([x+10,48,x+58,88],fill=(22,99,217))
            d.polygon([(x+28,58),(x+28,78),(x+45,68)],fill='white')
            d.text((x+68,54),'OFFICIAL PICKS',font=font(13),fill=(77,178,255))
            d.text((x+68,82),'SMART PICKS',font=font(25),fill='white',anchor='lm')
    if tt>=sub_start+0.5:
        st=tt-(sub_start+0.5); x=lerp(W+30,940,ease(st/0.45))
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
        y=140+i*66; col=ICON_COLORS[i]
        shadow(img,[x,y,x+w,y+54],12,10,80,5); d=ImageDraw.Draw(img)
        rr(d,[x,y,x+w,y+54],12,fill=(10,15,30,240),outline=(255,255,255,50),width=1)
        d.rounded_rectangle([x,y,x+7,y+54],radius=3,fill=col)
        d.ellipse([x+16,y+9,x+52,y+45],fill=col); draw_icon(d,i,x+34,y+27)
        d.text((x+64,y+27),feat,font=f,fill='white',anchor='lm')
    # name bar
    f=font(29); w=int(tw(d,p['name'],f))+56; x=slide_x(40,w,0.55,tt)
    if x is not None:
        y=596; shadow(img,[x,y,x+w,y+58],12,12,90,6); d=ImageDraw.Draw(img)
        rr(d,[x,y,x+w,y+58],12,fill=(10,15,30,242),outline=(255,255,255,50),width=1)
        d.rounded_rectangle([x+14,y+11,x+20,y+47],radius=3,fill=(28,155,214))
        d.text((x+34,y+29),p['name'],font=f,fill='white',anchor='lm')
    # CTA rises from below
    if tt>=p['cta_time']:
        e=ease((tt-p['cta_time'])/0.55); y=lerp(H+20,664,e)
        t_="Check Description Links for Today's Best Deal & Price"; f=font(20)
        w=int(tw(d,t_,f))+118; x=40
        grad_pill(img,[x,y,x+w,y+46],(255,176,30),(255,122,0)); d=ImageDraw.Draw(img)
        # white bag icon
        d.polygon([(x+22,y+16),(x+40,y+16),(x+42,y+36),(x+20,y+36)],fill='white')
        d.arc([x+25,y+8,x+37,y+20],180,360,fill='white',width=3)
        d.text((x+52,y+23),t_,font=f,fill='white',anchor='lm')
        ax=x+w-30; d.ellipse([ax-16,y+7,ax+16,y+39],outline='white',width=2,fill=(255,255,255,70))
        d.line([(ax-8,y+23),(ax+7,y+23)],fill='white',width=3); d.line([(ax+1,y+16),(ax+8,y+23),(ax+1,y+30)],fill='white',width=3,joint='curve')
    # logo watermark placeholder
    rr(d,[1212,652,1256,696],6,fill=(255,255,255,235))
    d.text((1234,674),'LOGO',font=font(11),fill=(40,40,40),anchor='mm')
    return img

def frame_outro(tt):
    img=Image.new('RGBA',(W,H),(43,122,141,255))
    e=ease(tt/0.65); dy=60*(1-e)
    def fn(im):
        d=ImageDraw.Draw(im); cw,ch=820,250; x0=(W-cw)//2; y0=(H-ch)//2+dy
        shadow(im,[x0,y0,x0+cw,y0+ch],18)
        rr(d,[x0,y0,x0+cw,y0+ch],18,fill=(10,15,30,245),outline=(255,255,255),width=2)
        t='CHECK LINKS IN DESCRIPTION'; f=font(17); pw=tw(d,t,f)+48
        grad_pill(im,[W//2-pw/2,y0+30,W//2+pw/2,y0+64],(143,168,200),(61,111,224))
        d=ImageDraw.Draw(im); d.text((W//2,y0+47),t,font=f,fill='white',anchor='mm')
        lines=['THANKS FOR WATCHING! CHECK THE','LINKS IN DESCRIPTION FOR MORE','DETAILS AND BEST PRICES.']
        for i,l in enumerate(lines): d.text((W//2,y0+112+i*44),l,font=font(33,False),fill='white',anchor='mm')
    overlay_alpha(img,fn,e)
    d=ImageDraw.Draw(img)
    rr(d,[1212,652,1256,696],6,fill=(255,255,255,235)); d.text((1234,674),'LOGO',font=font(11),fill=(40,40,40),anchor='mm')
    return img

# ---------- render video (without chan intro) ----------
def render_segment(name,fn,dur):
    path=os.path.join(BASE,name)
    proc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','19','-preset','medium',path],stdin=subprocess.PIPE)
    n=int(round(dur*FPS))
    for i in range(n):
        img=fn(i/FPS).convert('RGB')
        proc.stdin.write(img.tobytes())
    proc.stdin.close(); proc.wait()
    print(name,'done',dur,flush=True)
    return path

parts=[]
parts.append(render_segment('part_intro.mp4',frame_intro,intro_dur))
# channel intro from Drive file
chan=os.path.join(BASE,'part_chan.mp4')
subprocess.run(['ffmpeg','-y','-v','error','-i',os.path.join(BASE,'channel-intro-original-drive.mp4'),
 '-vf',f'scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,fps={FPS}',
 '-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','19','-preset','medium',chan],check=True)
parts.append(chan)
for p in PRODUCTS:
    parts.append(render_segment(f"part_up{p['rank']}.mp4",lambda tt,p=p:frame_upnext(p,tt),2.3))
    parts.append(render_segment(f"part_seg{p['rank']}.mp4",lambda tt,p=p:frame_seg(p,tt),p['seg_dur']))
parts.append(render_segment('part_outro.mp4',frame_outro,outro_dur))

with open(os.path.join(BASE,'concat.txt'),'w') as f:
    for pth in parts: f.write(f"file '{pth}'\n")
silent=os.path.join(BASE,'silent.mp4')
subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i',os.path.join(BASE,'concat.txt'),'-c','copy',silent],check=True)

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
save_wav(os.path.join(BASE,'mix.wav'),mix)
out=os.path.expanduser('~/workspace/your_files/smart-picks-new-system-demo-2026-12-27.mp4')
subprocess.run(['ffmpeg','-y','-v','error','-i',silent,'-i',os.path.join(BASE,'mix.wav'),
 '-map','0:v','-map','1:a','-c:v','copy','-af','loudnorm=I=-16:TP=-1.5:LRA=11','-c:a','aac','-b:a','160k','-shortest',out],check=True)
print('DONE',out,TOTAL)
json.dump({'total':TOTAL,'scenes':scenes},open(os.path.join(BASE,'timeline.json'),'w'))
