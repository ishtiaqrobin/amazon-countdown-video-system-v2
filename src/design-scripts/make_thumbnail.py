import os, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
S=2; W,H=1280*S,720*S
BASE=os.path.expanduser('~/workspace/ref-design/demo')
FB=os.path.join(BASE,'fonts/extras/ttf/Inter-Bold.ttf')
def font(s): return ImageFont.truetype(FB,int(s*S))
img_path=os.path.expanduser('~/workspace/drive-queue/work/air-fryer-toaster-oven-combo/extracted/air-fryer-toaster-oven-combo/B0GVVJZDQV/B0GVVJZDQV_img_0.jpg')
bg=Image.open(img_path).convert('RGB')
sc=max(W/bg.width,H/bg.height); bg=bg.resize((int(bg.width*sc)+1,int(bg.height*sc)+1),Image.LANCZOS)
x=(bg.width-W)//2; y=(bg.height-H)//2
bg=bg.crop((x,y,x+W,y+H)).filter(ImageFilter.GaussianBlur(18*S))
bg=ImageEnhance.Brightness(bg).enhance(0.45).convert('RGBA')
d=ImageDraw.Draw(bg)
# product image right, white card
prod=Image.open(img_path).convert('RGB')
sc=min(520*S/prod.width,560*S/prod.height); prod=prod.resize((int(prod.width*sc),int(prod.height*sc)),Image.LANCZOS)
px,py=W-60*S-prod.width,(H-prod.height)//2
sh=Image.new('RGBA',(W,H),(0,0,0,0)); ImageDraw.Draw(sh).rounded_rectangle([px-14*S,py-14*S,px+prod.width+14*S,py+prod.height+14*S],radius=24*S,fill=(0,0,0,140))
bg.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16*S)))
d=ImageDraw.Draw(bg)
d.rounded_rectangle([px-14*S,py-14*S,px+prod.width+14*S,py+prod.height+14*S],radius=24*S,fill='white')
bg.paste(prod,(px,py)); d=ImageDraw.Draw(bg)
# pill
t="2027 BUYER'S GUIDE"; f=font(30); tw=d.textlength(t,font=f)
d.rounded_rectangle([56*S,64*S,56*S+tw+56*S,64*S+58*S],radius=29*S,fill=(28,160,210))
d.text((56*S+(tw+56*S)/2,64*S+29*S),t,font=f,fill='white',anchor='mm')
# title
for i,(line,col) in enumerate([('3 BEST',(255,255,255)),('KITCHEN',(50,228,244)),('GADGETS',(50,228,244)),('2027',(255,196,0))]):
    d.text((56*S,(170+i*104)*S),line,font=font(96),fill=col,stroke_width=3*S,stroke_fill=(0,0,0))
# gold #1 badge
cx,cy=px-30*S,py-6*S; r=64*S
d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=(245,185,33),outline='white',width=5*S)
d.text((cx,cy-16*S),'#1',font=font(52),fill='white',anchor='mm')
d.text((cx,cy+34*S),'TOP PICK',font=font(20),fill='white',anchor='mm')
out=os.path.expanduser('~/workspace/your_files/smart-picks-new-system-demo-v2-thumbnail.jpg')
bg.convert('RGB').resize((1280,720),Image.LANCZOS).save(out,quality=92)
print(out)
