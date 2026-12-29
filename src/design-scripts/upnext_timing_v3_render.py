exec(open('/home/hatch/workspace/ref-design/demo/build_upnext_timing_v3_base.py').read())
import subprocess
p5,p4=PRODUCTS[0],PRODUCTS[1]
ve=p5['voice_end']
print('voice_end',ve,'seg_dur',p5['seg_dur'])
# Sequential timing v2 (user 2026-12-29): pills exit fully FIRST
# (exit window 690ms: last is CTA delay 140ms + 550ms rise-out),
# then 130ms gap with only product visible, THEN UP NEXT cards enter
# together (500ms). No overlap between pill exit and card entrance.
TAIL=4.0            # seconds of segment before voiceover end
EXIT=0.84            # pill exit 700ms each; last CTA delay 140ms + 700ms
GAP=0.08            # 80ms gap
UP=2.3; HEAD=3.0
CARD_START=TAIL+EXIT+GAP
TOTALC=CARD_START+UP+HEAD
print('clip: voice ends',TAIL,'pills gone',TAIL+EXIT,'cards start',CARD_START,
      'cards arrive',CARD_START+0.5,'total',TOTALC)
out='/tmp/upnext_v3_silent.mp4'
proc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24',
 '-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-vf','scale=1280:720:flags=lanczos',
 '-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-preset','fast',out],
 stdin=subprocess.PIPE)
frozen=None
for fi in range(int(TOTALC*FPS)):
    t=fi/FPS
    if t<CARD_START:
        img=frame_seg(p5,ve-TAIL+t)   # includes pill exit + gap, product only
        frozen=img
    elif t<CARD_START+UP:
        ut=t-CARD_START
        up=frame_upnext(p4,ut)
        if ut<0.3:  # bg crossfade while cards already sliding in
            img=Image.blend(frozen,up,ease(ut/0.3))
        else:
            img=up
    else:
        ht=t-CARD_START-UP
        img=frame_seg(p4,ht)
        if ht<0.35:
            pr=ease((ht+0.35)/0.7)
            img=apply_transition(frame_upnext(p4,UP-1/FPS),img,'circleopen',pr)
    proc.stdin.write(img.convert('RGB').tobytes())
proc.stdin.close(); proc.wait(); print('silent done')

# audio: p5 last line, subscribe ding, whoosh at card start, p4 first line
mix=np.zeros(int(TOTALC*SR)+SR,dtype=np.float32)
def add(start,a,gain=0.95):
    if start<0: a=a[int(-start*SR):]; start=0
    s=int(start*SR); e=min(len(mix),s+len(a)); mix[s:e]+=a[:e-s]*gain
add(TAIL-p5['line_durs'][-1],p5['line_audio'][-1])
def ding():
    n=int(0.9*SR); tt=np.arange(n)/SR
    return ((np.sin(2*np.pi*1568*tt)*0.5+np.sin(2*np.pi*2093*tt)*0.3
             +np.sin(2*np.pi*2637*tt)*0.18)*np.exp(-tt*5)*0.35).astype(np.float32)
def whoosh():
    n=int(0.55*SR); tt=np.arange(n)/SR
    noise=np.random.default_rng(1).standard_normal(n).astype(np.float32)
    out=np.zeros(n,dtype=np.float32); win=np.linspace(60,4,n).astype(int)
    c=np.cumsum(np.insert(noise,0,0))
    for i in range(n):
        a=max(0,i-win[i]); out[i]=(c[i+1]-c[a])/(i+1-a)
    return out*(np.sin(np.pi*tt/0.55)**1.5)*0.5
add(TAIL-3.5,ding(),1.0)          # subscribe activation, 3.5s before voice end
add(CARD_START,whoosh(),1.0)      # UP NEXT start
add(CARD_START+UP+0.25,p4['line_audio'][0])
save_wav('/tmp/upnext_v3_mix.wav',mix)
final=os.path.expanduser('~/workspace/your_files/upnext-timing-v3.mp4')
subprocess.run(['ffmpeg','-y','-v','error','-i',out,'-i','/tmp/upnext_v3_mix.wav',
 '-map','0:v','-map','1:a','-c:v','copy','-af','loudnorm=I=-16:TP=-1.5:LRA=11',
 '-c:a','aac','-b:a','160k','-shortest',final],check=True)
print('DONE',final)
