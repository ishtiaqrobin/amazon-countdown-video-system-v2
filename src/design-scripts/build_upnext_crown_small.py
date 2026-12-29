#!/usr/bin/env python3
import os,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter,ImageEnhance
W,H,S,LW,LH=2560,1440,2,1280,720
FB=os.path.expanduser('~/workspace/ref-design/demo/fonts/extras/ttf/Inter-Bold.ttf')
FR=os.path.expanduser('~/workspace/ref-design/demo/fonts/extras/ttf/Inter-Regular.ttf')
def font(s,b=True): return ImageFont.truetype(FB if b else FR,int(s*S))
RD=ImageDraw.Draw
class SD:
    def __init__(s,im): s.d=RD(im)
    def rounded_rectangle(s,box,radius=0,**kw):
        if 'width' in kw: kw['width']=max(1,int(round(kw['width']*S)))
        s.d.rounded_rectangle([v*S for v in box],radius=radius*S,**kw)
    def ellipse(s,box,**kw): s.d.ellipse([v*S for v in box],**kw)
    def polygon(s,pts,**kw): s.d.polygon([(x*S,y*S) for x,y in pts],**kw)
    def text(s,xy,t,**kw): s.d.text((xy[0]*S,xy[1]*S),t,**kw)
    def textlength(s,t,font=None): return s.d.textlength(t,font=font)/S
def rr(d,box,r,**kw): d.rounded_rectangle(box,radius=r,**kw)
def star(d,cx,cy,r,fill):
    pts=[]
    for i in range(10):
        a=-math.pi/2+i*math.pi/5; rad=r if i%2==0 else r*0.45
        pts.append((cx+rad*math.cos(a),cy+rad*math.sin(a)))
    d.polygon(pts,fill=fill)
def stars_row(img,d,x,y,r,rating):
    for i in range(5):
        cx=x+i*23
        star(d,cx,y,r,(90,100,120))
        frac=max(0.0,min(1.0,float(rating)-i))
        if frac<=0: continue
        ov=Image.new('RGBA',img.size,(0,0,0,0)); od=SD(ov)
        star(od,cx,y,r,(255,196,0))
        if frac<1:
            # erase right part of overlay
            x0=int((cx-r+2*r*frac)*S)
            ov.paste((0,0,0,0),(x0,int((y-r-1)*S),int((cx+r+1)*S),int((y+r+1)*S)))
        img.alpha_composite(ov)
def shadow(img,box,r=16,blur=14,alpha=110,off=8):
    m=int((blur*3+4)*S)
    x0,y0=int(box[0]*S)-m,int((box[1]+off)*S)-m
    x1,y1=int(box[2]*S)+m,int((box[3]+off)*S)+m
    s=Image.new('RGBA',(x1-x0,y1-y0),(0,0,0,0))
    RD(s).rounded_rectangle([m,m,x1-x0-m,y1-y0-m],radius=r*S,fill=(0,0,0,alpha))
    img.alpha_composite(s.filter(ImageFilter.GaussianBlur(blur*S)),(x0,y0))
def grad_rr(img,box,r,c1,c2):
    x0,y0,x1,y1=[int(v*S) for v in box]; w,h=x1-x0,y1-y0
    xs=np.linspace(0,1,h); g=np.zeros((h,w,3),dtype=np.uint8)
    for j in range(3): g[:,:,j]=(c1[j]+(c2[j]-c1[j])*xs).astype(np.uint8)[:,None]
    m=Image.new('L',(w,h),0); RD(m).rounded_rectangle([0,0,w-1,h-1],radius=int(r*S),fill=255)
    img.paste(Image.fromarray(g),(x0,y0),m)

def wide_shadow(img,box,r):
    blur,alpha,off=15,170,14; m=int((blur*3+4)*S)
    x0,y0=int((box[0]+6)*S)-m,int((box[1]+off)*S)-m
    x1,y1=int((box[2]+6)*S)+m,int((box[3]+off)*S)+m
    cx0,cy0=max(0,x0),max(0,y0); cx1,cy1=min(W,x1),min(H,y1)
    sh=Image.new('RGBA',(x1-x0,y1-y0),(0,0,0,0))
    RD(sh).rounded_rectangle([m,m,x1-x0-m,y1-y0-m],radius=r*S,fill=(0,0,0,alpha))
    sh=sh.filter(ImageFilter.GaussianBlur(blur*S))
    img.alpha_composite(sh.crop((cx0-x0,cy0-y0,cx1-x0,cy1-y0)),(cx0,cy0))
def gloss(img,box,r,strength=34):
    x0,y0,x1,y1=[int(v*S) for v in box]; w,h=x1-x0,y1-y0
    t=np.linspace(0,1,h)[:,None]
    a=(np.clip(1-t*2.2,0,1)**1.5*strength).astype(np.uint8)
    g=np.zeros((h,w,4),dtype=np.uint8); g[:,:,:3]=255; g[:,:,3]=a
    m=Image.new('L',(w,h),0); RD(m).rounded_rectangle([0,0,w-1,h-1],radius=int(r*S),fill=255)
    layer=Image.fromarray(g)
    la=np.array(layer)[:,:,3].astype(int)*np.array(m).astype(int)//255
    layer.putalpha(Image.fromarray(la.astype(np.uint8)))
    img.alpha_composite(layer,(x0,y0))
