import tempfile,sys,subprocess,json
from pathlib import Path
import numpy as np
from scipy.signal import butter,sosfilt
from scipy.io.wavfile import write
sr=44100
def make(id):
 i=sum(map(ord,id))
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
 folder=Path('animals')/id
 calls=dict(pelican=163,sloth=870,seal=310,walrus=103,whale=154,snake=0)
 babies=dict(ostrich=1860,flamingo=1250,pelican=769,meerkat=2070,sloth=1380,seal=629,sealion=497,walrus=453,dolphin=2730,whale=407,bat=3620)
 for k in ['call','baby','eat','move']:
  extra=id in 'lioness treefrog fireflies seastar angelfish seahorse jellyfish littlefish giantclam anemone coral'.split()
  if extra and k!='move':continue
  dur={'baby':2.2,'call':3.32,'move':3.,'eat':2.86}[k]
  y=np.zeros(round(sr*dur));path=folder/(k+'.mp3')
  if k=='call' and id in ('seal','walrus','whale'):path=folder/'effect.mp3'
  if extra:
   if id in ('lioness','treefrog','fireflies'):
    for t0 in ([.3,.89,1.59,2.34] if id=='lioness' else [1.08,2.604] if id=='treefrog' else [.184,.38,.64,1.59,1.77,1.95]):
     if id!='fireflies':event(t0,.24,bw=(81,436),vol=2.36)
     for j in range(13):event(t0+rng.uniform(0,.18),.079,bw=(941,5500),vol=.16)
   else:
    for t0 in [.06,1,1.92]:
     event(t0,1.39,bw=(76,341+i%370),vol=1.86)
     for j in range(14):
      f0=rng.uniform(240,890)
      event(t0+rng.uniform(0,.69),.092,f0,f0*1.38,vol=.031)
    if id=='giantclam':event(1.81,.148,bw=(212,823),vol=1.96)
  elif k in ('baby','call'):
   base=(calls if k=='call' else babies).get(id)
   if base is None:continue
   for j,t in enumerate([.08,1.33] if k=='call' else [.12,.71,1.29]):
    if not base:
     event(t,1.54,bw=(2600,7100));continue
    p=base*rng.uniform(.92,1.1)
    event(t,min(1.31,(.38 if k=='baby' else .69)*(1.68 if id in ['whale','sloth'] else .84)),p,p*(.67 if j%2 else 1.27),bw=(150,min(7500,base*4+800)),rasp=.08 if id in ('whale','dolphin','sloth') else .75)
  elif k=='move' and id in ('bee','bat','butterfly'):
   for t in np.arange(.05,2.83,.14 if id=='bat' else .21):
    if id=='bee':event(t,.32,222,204,vol=.19)
    event(t,.171,bw=(320,2600),vol=.16)
  elif (id in ('seal','sealion','turtle','dolphin','whale','shark','walrus','octopus','flamingo') or k=='eat' and id=='pelican'):
   for t in [.15,1.21,2.01]:
    event(t,.93,bw=(80,620),vol=2.5)
    if k=='eat':event(t+.12,.18,318,113,vol=.21)
    for j in range(27):
     f=rng.uniform(350,1760)
     event(t+rng.uniform(0,.6),.075,f,f*1.33,vol=.039)
  else:
   cycle=json.loads((folder/'walk.json').read_text())['seconds']
   for t in (np.arange(.1,dur-.15,cycle/2) if k=='move' else [.49,1.37,2.16]):
    event(t,.18,bw=(79,390+i%700),vol=1.45 if k=='move' else .62)
    for j in range(18):
     event(t+rng.uniform(0,.18),.052,bw=(950,5500),vol=rng.uniform(.13,.24))
    if k=='eat':event(t+.03,.069,428+i%600,266,vol=.12)
  with tempfile.TemporaryDirectory() as tmp:
   raw=tmp+'/effect.wav';write(raw,sr,(y/max(abs(y))*.81).astype('f4'))
   subprocess.run(['ffmpeg','-loglevel','error','-y','-i',raw,'-af','loudnorm=I=-19:TP=-2:LRA=7','-ar','44100','-b:a','128k',str(path)],check=True)
if __name__=='__main__':
 for id in sys.argv[1:]:make(id)
