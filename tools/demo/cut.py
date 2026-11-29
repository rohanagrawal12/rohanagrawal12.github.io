# Cuts the 30 second demo (arg "30") or the full demo (arg "full") from the master video.
# The SEG30 table sets how long each step lasts, to line up with the voiceover in docs/explainer-video-prompt.md.
# Usage: python3 tools/demo/cut.py FRAMES_DIR master.mp4 30 assets/bulletin-demo-30s.mp4
import json, subprocess, sys
d, master, which, out = sys.argv[1:5]
S = json.load(open(f'{d}/stamps.json')); t0 = S['stamps'][0]
M = {m['name']: m['t'] - t0 for m in S['marks']}
# (from mark, to mark, target seconds, mode)
SEG30 = [
 ('quiz1','quiz2',4.40,'speed'), ('quiz2','quiz3',2.80,'speed'), ('quiz3','quiz4',1.20,'speed'), ('quiz4','loading',1.30,'speed'),
 ('loading','results',0.80,'speed'), ('results','home_scroll',1.00,'speed'), ('home_scroll','home_up',2.20,'speed'), ('home_up','school',0.60,'speed'),
 ('school','community',1.30,'speed'), ('community','explore_tab',1.20,'speed'), ('explore_tab','school_again',1.10,'speed'),
 ('school_again','scroll_down',0.50,'speed'), ('scroll_down','scroll_up',1.40,'speed'), ('scroll_up','card_explore_click',0.70,'speed'),
 ('card_explore_click','card_open',1.10,'speed'), ('card_open','save_click',4.00,'speed'),
 ('save_click','myact_click',1.40,'speed'), ('myact_click','myact',1.00,'speed'), ('myact','end',2.40,'speed'),
]
SEG_FULL = [
 ('welcome','account',2.80,'speed'), ('account','prompt',1.60,'speed'), ('prompt','quiz1',1.00,'speed'),
 ('quiz1','quiz2',5.00,'speed'), ('quiz2','quiz3',5.60,'speed'), ('quiz3','quiz4',3.00,'speed'), ('quiz4','loading',2.60,'speed'),
 ('loading','results',None,'speed'), ('results','home_scroll',None,'speed'), ('home_scroll','home_up',2.40,'speed'), ('home_up','school',None,'speed'),
 ('school','community',2.20,'speed'), ('community','explore_tab',2.00,'speed'), ('explore_tab','school_again',1.90,'speed'),
 ('school_again','scroll_down',None,'speed'), ('scroll_down','scroll_up',2.20,'speed'), ('scroll_up','card_explore_click',None,'speed'),
 ('card_explore_click','card_open',None,'speed'), ('card_open','save_click',4.00,'speed'),
 ('save_click','myact_click',None,'speed'), ('myact_click','myact',None,'speed'), ('myact','end',3.00,'speed'),
]
SEGS = SEG30 if which == '30' else SEG_FULL
# Each piece is cut and sped up in its own ffmpeg run (one pass over a long master with 20 pieces runs out of memory),
# then the pieces are joined and encoded once more at the final quality.
import os, tempfile
work = tempfile.mkdtemp(prefix='cut-', dir=os.path.dirname(os.path.abspath(out)))
files = []; total = 0
for i, (a, b, T, mode) in enumerate(SEGS):
    s, e = M[a], M[b]; N = e - s
    if T is None: T = N
    if mode == 'hold' and T >= N:
        vf = f"setpts=PTS-STARTPTS,fps=25,tpad=stop_mode=clone:stop_duration={T-N:.3f}"
        f = 1.0
    else:
        f = N / T
        vf = f"setpts=(PTS-STARTPTS)/{f:.5f},fps=25"
    total += T
    print(f"{a:>20s} -> {b:<20s} natural {N:5.2f}s  target {T:5.2f}s  speed x{f:4.2f}")
    piece = f'{work}/p{i:02d}.mp4'
    subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-ss', f'{s:.3f}', '-t', f'{N:.3f}', '-i', master,
                    '-vf', vf, '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '10', '-pix_fmt', 'yuv420p', '-r', '25', piece], check=True)
    files.append(piece)
print('planned length', round(total, 2), 's')
open(f'{work}/list.txt', 'w').write(''.join(f"file '{p}'\n" for p in files))
cmd = ['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', f'{work}/list.txt',
       '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-pix_fmt', 'yuv420p', '-r', '25',
       '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
       '-movflags', '+faststart', '-an', out]
subprocess.run(cmd, check=True)
import shutil; shutil.rmtree(work)
print('written', out)
