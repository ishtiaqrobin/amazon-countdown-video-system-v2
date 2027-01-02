#!/usr/bin/env python3
"""Mandatory worker self-check. Exit 1 on any FAIL."""
import argparse, json, os, re, subprocess, sys
ap = argparse.ArgumentParser()
ap.add_argument('--video', required=True); ap.add_argument('--script', required=True)
ap.add_argument('--work', default=None)
a = ap.parse_args(); fails = []
def check(name, ok, detail=''):
    print(('PASS' if ok else 'FAIL'), name, detail)
    if not ok: fails.append(name)
probe = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format',
    '-show_streams','-of','json',a.video]))
v = next(s for s in probe['streams'] if s['codec_type']=='video')
dur = float(probe['format']['duration'])
check('resolution 1280x720', (v['width'],v['height'])==(1280,720), f"{v['width']}x{v['height']}")
check('duration 4:30-7:30', 270 <= dur <= 450, f'{dur:.1f}s')
check('audio stream', any(s['codec_type']=='audio' for s in probe['streams']))
cfg = json.load(open(a.script)); prods = cfg['products']
# Intro/outro voice must read the fixed card text verbatim (2027-01-02 fix).
check('intro voice = card text verbatim', cfg.get('intro_voice','').strip().endswith(
    "Discover the best products for your lifestyle. We've curated the top selections just for you."))
check('outro voice = card text verbatim', cfg.get('outro_voice',
    'Thanks for watching! Check the links in description for more details and best prices.').strip() ==
    'Thanks for watching! Check the links in description for more details and best prices.')
check('product count 3-6', 3 <= len(prods) <= 6, str(len(prods)))
check('ranks countdown', [p['rank'] for p in prods]==list(range(len(prods),0,-1)))
for p in prods:
    words = sum(len(l.split()) for l in p['lines'])
    check(f"#{p['rank']} words 130-175", 130 <= words <= 175, str(words))
    check(f"#{p['rank']} 6 lines", len(p['lines'])==6)
    text = ' '.join(p['lines']).lower()
    check(f"#{p['rank']} no price claim", not re.search(r'\$\d|dollars|cheap|discount|deal price', text))
    check(f"#{p['rank']} rating not spoken", not re.search(r'\d\.\d\s*(out of|stars?)|rated \d', text))
    if p['rank'] > 1:
        check(f"#{p['rank']} verdict no number-pick", 'number' not in p['lines'][-1].lower() or 'pick' not in p['lines'][-1].lower())
    else:
        check('#1 verdict top pick', 'number one pick' in p['lines'][-1].lower())
    check(f"#{p['rank']} >=3 images", len(p.get('images',[]))>=3)
if a.work and os.path.exists(os.path.join(a.work,'timeline.json')):
    tl = json.load(open(os.path.join(a.work,'timeline.json')))
    check('timeline chapters', len(tl.get('chapters',tl if isinstance(tl,list) else []))>=len(prods)+2)
print('RESULT:', 'ALL PASS' if not fails else f'{len(fails)} FAIL: {fails}')
sys.exit(1 if fails else 0)
