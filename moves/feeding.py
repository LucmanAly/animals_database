"""Create bite-synchronised illustrative effects. Original synthesis, no samples.
Run from the database root after rigging/refine.py. Requires scipy and FFmpeg.
"""
from pathlib import Path
import subprocess, json, tempfile, re
import numpy as np
from scipy.signal import butter,sosfilt
from scipy.io.wavfile import write
rate=44100
def event(track,t,dur,lo,hi,level,rng,tone=None):
    size=int(dur*rate)
    start=round(t*rate)
    u=np.arange(size)/size
    if tone:
        sig=np.sin(2*np.pi*np.cumsum(lo*(hi/lo)**u)/rate)*np.sin(np.pi*u)**1.5
    else:
        raw=rng.normal(size=size)
        sig=sosfilt(butter(2,[lo,hi],fs=rate,btype='bandpass',output='sos'),raw)
        sig/=max(.001,np.std(sig))
        sig*=np.minimum(u*21,1)*np.exp(-4*u)*(1-u)
    track[start:start+size]+=level*sig

labels={'fish':'Water swish and gulp','egg':'Soft swallow','beetle':'Small crisp bite','seed':'Beak taps and seeds','grass':'Plant tug','fruit':'Soft fruit nip','shrimp':'Water flick and gulp','krill':'Water filtering','moth':'Wing flutter and catch','flower':'Nectar sip','leaf':'Leaf tear and chewing','clam':'Shell tap and suction'}

def make(row,folder):
    name=row['id']
    clip=json.loads(Path(row['motions']['eat']['file']).read_text())
    meal=clip['meal'];kind=meal['kind'];contact=meal['at']*clip['seconds']
    rng=np.random.default_rng(700+sum(map(ord,name)))
    track=np.zeros(round(rate*clip['seconds']))
    def cue(dt,*args,tone=False):event(track,contact+dt,*args,rng,tone)
    if kind in ('fish','shrimp','clam','krill') or name in ('turtle','redcrab'):
        cue(-.174,.64,134,1011,.29)
        if kind=='clam':
            cue(.008,.067,800,3280,.78);cue(.089,.081,840,3160,.48)
        if kind=='krill':cue(.12,1.14,76,477,.61)
        else:
            cue(.032,.364,124,662,.55)
            cue(.088,.247,246,97,.41,tone=True)
        for _ in range(30):
            f=rng.uniform(256,1204)
            cue(rng.uniform(.012,.671),rng.uniform(.032,.083),f,f*1.38,.113,tone=True)
    elif kind=='flower':
        for i in range(3):
            cue(.072+i*.24,.244,940,2810,.17)
            cue(.104+i*.24,.122,473,311,.07,tone=True)
        cue(-.192,.53,470,3470,.081)
    elif kind=='egg':
        cue(.021,.768,163,884,.29)
        cue(.33,.341,237,85,.26,tone=True)
    else:
        if kind=='moth':
            for i in range(6):cue(-.45+.072*i,.096,1189,4140,.144)
        for i in range(3):
            dt=.023+i*.435
            cue(dt,.099,114,742,.49/(1+i))
            for j in range(13 if kind=='leaf' else 7):
                cue(dt+rng.uniform(0,.188),rng.uniform(.023,.081),882,4880,rng.uniform(.068,.332)/(1+i))
            if kind=='seed':cue(dt,.044,616,405,.32,tone=True)
    raw=folder/'sound.wav'
    write(raw,rate,(.78*track/max(abs(track))).astype('f4'))
    slot=row['sounds']['eat']
    def level(path):
        res=subprocess.run(['ffmpeg','-nostats','-i',str(path),'-af','ebur128','-f','null','-'],capture_output=True,check=True)
        return float(re.findall(r'I:\s+(-?[0-9.]+) LUFS',res.stderr.decode())[-1])
    gain=-19-level(raw)
    for _ in range(3):
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(raw),'-af',f'volume={gain}dB,alimiter=limit=0.84:level=false:latency=true','-b:a','128k',slot['file']],check=True)
        lufs=level(slot['file'])
        if abs(lufs+19)<.55:break
        gain+=-19-lufs
    print(name,lufs,flush=True)
    slot.update(seconds=clip['seconds'],what=labels[kind]+' (synthetic effect)',url='https://github.com/LucmanAly/animals_database/blob/remaining-animals/moves/feeding.py',status='draft')

if __name__=='__main__':
    path=Path('catalog.json');data=json.loads(path.read_text())
    with tempfile.TemporaryDirectory() as tmp:
        for row in data['animals']:
            if 5<=row['group']<=8:make(row,Path(tmp))
    path.write_text(json.dumps(data,indent=1,ensure_ascii=False)+'\n')
