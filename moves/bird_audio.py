"""Generate original illustrative chick, food and step effects. No sampled calls.
Run from repo root, e.g. python moves/bird_audio.py hen
"""
import tempfile,sys,subprocess,json
from pathlib import Path
import numpy as np
from scipy.signal import butter,sosfilt
from scipy.io.wavfile import write
sr=44100
def make(id):
 i='hen eagle owl parrot penguin'.split().index(id)
 rng=np.random.default_rng(427+i)
 def event(t,d,pitch=0,end=0,bw=(350,3600),vol=1,rasp=0):
  a=round(t*sr);n=min(round(d*sr),len(y)-a)
  if n<1:return
  u=np.arange(n)/n
  noise=sosfilt(butter(2,bw,'bandpass',fs=sr,output='sos'),rng.normal(size=n))
  if pitch:
   f=pitch+(end-pitch)*u+pitch*(.11*np.sin(u*3.14159)+.012*np.sin(29*u))
   phi=np.cumsum(f)*6.283185/sr
   sig=np.sin(phi)+.17*np.sin(2*phi)+.08*np.sin(3*phi)+noise*rasp
   env=(np.sin(u*np.pi)**1.3)*(1+.09*np.sin(u*42))
  else:
   env=np.minimum(1,u*19)*np.exp(-u*4)*(1-u)
   sig=noise
  y[a:a+n]+=vol*sig*env
 with tempfile.TemporaryDirectory() as tmp:
  for k in ('baby','eat','move'):
   dur={'baby':2.05,'eat':3.15,'move':2.65}[k]
   y=np.zeros(round(sr*dur))
   if k=='baby':
    base=[2450,1110,735,1560,1850][i]
    for j,t in enumerate([[.1,.32,.72,.97,1.3,1.57],[.09,.59,1.23],[.08,.73,1.38],[.08,.33,.72,1.18,1.41],[.1,.48,.92,1.4]][i]):
     p=base*rng.uniform(.91,1.09)
     event(t,[.145,.34,.39,.18,.26][i],p,p*[.78,1.32,.71,1.25,.86][i],vol=rng.uniform(.64,1.),rasp=[.09,.51,.28,.46,.26][i])
   elif k=='move':
    cycle=json.loads(Path('animals/'+id+'/walk.json').read_text())['seconds']
    for t in np.arange(.17,dur-.17,cycle*.5):
     event(t,.14,bw=(92,530),vol=1.5)
     event(t+.012,.19,bw=[(1100,6000),(350,3800),(500,2300),(1200,4100),(220,2000)][i],vol=.35)
     for _ in range(12):event(t+rng.uniform(0,.109),.021,bw=(950,6000),vol=.075)
     if i==3:event(t,.051,480,340,vol=.16)
   else:
    for t in [.73,1.56,2.52]:
     event(t,.087,bw=(200,1750),vol=1)
     if i in (1,4):
      event(t+.05,.19,360+40*i,128,vol=.15)
      event(t+.09,.29,bw=(190,970),vol=.7)
     else:
      for j in range([5,0,9,12,0][i]):
       event(t+rng.uniform(0,.144),.025,bw=(1300,6800),vol=.23)
      event(t+.022,.07,[855,0,950,521,0][i],300,vol=.132)
   path=tmp+'/track.wav';write(path,sr,(y/max(abs(y))*.84).astype('f4'))
   subprocess.run([sys.executable,'make_sound.py',path,f'animals/{id}/{k}.mp3','0',str(dur)],check=True)
if __name__=='__main__':
 for id in sys.argv[1:]:make(id)