def subpx_border(img,box,r,color,bw):
    ov=Image.new('RGBA',img.size,(0,0,0,0))
    SD(ov).rounded_rectangle(box,radius=r,outline=color+(int(255*bw),),width=1)
    img.alpha_composite(ov)
def blurred_bg(path,dark=0.5,blur=30):
    im=Image.open(path).convert('RGB'); sc=max(W/im.width,H/im.height)
    im=im.resize((int(im.width*sc)+1,int(im.height*sc)+1),Image.LANCZOS)
    x,y=(im.width-W)//2,(im.height-H)//2
    im=im.crop((x,y,x+W,y+H)).filter(ImageFilter.GaussianBlur(blur*S))
    return ImageEnhance.Brightness(im).enhance(dark).convert('RGBA')
def contain(path,bw,bh):
    im=Image.open(path).convert('RGB'); s=min(bw*S/im.width,bh*S/im.height)
    return im.resize((max(1,int(im.width*s)),max(1,int(im.height*s))),Image.LANCZOS)

imgpath=os.path.expanduser('~/workspace/ref-design/ziplock/ziplock-bag-organizer/B0H9RC8PWB/B0H9RC8PWB_img_0.jpg')
CY,CH=250,220
def render(title_lines,rating_dy):
 img=blurred_bg(imgpath)
 rx,rw=165,215
 wide_shadow(img,[rx,CY,rx+rw,CY+CH],24); grad_rr(img,[rx,CY,rx+rw,CY+CH],24,(150,60,245),(92,16,205))
 gloss(img,[rx,CY,rx+rw,CY+CH],24,34)
 d=SD(img); rr(d,[rx,CY,rx+rw,CY+CH],24,outline=(255,255,255),width=2.5)
 subpx_border(img,[rx+14,CY+14,rx+rw-14,CY+CH-14],16,(255,255,255),0.6)
 d=SD(img)
 cx=rx+rw/2
 # crown 46px wide (was 60px), centered at CY+41
 sc=46/60; base=CY+41
 pts=[(cx-30*sc,base+21*sc),(cx-30*sc,base-13*sc),(cx-11*sc,base+5*sc),(cx,base-21*sc),(cx+11*sc,base+5*sc),(cx+30*sc,base-13*sc),(cx+30*sc,base+21*sc)]
 d.polygon(pts,fill=(255,196,0))
 for dx,dy in ((-30,-17),(0,-25),(30,-17)): d.ellipse([cx+dx*sc-3,CY+41+dy*sc-3,cx+dx*sc+3,CY+41+dy*sc+3],fill=(255,196,0))
 d.text((cx,CY+117),'#1',font=font(62),fill='white',anchor='mm')
 d.text((cx,CY+CH-30),'TOP PICK',font=font(17),fill=(255,211,77),anchor='mm')
 cx0,cw=410,705
 wide_shadow(img,[cx0,CY,cx0+cw,CY+CH],24)
 grad_rr(img,[cx0,CY,cx0+cw,CY+CH],24,(38,48,78),(8,12,26))
 gloss(img,[cx0,CY,cx0+cw,CY+CH],24,34)
 d=SD(img); rr(d,[cx0,CY,cx0+cw,CY+CH],24,outline=(124,80,220),width=1)
 pad,bw=16,188; rr(d,[cx0+pad,CY+pad,cx0+pad+bw,CY+pad+bw],16,fill=(255,255,255))
 th=contain(imgpath,156,156)
 img.paste(th,(int((cx0+pad)*S+(bw*S-th.width)//2),int((CY+pad)*S+(bw*S-th.height)//2)))
 d=SD(img); tx=cx0+pad+bw+26
 d.text((tx,CY+26),'OUR #1 PICK  \u2022  BEST BAMBOO',font=font(19),fill=(255,194,28))
 for i,tl in enumerate(title_lines): d.text((tx,CY+60+i*38),tl,font=font(30),fill='white')
 # Customer rating (restored, upnext v9: stars 20px spacing23, text 17px)
 ry=CY+60+(len(title_lines)-1)*38+30+14+10
 stars_row(img,d,tx+10,ry,10,4.7); d=SD(img)
 d.text((tx+10+5*23+8,ry),'4.7/5 Customer Rating',font=font(17,b=False),fill=(232,237,244),anchor='lm')
 return img
out=os.path.expanduser('~/workspace/your_files'); os.makedirs(out,exist_ok=True)
img=render(['MapleGrace 5-Pack Bamboo','Bag & Wrap Organizer'],178)
clean=img.convert('RGB').resize((LW,LH),Image.LANCZOS); clean.save(os.path.join(out,'upnext-crown-small.png'))
print('DONE')

print('DONE rating')
