"""Original speculative dinosaur sound design. Run from root after rigging.
Keep the separate AI-generated call, baby and narration files.
"""
from pathlib import Path
import json,subprocess
import numpy as np
from scipy.signal import butter,sosfilt
sr=44100
def sound(id,idx):
 rng=np.random.default_rng(886+idx)
 folder=Path('animals')/id
 def noise(n,lo,hi):
  z=sosfilt(butter(2,[lo,hi],btype='bandpass',output='sos',fs=sr),rng.normal(size=n))
  return z/np.std(z)
 def save(k,y):
  y=np.tanh(2.1*y/max(abs(y)))
  subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(sr),'-ac','1','-i','-','-af','loudnorm=I=-20:TP=-2:LRA=9','-ar',str(sr),'-b:a','128k',str(folder/(k+'.mp3'))],input=y.astype('<f4').tobytes(),check=True)
 def rustle(at,dur,lo,hi,v,hz=0):
  a=round(at*sr);n=min(len(y)-a,round(sr*dur));t=np.arange(n)/sr;u=t/dur
  z=noise(n,lo,hi)*.54
  if hz:z+=np.sin(2*np.pi*hz*t*(1-.313*u))
  y[a:a+n]+=v*np.minimum(1,42*u)*np.exp(-5*u)*z
 # Break a bite into little fractures, followed by softer chews and a swallow.
 meat=id in ('trex','velociraptor')
 y=np.zeros(round(sr*3.6))
 def wet(t,d,f,vol):
  u=np.arange(round(sr*d))/(sr*d)
  a=round(sr*t)
  y[a:a+len(u)]+=vol*np.sin(np.pi*u)**2*np.sin(2*np.pi*d*f*(u+.38*u*u))
 rustle(1.492,.45,512,3115 if meat else 5913,.055)
 for j,at in enumerate([1.656,2.056,2.571,3.026]):
  v=[1,.62,.51,.31][j]
  if not meat:
   rustle(at-.03,.323,1142,6180,v*.131)
  for k in range(42 if not meat else 23):
   dt=rng.random()**1.46*.184
   lo=rng.uniform(970,1940) if not meat else rng.uniform(290,964)
   rustle(at+dt,rng.uniform(.008,.05),lo,lo*rng.uniform(1.9,3.5),v*rng.uniform(.045,.184))
  for k in range(13 if meat else 6):
   wet(at+rng.random()*.198,rng.uniform(.012,.042),rng.uniform(340,1604),rng.uniform(.028,.081)*v)
  rustle(at+.068,.254,183,718,v*.103)
 wet(3.155,.129,131,.026)
 rustle(3.102,.345,88,385,.051)
 save('eat',y)
 rng=np.random.default_rng(1841+idx)
 period=json.loads((folder/'walk.json').read_text())['seconds']
 y=np.zeros(round(sr*period*2))
 for t in np.arange(0,period*2-.001,period/(2 if idx in (0,4) else 4)):
  hz=[75,91,88,58,186,81][idx]
  rustle(t,.4,42,219,.86+rng.random()*.36,hz)
  rustle(t+.01,.192,360,1930,.28)
  rustle(t+.068,.205,919,4210,.089)
 save('move',y)
if __name__=='__main__':
 for j,id in enumerate('trex triceratops stegosaurus brachiosaurus velociraptor ankylosaurus'.split()):sound(id,j)
