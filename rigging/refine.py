"""Refine the group 5–8 rigs and in-place clips. Run from the repository root.
The shipped GLBs can be used directly. No external data is required.
"""
from pathlib import Path
from math import pi, sin, cos, atan2, acos, hypot
import json
import numpy as np
from scipy.spatial.transform import Rotation
from wild import load, export, smooth, sides

A=np.array
TAU=2*pi
groups=json.loads(Path('catalog.json').read_text())['animals'][20:40]
birds={'ostrich','pelican','flamingo'}
flight={'bee','butterfly','bat'}
walking=birds|{'meerkat','tortoise','sloth','hermit','redcrab'}
def read(id):
 g,d,idx,tex=load('test_models/'+id+'.glb')
 parents={j:n['name'] for n in g['nodes'] for j in n.get('children',[])}
 B={}
 for i,n in enumerate(g['nodes'][:-1]):
  par=parents.get(i)
  B[n['name']]=(par,A(n['translation'])+(B[par][1] if par else 0))
 return B,g,d,idx,tex

def rig(id):
 B,g,d,idx,tex=read(id)
 p=d['POSITION'];x,y,z=p.T;names=list(B)
 if any(k.startswith(('tip_','ankle_','grip_','shin_')) for k in B):return B
 w={k:np.sum(d['WEIGHTS_0']*(d['JOINTS_0']==i),axis=1) for i,k in enumerate(names)}
 def split(k,par,pos,f):
  B[k]=(par,A(pos));w[k]=f*w[par];w[par]-=w[k]
 for s,k in sides:
  if id in flight:
   if id=='bat':
    split('tip_'+k,'wrist_'+k,[s*.343,.235,.057],smooth(.271,.48,x*s))
   else:
    b='wing_'+k
    span=smooth(.19,.455,x*s)
    split('tip_'+k,b,[s*.244,.405 if id=='bee' else .063,-.048],span)
    for name in (b,'tip_'+k):
     split('trailing_'+name,name,B[name][1],smooth(.063,-.235,z))
  if id=='tortoise':
   for l,direction in [('front',1),('back',-1)]:
    knee='shin_'+l+k
    split(knee,l+'_leg_'+k,[s*.246,.108,direction*.207],smooth(.161,.074,y))
    split('ankle_'+l+k,knee,[s*.26,.048,direction*.304],smooth(.092,.055,y))
  if id=='meerkat':
   split('shin_'+k,'back_leg_'+k,[s*.087,.181,.193],smooth(.222,.123,y))
   B['back_foot_'+k]=('shin_'+k,B['back_foot_'+k][1])
   # Concentrate low toes on the foot so the arch doesn't smear during push-off.
   f=smooth(.11,.057,y)
   w['back_foot_'+k]+=w['shin_'+k]*f;w['shin_'+k]*=1-f
  if id=='sloth':
   for l,mid in [('front','elbow'),('back','knee')]:
    split('grip_'+l+k,l+'_'+mid+'_'+k,[s*.169,.794,.265 if l=='front' else -.272],smooth(.719,.787,y))
  if id in ('redcrab','hermit'):
   if id=='redcrab':
    # Three independent visible walking tips per side. Keep the actual pincers separate.
    edge=smooth(.215,.309,s*x)
    front=smooth(.134,.215,z)*smooth(.337,.251,s*x)
    support=edge*(1-front)
    for name in w:w[name]*=1-support
    limits=[-.163,.092] if s<0 else [-.124,.038]
    hind=smooth(limits[0]+.042,limits[0]-.042,z);fore=smooth(limits[1]-.044,limits[1]+.044,z)
    for j,f in enumerate([fore,1-fore-hind,hind]):
     w['leg_'+k+str(j)]+=f*support
   for j in range(4 if id=='hermit' else 3):
    leg='leg_'+k+str(j)
    if id=='hermit':joint=[s*(.28+.023*j),.19,.155-j*.088]
    else:
     q=p[(w[leg]>.55)&(y<.08)]
     joint=[s*.361,.188,float(np.median(q[:,2]))]
    split('shin_'+k+str(j),leg,joint,smooth(.218,.112,y)*smooth(.24,.344,x*s))
 if len(B)!=len(names):
  # Ensure parents precede children, including the meerkat's existing foot.
  ordered={}
  while len(ordered)<len(B):
   for k,(par,xyz) in B.items():
    if par is None or par in ordered:ordered[k]=(par,xyz)
  B=ordered
  W=np.column_stack([w[k] for k in B])
  J=np.argsort(-W,axis=1)[:,:4];W=np.take_along_axis(W,J,axis=1);J[W==0]=0
  export(id,B,d,idx,J.astype('u1'),(W/W.sum(1,keepdims=True)).astype('f4'),tex,g['asset']['copyright'])
 return B

