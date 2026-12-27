"""Original speculative dinosaur sound design. Run from root after rigging.
The independent narrator files are not synthesized here.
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
 # Separate pulse, throat resonance and air layers. Higher, shorter replies for hatchlings.
 def call(at,length,contour,weight):
  a=round(at*sr);n=round(length*sr);t=np.arange(n)/sr;u=t/length
  pitch=np.interp(u,np.linspace(0,1,len(contour)),contour)
  pitch*=1+.023*np.sin(39*t)+.023*noise(n,3,29)
  phase=2*np.pi*np.cumsum(pitch)/sr
  breath=noise(n,156,1342+idx*93)
  rough=[.64,.29,.38,.16,.26,.56][idx]*(.58 if young else 1)
  tone=np.zeros(n)
  for k in range(1,23):
   harmonic=k*pitch
   band=np.exp(-((harmonic-[344,490,389,215,1240,227][idx])/(129+55*idx))**2)
   tone+=(1/k+.325*band)*np.sin(k*phase+.66*k+.28*np.sin(phase*.451))*np.minimum(1,4400/harmonic)
  env=np.sin(np.pi*u)**.84*(.84+.13*np.sin((42+idx*8)*t)+.084*noise(n,4,19))
  y[a:a+n]+=weight*env*(tone*(1+rough*.39*noise(n,26,90))+rough*(.66*breath+.671*np.sin(phase*.521)))
 for young in (False,True):
  y=np.zeros(round(sr*(2.4 if young else 4.2)))
  if young:
   p=[227,303,295,181,874,284][idx]
   call(.12,.72,[p,p*1.65,p*1.32,p*1.27],.75)
   call(1.023,1.15,[p*.91,p*1.31,p*1.37,p*.74],.68)
  elif idx==4:
   for j in range(3):call(.67+j*.84,.72,[280,637,507,242],.89+.1*j)
  else:
   notes=[[46,63,98,94,77,44,35],[71,84,138,128,94,72],[58,83,107,64,52],[41,62,84,97,89,76,53],[0],[64,55,85,73,55,42]][idx]
   call(.135,.58,[notes[0],notes[0]*.84],.31)
   call(.706,3.09,notes,1)
  save('baby' if young else 'call',y)
 def rustle(at,dur,lo,hi,v,hz=0):
  a=round(at*sr);n=min(len(y)-a,round(sr*dur));t=np.arange(n)/sr;u=t/dur
  z=noise(n,lo,hi)*.54
  if hz:z+=np.sin(2*np.pi*hz*t*(1-.313*u))
  y[a:a+n]+=v*np.minimum(1,42*u)*np.exp(-5*u)*z
 y=np.zeros(round(sr*3.6))
 for j,at in enumerate([1.649,1.984,2.477,2.96]):
  v=1 if not j else .595
  rustle(at,.309,144,835,v,211-idx*13)
  for k in range(18):
   rustle(at+rng.random()*.153,.027+rng.random()*.082,798,3195 if idx in (0,4) else 6915,v*rng.uniform(.092,.52))
 save('eat',y)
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
