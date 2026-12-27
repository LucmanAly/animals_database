"""Generate the 6 grounded actions for a bird. Run python moves/group4.py hen."""
from pathlib import Path
import numpy as np,json,struct,sys
from math import *
from scipy.spatial.transform import Rotation as Rot
DATA={
 # walk/run time, distances, height of foot on swing, body roll, beak tip, feed height
 'hen':(.84,.52,.39,.5,.047,.037,[0,.847,.446],.032),
 'eagle':(1.15,.74,.295,.36,.054,.047,[0,.809,.461],.104),
 'owl':(1.0,.59,.205,.297,.036,.038,[0,.693,.262],.103),
 'parrot':(.86,.61,.183,.241,.042,.071,[.036,.56,.55],.16),
 'penguin':(1.03,.64,.188,.24,.037,.092,[0,.948,.249],.245)}
def mat(x=0,y=0,z=0):return Rot.from_euler('XYZ',[x,y,z]).as_matrix()
def angle(v):return atan2(v[2],v[1])
def norm(x):return (x+pi)%(2*pi)-pi
def clamp(t):return min(1,max(0,t))
def ease(t):
 t=clamp(t);return t*t*(3-2*t)
def pulse(f,c,w):return (1+cos(pi*min(abs(f-c)/w,1)))/2
def skeleton(id):
 with open('test_models/'+id+'.glb','rb') as f:
  n=struct.unpack('<I',f.read(20)[12:16])[0];g=json.loads(f.read(n))
 nodes=g['nodes'];pos={};par={}
 for node in nodes[:-1]:
  key=node['name']
  for ch in node.get('children',[]):par[nodes[ch]['name']]=key
  pos[key]=np.array(node['translation'])+pos.get(par.get(key),0)
 return pos,par
