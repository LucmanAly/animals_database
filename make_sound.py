"""Cuts a sound and brings it to the loudness of this library (-19 LUFS, mono mp3). Needs ffmpeg.
python3 make_sound.py IN OUT.mp3 START SECONDS [LOWCUT_HZ]"""
import json, re, subprocess, sys
if len(sys.argv) < 5: sys.exit(__doc__)
src, out, a, n = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]); low = sys.argv[5] if len(sys.argv) > 5 else '60'
f = f'aformat=channel_layouts=mono,highpass=f={low},afade=t=in:d=0.04,afade=t=out:st={n - .25:.3f}:d=0.25'
def loud(path, chain, *cut):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', *cut, '-i', path, '-af', chain + ',ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr; s = r[r.rindex('Summary'):]
    return float(re.search(r'I:\s+(-?[\d.]+) LUFS', s)[1]), float(re.search(r'Peak:\s+(-?[\d.]+) dBFS', s)[1])
cut = ('-ss', str(a), '-t', str(n)); i, p = loud(src, f, *cut); gain = -19 - i
for _ in range(4):  # the limiter keeps sharp steps and bites from clipping; repeat until the loudness fits
    chain = f'{f},volume={gain:.2f}dB,alimiter=limit=0.7:level=false'; subprocess.run(['ffmpeg', '-v', 'error', '-y', *cut, '-i', src, '-af', chain, '-ar', '44100', '-b:a', '96k', '-map_metadata', '-1', out], check=True)
    i, p = loud(out, 'anull'); gain += max(-6, min(6, -19 - i))
    if abs(i + 19) < .5: break
print(f'{out}: {n} s, {i} LUFS, peak {p} dBFS')