def rot(x):return Rotation.from_euler('XYZ',x).as_matrix()
def world(B,r,m):
 out={}
 for k,(parent,origin) in B.items():
  R=rot(r[k]);T=origin-R@origin
  if parent is None:out[k]=R,T+m
  else:
   Q,w=out[parent];out[k]=(Q@R,Q@T+w)
 return out
def apply(M,v):return M[0]@v+M[1]
def motion(B,clip,f):
 def sample(track):
  a=A(track);return A([np.interp(f*clip['seconds'],a[:,0],q) for q in a.T[1:]])
 return {k:sample(clip['bones'][k]) if k in clip['bones'] else np.zeros(3) for k in B},sample(clip['move'])*B['body'][1][1]

def arc(f,duty,stride):
 if f<duty:return stride*(duty*.5-f),0.
 u=(f-duty)/(1-duty)
 # Quintic swing matches both contact position and backward velocity.
 return stride*(duty*.5-f+u**3*(10+u*(-15+6*u))),sin(pi*u)**2

def solve(r,B,keys,end,target,m,side=False):
 """Two rigid segments. Obey each leg's original bend and restore terminal orientation."""
 a,b,c=keys;ax=2 if side else 0
 def plane(p):return p[[0,1]] if side else p[[1,2]]
 hip,knee=plane(B[a][1]),plane(B[b][1])
 u=knee-hip;v=plane(end)-knee;w=plane(target-m)-hip
 a0,b0,phi=[atan2(y,x) for x,y in [u,v,w]]
 L,K,D=[hypot(*vec) for vec in (u,v,w)]
 bend=1 if sin(b0-a0)>0 else -1
 A0=phi-bend*acos(np.clip((D*D+L*L-K*K)/(2*D*L),-1,1))
 B0=phi+bend*acos(np.clip((D*D+K*K-L*L)/(2*D*K),-1,1))
 wrap=lambda x:atan2(sin(x),cos(x))
 r[a]=np.zeros(3);r[b]=np.zeros(3)
 r[a][ax]=wrap(A0-a0);r[b][ax]=wrap(B0-b0-r[a][ax])
 if c:r[c]=np.zeros(3);r[c][ax]=wrap(b0-B0)

def legs(id,B,d):
 p=d['POSITION'];names=list(B);out=[]
 for s,k in sides:
  if id in birds:sets=[('bird_leg_'+k,'bird_hock_'+k,'bird_foot_'+k)]
  elif id=='tortoise':sets=[(l+'_leg_'+k,'shin_'+l+k,'ankle_'+l+k) for l in ('back','front')]
  elif id=='meerkat':sets=[('back_leg_'+k,'shin_'+k,'back_foot_'+k)]
  elif id=='sloth':sets=[('back_leg_'+k,'back_knee_'+k,'grip_back'+k),('front_leg_'+k,'front_elbow_'+k,'grip_front'+k)]
  else:sets=[('leg_'+k+str(j),'shin_'+k+str(j),None) for j in range(4 if id=='hermit' else 3)]
  for j,(upper,lower,foot) in enumerate(sets):
   mask=d['JOINTS_0'][:,0]==names.index(foot or lower)
   idx=np.where(mask)[0];i=idx[(p[idx,1].argmax() if id=='sloth' else p[idx,1].argmin())]
   end=B[foot][1] if foot else p[i]
   phase=(.5*(s>0)+(.5*j if not foot else .25*j))%1
   out.append(((upper,lower,foot),end,i,phase,float(p[i,1])))
 return out

def gait(id,B,L,r,m,t,run):
 h=B['body'][1][1];u=t*TAU;crab=id in ('hermit','redcrab')
 duty=.61 if not run else .49
 stride={'ostrich':.67,'flamingo':.59,'pelican':.254,'sloth':.187,'tortoise':.119,'meerkat':.178,'hermit':.129,'redcrab':.085}[id]*(1.33 if run else 1.)
 if id in ('tortoise','sloth'):duty=.72 if not run else .64
 if crab:duty=.65 if not run else .56
 m[:]=0;r['body'][:]=0
 if id in birds:m[1]=(-.103 if not run else -.13)*h+.022*h*sin(2*u)**2
 if id=='tortoise':m[1]=-.023+.003*sin(2*u)**2
 if id=='meerkat':
  m[1]=-.013+.006*sin(u*2)**2
  r['tail'][0]=.19+.025*sin(u)
  r['chest'][1]=.08*sin(u)
 if id=='sloth':m[1]=.005+.008*sin(2*u)**2
 if crab:
  m[1]=-.009+.004*sin(u)**2
  for s,k in sides:r['claw_'+k]=[-.139+.029*sin(u+s),s*.03*cos(u),0]
 for keys,end,i,phase,y in L:
  dist,lift=arc((t-phase)%1,duty,stride)
  pt=end.copy()
  if id=='sloth':pt[1]-=.058*lift
  else:pt[1]+=-y+lift*({'ostrich':.082,'flamingo':.077,'pelican':.039,'meerkat':.034,'tortoise':.025}.get(id,.032))*(1.28 if run else 1)
  pt[0 if crab else 2]+=dist
  solve(r,B,keys,end,pt,m,crab)
  if keys[2] and id in birds:r[keys[2]][0]+=.18*lift*sin(TAU*(t-phase))
 return stride,duty