def solve(id,act):
 p,par=skeleton(id);hip=p['body'];neck=p['neck'];head=p['head']
 walk,run,dist,fast,lift,roll,beak,fh=DATA[id]
 seconds=dict(idle=4,walk=walk,run=run,eat=3.6,sleep=3.2,special=4)[act]
 stride=dist if act=='walk' else fast if act=='run' else 0
 keys={k:[] for k in p};moves=[];count=ceil(seconds*24);count+=count%2
 pivot=(p['bird_leg_l']+p['bird_leg_r'])/2
 def eatpose(t):
  # Incline from above the legs. Tuck the neck and tip the bill last.
  b,n,h=np.array(dict(hen=(1.02,.46,-.14),eagle=(.96,.42,-.10),owl=(.81,.40,-.14),parrot=(.73,.44,-.08),penguin=(.99,.46,-.12))[id])*t
  center=pivot+mat(b)@(hip-pivot)+np.array([0,-t*(.094 if id=="hen" else .059),0])
  tip=center+mat(b)@(neck-hip)+mat(b+n)@(head-neck)+mat(b+n+h)@(beak-head)
  return b,n,h,center,tip
 low=0;high=1.0
 for _ in range(28):
  mid=(low+high)/2
  if eatpose(mid)[4][1]>fh:low=mid
  else:high=mid
 if act=='eat':print(id,'reach',round(mid,3),'food',eatpose(mid)[4].round(4))
 for j in range(count+1):
  f=j/count;a=2*pi*f;time=round(f*seconds,5)
  r={k:[0.,0.,0.] for k in p}
  b=yaw=tilt=n=turn=nod=bank=wing=flap=tail=jaw=0
  delta=np.zeros(3)
  if act=='idle':
   b=.013*sin(2*a);n=.024*sin(2*a-.7)
   turn=(.58 if id=='owl' else .32)*(pulse(f,.29,.23)-.76*pulse(f,.72,.18))
   nod=.08*sin(2*a)-.15*pulse(f,.5,.1)
   jaw=.14*(sin(7*a)**2)*pulse(f,.48,.28)
   bank=.09*sin(a);tail=.062*sin(2*a);wing=.029*(1-cos(2*a))
  if stride:
   quick=act=='run';gain=1.24 if quick else 1
   b=(.09 if quick else .02)+.027*sin(2*a);tilt=roll*gain*cos(a)
   delta[1]=-.019*gain-.008*cos(2*a)
   delta[0]=(.039 if id=='penguin' else .013)*cos(a)
   n=(.092 if id in ['hen','parrot'] else .043)*sin(2*a-.53)
   nod=-b-n*.7;bank=-tilt*.73;tail=.077*sin(2*a+.45);turn=.06*sin(a)
   wing=(.17 if id=='penguin' else .052)*gain*(1+.47*sin(2*a))
   flap=.093*sin(a) if id=='penguin' else .037*gain*sin(a)
  if act=='sleep':
   settle=dict(hen=.122,eagle=.06,owl=.052,parrot=.059,penguin=.027)[id]
   delta[1]=-settle+.005*sin(a);b=.065+.012*cos(a)
   turn=(.50 if id in ('parrot','hen') else .37)+.018*sin(a);nod=.375+.03*sin(a);n=.102
   bank=.15;tail=.13 if id!='hen' else -.08
  if act=='eat':
   reach=ease(f/.208)*ease((1-f)/.225)
   # Two quick pecks or bites and a visible swallow.
   t=mid*reach*(1-.18*pulse(f,.36,.118)-.14*pulse(f,.61,.11))
   b,n,nod,center,_=eatpose(t);delta=center-hip
   jaw=.21*sum(pulse(f,c,.068) for c in (.18,.395,.67,.83))
   nod-=.137*pulse(f,.883,.091);tail=-b*.36
  if act=='special':
   s=sin(pi*f)**2
   if id=='hen':
    n=.14*sin(6*a)*s;turn=.45*sin(2*a)*s;tail=.21*s*sin(8*a)
    wing=.19*s*(1+.54*sin(7*a));jaw=.2*s*sin(5*a)**2
   if id=='eagle':
    n=-.13*s;nod=-.37*s+.065*s*sin(3*a);jaw=.255*s*(.69+.31*cos(4*a))
    wing=.13*s;turn=-.32*s;tail=.081*s
   if id=='owl':
    turn=1.25*(pulse(f,.3,.244)-pulse(f,.72,.228));bank=.26*sin(2*a)*s;nod=.18*sin(3*a)*s
   if id=='parrot':
    n=.21*sin(4*a)*s;nod=.137*cos(4*a)*s;bank=.36*s*sin(2*a)
    turn=.46*sin(a)*s;wing=.121*s;tail=.122*cos(4*a)*s;jaw=.19*s*sin(6*a)**2
   if id=='penguin':
    wing=.46*s*(1+.3*sin(5*a));flap=.27*sin(5*a)*s
    tilt=.071*s*sin(2*a);nod=-.23*s;turn=.34*s*sin(a)
  r.update(body=[b,yaw,tilt],neck=[n,.32*turn,0],head=[nod,.68*turn,bank],jaw=[jaw,0,0],tail=[tail,0,0])
  R=mat(*r['body'])
  for side,k in [(1,'l'),(-1,'r')]:
   closed=1 if act=='sleep' else pulse(f,.66,.039) if act in ['idle','special'] else 0
   tx,tz=dict(hen=(.97,.23),owl=(.18,.98),eagle=(.64,.77),parrot=(1,.05),penguin=(.97,.23))[id]
   axis=np.array([tz,0,-side*tx]);axis/=np.linalg.norm(axis)
   r['lid_'+k]=Rot.from_rotvec(1.55*closed*axis).as_euler('XYZ').tolist()
   r['wing_'+k]=[side*flap,-side*wing*.65,side*wing]
   leg,hock,foot=['bird_'+a+'_'+k for a in ('leg','hock','foot')]
   K,H,A=p[leg],p[hock],p[foot]
   dest=A.copy();toe=0
   if stride:
    d=(f+(.5 if side<0 else 0))%1-.5
    u=clamp(d/(.43 if act=='walk' else .495)+.5)
    dest[2]+=stride*(ease(u)-.5-d)
    dest[1]+=lift*(1.36 if act=='run' else 1)*sin(pi*u)**2
    toe=.2*sin(2*pi*u)*sin(pi*u)**2
   # Keep shank and toes in the same sagittal plane while torso rolls.
   rel=dest-(hip+delta+R@(K-hip));v=H-K;w=A-H
   l1,l2,D=[hypot(q[1],q[2]) for q in (v,w,rel)]
   bend=-acos(max(-1,min(1,(D*D-l1*l1-l2*l2)/(2*l1*l2))))
   upper=angle(rel)-atan2(l2*sin(bend),l1+l2*cos(bend))
   theta=norm(upper-angle(v));phi=norm(upper+bend-angle(w))
   r[leg]=Rot.from_matrix(R.T@mat(theta)).as_euler('XYZ').tolist()
   r[hock]=[norm(phi-theta),0,0];r[foot]=[toe-phi,0,0]
  for k in keys:keys[k].append([time]+[round(float(z),5) for z in r[k]])
  moves.append([time]+[round(float(z),6) for z in delta/hip[1]])
 for k,t in keys.items():
  if all(v[1:]==t[0][1:] for v in t):keys[k]=[t[0],t[-1]]
 clip=dict(animal=id,action=act,seconds=seconds,loop=True,bones=keys,move=moves)
 if stride:clip['stride']=round(stride/hip[1],6)
 Path('animals/'+id+'/'+act+'.json').write_text(json.dumps(clip,separators=(',',':'))+'\n')
if __name__=='__main__':
 for id in sys.argv[1:]:
  for act in 'idle walk run eat sleep special'.split():solve(id,act)
