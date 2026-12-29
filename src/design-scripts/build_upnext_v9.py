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

imgpath=os.path.expanduser('~/workspace/drive-queue/work/chef-knife-set/extracted/chef-knife-set/B0F3X91HKM/B0F3X91HKM_img_0.jpg')
CY,CH=250,220
def render(title_lines,rating_dy):
 img=blurred_bg(imgpath)
 rx,rw=165,215
 wide_shadow(img,[rx,CY,rx+rw,CY+CH],24); grad_rr(img,[rx,CY,rx+rw,CY+CH],24,(150,60,245),(92,16,205))
 gloss(img,[rx,CY,rx+rw,CY+CH],24,34)
 d=SD(img); rr(d,[rx,CY,rx+rw,CY+CH],24,outline=(255,255,255),width=2.5)
 subpx_border(img,[rx+14,CY+14,rx+rw-14,CY+CH-14],16,(255,255,255),0.6)
 d=SD(img)
 cx=rx+rw/2; star(d,cx,CY+44,20,(255,211,77))
 d.text((cx,CY+117),'#4',font=font(62),fill='white',anchor='mm')
 d.text((cx,CY+CH-30),'COUNTDOWN',font=font(17),fill='white',anchor='mm')
 cx0,cw=410,705
 wide_shadow(img,[cx0,CY,cx0+cw,CY+CH],24)
 grad_rr(img,[cx0,CY,cx0+cw,CY+CH],24,(38,48,78),(8,12,26))
 gloss(img,[cx0,CY,cx0+cw,CY+CH],24,34)
 d=SD(img); rr(d,[cx0,CY,cx0+cw,CY+CH],24,outline=(124,80,220),width=1)
 pad,bw=16,188; rr(d,[cx0+pad,CY+pad,cx0+pad+bw,CY+pad+bw],16,fill=(255,255,255))
 th=contain(imgpath,156,156)
 img.paste(th,(int((cx0+pad)*S+(bw*S-th.width)//2),int((CY+pad)*S+(bw*S-th.height)//2)))
 d=SD(img); tx=cx0+pad+bw+26
 d.text((tx,CY+26),'UP NEXT  \u2022  BEST JAPANESE STYLE',font=font(19),fill=(61,185,232))
 for i,tl in enumerate(title_lines): d.text((tx,CY+60+i*38),tl,font=font(30),fill='white')
 # Customer Rating (placeholder preview)
 ry=CY+60+(len(title_lines)-1)*38+30+14+10  # constant 14px gap title bottom->star top
 for i in range(5):
     sx=tx+10+i*23
     star(d,sx,ry,10,(90,98,115))
     if i<4:
         star(d,sx,ry,10,(255,205,60))
     elif i==4:
         # 0.3 partial gold star via clip
         ov=Image.new('RGBA',img.size,(0,0,0,0)); od=SD(ov)
         star(od,sx,ry,10,(255,205,60))
         clip=Image.new('L',img.size,0)
         RD(clip).rectangle([int((sx-10)*S),int((ry-10)*S),int((sx-10+20*0.3)*S),int((ry+10)*S)],fill=255)
         ov.putalpha(Image.composite(ov.split()[3],Image.new('L',img.size,0),clip))
         img.alpha_composite(ov)
 d=SD(img)
 d.text((tx+5*23+11,ry),'4.3/5 Customer Rating',font=font(17,False),fill=(232,237,244),anchor='lm')
 return img
out=os.path.expanduser('~/workspace/your_files'); os.makedirs(out,exist_ok=True)
img=render(['DRGSKL 6-Piece Knife Set','with Bag'],178)
clean=img.convert('RGB').resize((LW,LH),Image.LANCZOS); clean.save(os.path.join(out,'upnext-v9-2line.png'))
img3=render(['DRGSKL 6-Piece Japanese','Knife Set with Storage','Bag and Sharpener'],194)
img3.convert('RGB').resize((LW,LH),Image.LANCZOS).save(os.path.join(out,'upnext-v9-3line.png'))

AF=ImageFont.truetype(FB,15); RED=(255,45,120); CYc=(0,230,230); YL=(255,210,0)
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
def leader(d,x1,y1,x2,y2,text,color=YL,anchor='mm'):
    d.line([(x1,y1),(x2,y2)],fill=color,width=2); d.ellipse([x1-4,y1-4,x1+4,y1+4],fill=color)
    label(d,x2,y2,text,color,anchor)
im=clean.copy(); d=RD(im)
hdim(d,165,380,215,'215'); hdim(d,410,1115,215,'705')
hdim(d,380,410,235,'30',CYc,ly=235)
vdim(d,130,250,470,'220')
vdim(d,1150,250,470,'220',lx=1160,anchor='lm')
hdim(d,0,165,505,'165',CYc); hdim(d,1115,1280,505,'165',CYc)
vdim(d,640,0,250,'250 top',CYc,lx=650,anchor='lm')
vdim(d,640,470,720,'250 bottom',CYc,lx=650,anchor='lm')
hdim(d,426,614,255,'188',CYc,ly=255); vdim(d,624,266,454,'188',CYc,lx=634,anchor='lm')
leader(d,426,360,330,540,'image pad 16 all sides',CYc)
leader(d,520,282,520,580,'thumb max 156x156 · inner pad 16+',CYc)
leader(d,166,266,130,120,'rank r24 · border white 2.5px',YL)
leader(d,179,296,130,165,'inner line inset 14 · r16 · 0.6px',YL)
leader(d,272,294,272,90,'star 40x40 #FFD34D · center y294',YL)
leader(d,272,367,120,620,'#4 text 62 bold · center y367',YL)
leader(d,272,440,300,665,'COUNTDOWN 17 bold · center y440',YL)
leader(d,1114,266,1140,120,'card r24 · border 1px #7C50DC',YL)
leader(d,640,282,900,90,'UP NEXT 19 bold #3DB9E8 · x640 top y276 · moved up 3px more',CYc)
leader(d,640,325,900,140,'title 30 bold · lines top y310/348 · spacing 38',CYc)
leader(d,614,360,640,360,'gap 26',CYc)
leader(d,700,400,900,600,'rating: constant 14px gap below title (2 & 3 line) · stars 20 spacing23 · text 17',CYc)
label(d,640,695,'3D gloss+shadow blur15 alpha170 off14 · rank #963CF5\u2192#5C10CD · card gradient #26304E\u2192#080C1A',YL,'mm')
im.save(os.path.join(out,'upnext-v9-annotated.png'))
print('DONE')
