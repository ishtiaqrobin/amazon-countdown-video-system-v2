exec(open('/home/hatch/workspace/ref-design/demo/build_upnext_timing_fix.py').read())
import subprocess
p5,p4=PRODUCTS[0],PRODUCTS[1]
ve=p5['voice_end']; print('voice_end',ve,'seg_dur',p5['seg_dur'])
TAIL=4.0; UP=2.3; HEAD=3.0; TOTALC=TAIL+UP+HEAD
out='/tmp/upnext_fix_silent.mp4'
proc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-vf','scale=1280:720:flags=lanczos','-c:v','libx264','-pix_fmt','yuv420p','-crf','16','-preset','fast',out],stdin=subprocess.PIPE)
for fi in range(int(TOTALC*FPS)):
    t=fi/FPS
    if t<TAIL:
        img=frame_seg(p5,ve-TAIL+t)
    elif t<TAIL+UP:
        ut=t-TAIL
        up=frame_upnext(p4,ut)
        if ut<0.85:  # pills exit over incoming cards; bg crossfade 300ms, no empty blur
            seg=frame_seg(p5,ve+ut)
            img=Image.blend(seg,up,ease(ut/0.3))
        else:
            img=up
    else:
        ht=t-TAIL-UP
        img=frame_seg(p4,ht)
        if ht<0.35:  # original circleopen centred on boundary
            pr=ease((ht+0.35)/0.7)
            img=apply_transition(frame_upnext(p4,UP-1/FPS),img,'circleopen',pr)
    proc.stdin.write(img.convert('RGB').tobytes())
proc.stdin.close(); proc.wait(); print('silent done')