def wings(id,r,m,t,act):
 # A bat curls its wrist on recovery. Insects lag at the trailing edge.
 cycles={'idle':4,'walk':1,'run':1,'eat':6,'special':3,'sleep':1}[act]
 if id=='bee':cycles*=2
 u=TAU*t*cycles;f=TAU*t
 if act=='sleep':return
 stroke={'walk':1,'run':1.15,'eat':.51,'idle':.55,'special':.73}[act]
 if act=='special' and id=='butterfly':stroke=.13+.55*(.5+.5*cos(f))**4
 swing=sin(u)+.113*sin(2*u+.65);recovery=.5+.5*cos(u)
 amplitude={'bat':.83,'bee':.52,'butterfly':.92}[id]*stroke
 m[1]=.023*stroke*sin(u-1.38)
 if act=='eat':m[1]*=.24
 for s,k in sides:
  lift=amplitude*swing+{'bat':.08,'butterfly':.385,'bee':.227}[id]
  r['wing_'+k]=[.177*stroke*cos(u),s*stroke*(.18*cos(u-.4)-.075),s*lift]
  if id=='bat':
   r['wrist_'+k]=[.11*stroke*sin(u),s*.46*stroke*recovery,s*stroke*(.22*sin(u-.91)-.45*recovery)]
   r['tip_'+k]=[-.14*stroke*cos(u),s*.074*recovery,s*stroke*(.245*sin(u-1.38)-.18*recovery)]
  else:
   r['tip_'+k]=[.12*stroke*cos(u),s*.055*stroke*cos(u),s*.24*stroke*sin(u-1.38)]
   for end in ['wing_','tip_']:
    r['trailing_'+end+k]=[.17*stroke*cos(u-.43),s*.046*stroke*cos(u),-s*.095*stroke*cos(u-.18)]

# Bite targets are measured in the rest mesh, never in screen coordinates.
meals={
 'ostrich':('seed','head',[0,.925,.359],.024),
 'flamingo':('shrimp','head',[0,.913,.325],.034),
 'pelican':('fish','head',[0,.56,.527],.071),
 'meerkat':('beetle','head',[-.004,.886,.282],.026),
 'sloth':('leaf','head',[0,.371,.477],.067),
 'snake':('egg','head',[0,.064,.562],.027),
 'tortoise':('leaf','head',[0,.207,.531],.057),
 'turtle':('grass','head',[0,.382,.49],.065),
 'seal':('fish','head',[.054,.258,.45],.047),
 'sealion':('fish','head',[0,.311,.493],.056),
 'walrus':('clam','head',[0,.369,.493],.052),
 'dolphin':('fish','head',[0,.15,.498],.038),
 'whale':('krill','head',[0,.198,.48],.06),
 'shark':('fish','head',[0,.118,.449],.035),
 'octopus':('shrimp','body',[0,.033,.143],.069),
 'bat':('moth','head',[0,.234,.216],.02),
 'bee':('flower','head',[0,.14,.46],.105),
 'butterfly':('flower','head',[0,.031,.206],.105),
 'redcrab':('grass','claw_r',[-.135,.076,.302],.053),
 'hermit':('fruit','claw_r',[-.123,.114,.473],.046)
}
def feed(id,r,m,t):
 # Reach, hold the food, close and swallow, then return to rest.
 reach=smooth(.068,.449,t)*(1-smooth(.551,.89,t))
 chew=smooth(.493,.584,t)*(1-smooth(.765,.88,t))
 jaw=smooth(.313,.411,t)*(1-smooth(.46,.52,t))
 bite=jaw+.48*chew*(.5+.5*cos(TAU*8*(t-.582)))
 u=t*TAU
 if 'head' in r:
  r['head'][:]=[.052*sin(u),.124*sin(u*2)*(1-reach),.031*cos(u)*(1-reach)]
 if 'jaw' in r:r['jaw'][0]=bite*{'pelican':.355,'snake':.543,'walrus':.286,'whale':.16}.get(id,.327)
 if id in birds:
  f=id=='flamingo';p=id=='pelican'
  r['neck'][:]=[(1.18 if not p else .87)*reach+.023*sin(u),0,0]
  r['neck_2'][:]=[(.60 if f else .52)*reach,0,0]
  r['nape'][:]=[-(.22 if f else .33)*reach,0,0]
  r['head'][0]+=(.23 if not p else .016)*reach-.307*chew+.037*bite
 elif id=='tortoise':
  r['neck'][0]=.401*reach;r['head'][0]+=.149*reach+.069*bite
 elif id=='meerkat':
  r['chest'][0]=.245*reach;r['head'][0]+=.339*reach+.063*bite
  for s,k in sides:r['front_leg_'+k][0]=-.61*reach
 elif id=='sloth':
  r['head'][0]=-.421*reach+.08*bite
  r['body'][2]=0
  for s,k in sides:
   for l in ['front_leg_','front_elbow_','back_leg_','back_knee_']:r[l+k][:]=0
 elif id=='snake':
  r['head'][0]=.017*reach-.086*chew;r['tongue'][1]*=1-reach
  m[2]=.128*reach
 elif id in flight:
  r['body'][:]=[.21*reach if id=='bee' else .12*reach,.07*sin(u)*(1-reach),.015*sin(u)]
  r['head'][0]=.088*reach+.054*bite
  m[2]=.082*reach;m[1]=m[1]*(1-reach)-(.041 if id=='bee' else .058)*reach
 elif id in ('redcrab','hermit'):
  r['body'][:]=0
  if id=='hermit':r['head'][0]=-.084*reach
  r['claw_r'][:]=[-.57*reach,.539*reach,0]
  r['claw_l'][:]=[-.33*reach,-.309*reach,0]
 elif id=='octopus':
  for j in range(8):
   a=TAU*j/8;val=.394*reach+.141*sin(u*2+j)
   r['arm_'+str(j)][:]=[val*cos(a),-.159*sin(a)*reach,-val*sin(a)]
   r['arm_'+str(j)+'_tip'][:]=[-1.42*val*cos(a),.069*sin(u+j),1.42*val*sin(a)]
  m[1]=.115*(1-reach)+.048
 else:
  p={'whale':-.146,'shark':-.093,'walrus':.329,'turtle':.383}.get(id,.155)
  r['head'][0]=p*reach-.086*chew
  r['body'][:]=[.043*sin(u)*(1-reach),.065*sin(2*u)*(1-reach),.017*sin(u)]
  m[2]=.165*reach;m[1]=.036*sin(u)*(1-reach)-.05*reach
  if id=='whale':r['jaw'][0]=.195*smooth(.18,.373,t)*(1-smooth(.48,.656,t))

def refine(row):
 id=row['id'];B=rig(id);d=read(id)[2]
 L=legs(id,B,d) if id in walking else []
 h=B['body'][1][1]
 for act,slot in row['motions'].items():
  path=Path(slot['file']);clip=json.loads(path.read_text())
  if act!='eat' and id not in (walking|flight):continue
  # Keep originals for repeated passes. If called on a refined library use its
  # tracks unchanged until the underlying clips are rebuilt.
  if clip.get('refinement')==2:continue
  frames=[];N=100
  for j in range(N):
   t=j/N;r,m=motion(B,clip,t)
   if id in walking and act in ('walk','run'):
    stride,duty=gait(id,B,L,r,m,t,act=='run')
    clip.update(stride=round(stride/h,6),stance=duty,travelAxis='x' if id in ('redcrab','hermit') else 'z')
   elif id in birds or id=='tortoise':
    m[1]-=L[0][-1]
   if id in flight:wings(id,r,m,t,act)
   if act=='eat':feed(id,r,m,t)
   frames.append((r,m))
  frames.append(frames[0])
  def keys(q):
   a=np.round(np.column_stack([np.linspace(0,clip['seconds'],N+1),q]),6)
   if np.ptp(a[:,1:],axis=0).max()==0:a=a[[0,-1]]
   return a.tolist()
  clip['bones']={k:keys([r[k] for r,m in frames]) for k in B}
  clip['move']=keys([m/h for r,m in frames]);clip['refinement']=2
  if act=='eat':
   kind,bone,v,sz=meals[id]
   r,m=frames[46];anchor=apply(world(B,r,m)[bone],v)
   if kind=='flower':anchor[1]-=.04*sz
   clip['meal']=dict(kind=kind,bone=bone,point=v,at=.46,location=np.round(anchor,6).tolist(),size=sz)
   slot['food_xyz']=clip['meal']['location']
  path.write_text(json.dumps(clip,separators=(',',':'))+'\n')
  slot.update(source='Original animation with contact and timing pass, rigging/refine.py',status='draft')
if __name__=='__main__':
 data=json.loads(Path('catalog.json').read_text())
 for row in data['animals']:
  if 5<=row['group']<=8:refine(row)
 Path('catalog.json').write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n')
