"""Animal Database draft tools. From the repository root use python rigging/wild.py species ...
For imported shapes set ANIMAL_SRC to the folder containing simplified NAME-s.glb files.
Requires numpy, scipy, Pillow. All coordinates Y up, Z forward. Angles in radians.
"""
import os, sys, io, struct, json
from pathlib import Path
from math import *
import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation
from scipy.interpolate import PchipInterpolator
def load(path):
 with open(path,'rb') as f:
  n=struct.unpack('<I',f.read(20)[12:16])[0];g=json.loads(f.read(n));f.read(8);b=f.read()
 def buf(i):
  a=g['bufferViews'][i];s=a.get('byteOffset',0);return b[s:s+a['byteLength']]
 def get(i):
  a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];return np.ndarray((a['count'],dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4)[a['type']]),{5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']],buffer=buf(a['bufferView']),offset=a.get('byteOffset',0),strides=(v['byteStride'],4) if 'byteStride' in v else None).copy()
 p=g['meshes'][0]['primitives'][0];d={k:get(i) for k,i in p['attributes'].items()}
 return g,d,get(p['indices']).flatten(),buf(g['images'][0]['bufferView'])
def export(id,bones,d,ix,J,W,tex,credit):
 p=d['POSITION']
 chunks=bytearray();views=[];acc=[];nodes=[];mats=[]
 def chunk(data):
  views.append(dict(buffer=0,byteOffset=len(chunks),byteLength=len(data)));chunks.extend(data);chunks.extend(bytes(-len(data)%4));return len(views)-1
 def put(a,typ='VEC3',ct=5126,**kw):
  acc.append(dict(bufferView=chunk(a.tobytes()),type=typ,count=len(a),componentType=ct,**kw));return len(acc)-1
 names=list(bones)
 for key,(par,pos) in bones.items():
  mat=np.eye(4);mat[3,:3]=-np.array(pos);mats.append(mat)
  t=np.array(pos,float)
  if par:t-=bones[par][1];nodes[names.index(par)].setdefault('children',[]).append(len(nodes))
  nodes.append(dict(name=key,translation=t.tolist()))
 nodes.append(dict(name=id,mesh=0,skin=0))
 attrs=dict(POSITION=put(p,min=p.min(0).tolist(),max=p.max(0).tolist()),NORMAL=put(d['NORMAL']),TEXCOORD_0=put(d['TEXCOORD_0'],'VEC2'),JOINTS_0=put(J,'VEC4',5121),WEIGHTS_0=put(W,'VEC4'))
 if 'COLOR_0' in d:attrs['COLOR_0']=put(d['COLOR_0'])
 prim=dict(attributes=attrs,indices=put(ix.astype('<u4'),'SCALAR',5125),material=0)
 skin=dict(joints=list(range(len(names))),skeleton=0,inverseBindMatrices=put(np.array(mats,'<f4'),'MAT4'))
 mat=dict(doubleSided=True,pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=0,roughnessFactor=.88))
 img=dict(bufferView=chunk(tex),mimeType='image/jpeg')
 out=dict(asset=dict(version="2.0",generator='Animals database / wild',copyright=credit),scene=0,scenes=[dict(nodes=[0,len(names)])],nodes=nodes,skins=[skin],meshes=[dict(primitives=[prim])],materials=[mat],samplers=[dict(minFilter=9728,magFilter=9728) if credit.startswith('Original') else {}],textures=[dict(source=0,sampler=0)],images=[img],accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(chunks))])
 js=json.dumps(out,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
 raw=struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(chunks),len(js),b'JSON')+js+struct.pack('<I4s',len(chunks),b'BIN\0')+chunks
 Path('test_models/'+id+'.glb').write_bytes(raw)
 Path('maps/'+id+'.json').write_text(json.dumps({k:k for k in names},indent=1)+'\n')
A=np.array
tau=2*pi
sides=[(-1,'r'),(1,'l')]
black='191821';ivory='fff2d8';brown='583725';gold='e8a03d'
def unit(a):return a/np.maximum(1.e-9,np.linalg.norm(a,axis=-1,keepdims=True))
def smooth(a,b,x):
 t=np.clip((x-a)/(b-a),0.,1.)
 return t*t*(3-2*t)
def bone(key,pos,parent='body'):
 bones[key]=(None if key=='body' else parent,A(pos,float))
 return key
def put(P,N,F,col,b):
 global count
 p=P.reshape(-1,3);n=N.reshape(-1,3)
 if callable(col):col=col(p,n)
 if isinstance(col,str):col=np.tile(A(list(bytes.fromhex(col))),(len(p),1))
 col=np.clip(col,0,255)
 uv=(col/255.)**2.2
 w=np.zeros((len(p),len(bones)))
 if callable(b):
  for k,v in b(p).items():w[:,list(bones).index(k)]=v
 else:w[:,list(bones).index(b)]=1
 if w.shape[1]<4:w=np.pad(w,((0,0),(0,4-w.shape[1])))
 j=np.argsort(-w,axis=1)[:,:4];w=np.take_along_axis(w,j,axis=1)
 j[w==0]=0
 parts.append((p,unit(n),uv,j,w/w.sum(1,keepdims=True),F.ravel()+count))
 count+=len(p)
def grid(h,w):
 a=np.arange((h-1)*w);b=a+1-(a%w==w-1)*w
 return np.stack([a,b,a+w,b,b+w,a+w],1)
def ball(c,r,col,b='body',ang=(0,0,0),m=16):
 a,t=np.meshgrid(np.arange(m)*tau/m,np.linspace(-pi/2,pi/2,m//2+1))
 v=np.stack([np.cos(t)*np.sin(a),np.sin(t),np.cos(t)*np.cos(a)],-1)
 R=Rotation.from_euler('XYZ',ang).as_matrix().T
 put(v*r@R+c,(v/r)@R,grid(*a.shape),col,b)
def tube(path,r,col,b='body',m=12,steps=3,axis=(1,0,0)):
 l=len(path);u=np.linspace(0,l-1,steps*(l-1)+1)
 def interp(v):return PchipInterpolator(np.arange(l),v)(u)
 q=interp(path);s=interp(r)
 if s.ndim==1:s=np.stack([s,s],-1)
 t=unit(np.gradient(q,axis=0));v=unit(np.cross(t,axis));w=unit(np.cross(v,t))
 a=np.arange(m)*tau/m
 D=w[:,None,:]*np.cos(a)[None,:,None]*s[:,None,:1]+v[:,None,:]*np.sin(a)[None,:,None]*s[:,None,1:]
 P=q[:,None,:]+D
 n=unit(np.cross(np.roll(P,-1,1)-np.roll(P,1,1),np.gradient(P,axis=0)))
 n=np.where(np.linalg.norm(n,axis=-1,keepdims=True)<.5,t[:,None,:],n)
 put(P,n,grid(len(q),m),col,b)
def shade(col,grain=7,belly=0,marks=None):
 def color(p,n):
  v=A(list(bytes.fromhex(col)))+grain*rng.normal(size=(len(p),1))+belly*np.maximum(-n[:,1:2],0)
  if marks is not None:v+=marks(p,n)[:,None]
  return v
 return color
def finish():
 p,n,uv,j,w,ix=[np.concatenate(a) for a in zip(*parts)]
 img=Image.new('RGB',(4,4),'white')
 f=io.BytesIO();img.save(f,'JPEG',quality=99,subsampling=0)
 export(id,bones,dict(POSITION=p.astype('f4'),NORMAL=n.astype('f4'),TEXCOORD_0=np.zeros((len(p),2),'f4'),COLOR_0=uv.astype('f4')),ix,j.astype('u1'),w.astype('f4'),f.getvalue(),'Original geometry / CC0')
def eyes(center,r,iris=brown,parent='head',forward=.4):
 for s,k in sides:
  pos=A(center)*[s,1,1];d=unit(A([s,0,forward]));pivot=pos-d*r*.78
  lid=bone('lid_'+k,pivot,parent)
  ball(pos,r*1.05,black,parent)
  ball(pos+d*r*.24,r*.89,iris,parent)
  ball(pos+d*r*.6,r*.63,'101017',parent)
  ball(pos+d*r*1.15+[0,r*.28,r*.08],r*.17,'fffdf8',parent,m=10)
  ball(pivot+[0,r*1.24,0],[r*.75,r*.32,r*1.14],brown,lid,m=12)
def waders():
 o=id=='ostrich';f=id=='flamingo';i=0 if o else 1 if f else 2
 h=[.49,.54,.258][i];w=[.125,.087,.158][i];length=[.248,.18,.276][i]
 coat=['28242a','fa9e9d','eee6d9'][i];wing=['373439','f47c80','ded6c9'][i];bare=['d09a83','e1556e','dd883d'][i]
 bone('body',[0,h,0]);bone('tail',[0,h+.035,-length*.65])
 ball([0,h,0],[w,w*1.08,length],shade(coat,11,15),ang=(-.09,0,0),m=40)
 for j in range(-5,6):
  ball([j*w*.1,h+.05,-length*.91],[w*.25,w*.39,length*.44],shade(ivory if o else coat), 'tail',(.42,j*-.053,0),14)
 neck=[[(0,.521,.149),(0,.664,.202),(0,.822,.19),(0,.93,.231)],
 [(0,.56,.124),(0,.692,.221),(0,.841,.102),(0,.957,.191)],
 [(0,.289,.121),(0,.4,.205),(0,.491,.132),(0,.576,.201)]][i]
 rad=[[.067,.034,.026,.032],[.044,.025,.024,.03],[.097,.076,.063,.061]][i]
 for j,name in enumerate(['neck','neck_2','nape','head']):bone(name,neck[j],['body','neck','neck_2','nape'][j])
 def skin(p):
  weights={};v=np.ones(len(p))
  for j,name in enumerate(['neck','neck_2','nape','head']):
   y=neck[j+1][1] if j<3 else 2.
   a=smooth(y-.05,y+.05,p[:,1]);weights[name]=v*(1-a);v=a
  return weights
 tube(neck,rad,shade(['c2a997','ffb0a9','fff3dd'][i],9),skin,22,8)
 c=A(neck[-1])+[0,.01,.023];r=[.052,.047,.081][i]
 ball(c,[r,r*.92,r*1.23],shade(['c4ad96','ffc7ba','f8e8bf'][i]),'head',m=28)
 eyes(c+[r*.865,.012,r*.35],r*.213,gold if f else brown)
 jaw=bone('jaw',c+[0,-.01,r*.57],'head')
 for low in [0,1]:
  name=jaw if low else 'head'
  q=c+A([[0,0,.025],[0,-.003,.064],[0,-.01,.095],[0,-.014,.105]] if o else [[0,0,.03],[0,-.005,.072],[0,-.047,.102],[0,-.063,.108]] if f else [[0,.001,.03],[0,0,.14],[0,-.008,.301],[0,-.023,.316]])
  q[:,1]+=(-.012 if low else .004) if o else (-.018 if low else .007)
  if i==2 and low:q[1,1]-=.034
  radius=A([(.03,.016),(.027,.009),(.018,.007),(.001,.001)] if o else [(.024,.02),(.022,.019),(.013,.012),(.001,.001)] if f else [(.052,.028),(.043,.055 if low else .015),(.019,.012),(.002,.001)])
  col=bare if o else 'ed8889' if f else 'f49837' if low else 'ffbd45'
  def paint(p,n):
   v=shade(col,4)(p,n);v[p[:,2]>q[-2,2]-(.017 if f else 0)]=[34,25,38] if f else [176,80,44];return v
  tube(q,radius,paint,name,16,6)
 for s,k in sides:
  b=bone('wing_'+k,[s*w*.68,h+.04,.055])
  ball([s*w*.82,h+.015,-.012],[w*.38,w*.85,length*.92],shade(wing,9),b,(.16,0,0),28)
  for j in range(10):
   ball([s*w*(1.073-.006*j),h+w*(.53-.106*j),length*(.15-.067*j)],[w*.097,w*.14,length*(.55-.018*j)],shade((ivory if o else black) if j>=7 else wing,11),b,(-.18,0,-.1*s),14)
  x=s*w*.5
  hip=[x,h-.025,.022];knee=[x,h*.5,-h*.121];foot=[x,.021,.008]
  a=bone('bird_leg_'+k,hip);b=bone('bird_hock_'+k,knee,a);d=bone('bird_foot_'+k,foot,b)
  v=[.015,.008,.023][i]
  tube([hip,knee],[v*1.58,v],shade(bare),a)
  tube([knee,foot],[v*.9,v*.74],shade(bare),b)
  for pos,r0,b0 in [(hip,v*2,a),(knee,v*1.32,b),(foot,v,d)]:ball(pos,r0,bare,b0)
  if not f:ball([x,h*.84,0],[v*2.22,h*.203,v*2.56],shade(coat),a,(.24,0,0))
  if not o:ball([x,.012,.052],[.035 if f else .056,.011,.062],bare,d)
  for j in ([-.6,.7] if o else [-1,0,1]):
   tube([foot,[x+j*.018,.014,.049],[x+j*.04,.01,.118-abs(j)*.018]],[v*.7,.01,.003],bare,d,m=10)
 finish()
def sloth():
 bone('body',[0,.35,0]);bone('head',[0,.363,.227])
 ball([0,.329,0],[.17,.174,.347],shade('846650',14,16),'body',(-.11,0,0),40)
 for j in range(44):
  a=rng.uniform(0,tau);z=rng.uniform(-.258,.214);r=sqrt(1-(z/.347)**2)
  ball([.14*r*sin(a),.309+.121*r*cos(a),z],[.039,.061,.059],shade('90725a',15),'body',(.3,0,.1),10)
 ball([0,.393,.294],[.159,.146,.148],shade('94715a',11),'head',m=32)
 ball([0,.403,.379],[.135,.123,.082],shade('e4c49b',10),'head',m=24)
 for s,k in sides:
  ball([s*.077,.414,.43],[.061,.029,.022],shade('4f3427'),'head',(.02,s*.36,-s*.42))
  ball([s*.055,.424,.451],.016,black,'head')
  ball([s*.058,.43,.464],.004,ivory,'head')
  for front in [True,False]:
   z=.183 if front else -.19;d=1 if front else -1
   a=[s*.12,.357,z];e=[s*.213,.531,z+d*.143];p=[s*.169,.795,z+d*.082]
   b=bone(('front_leg_' if front else 'back_leg_')+k,a);j=bone(('front_elbow_' if front else 'back_knee_')+k,e,b)
   tube([a,e],[.075,.06],shade('896b50',13),b,20)
   ball(a,.076,shade('896b50',12),b);ball(e,.061,shade('82664c',12),b);ball(p,.034,shade('836245'),j)
   tube([e,p],[.06,.033],shade('806149',14),j,18)
   for l in [-1,0,1]:
    x=p[0]+l*.02
    tube([[x,.78,p[2]],[x,.838,p[2]+.032],[x,.859,p[2]+.08],[x,.814,p[2]+.106]],[.013,.012,.009,.001],ivory,j)
 ball([0,.388,.448],[.05,.035,.03],'b89376','head')
 ball([0,.403,.47],[.031,.019,.016],black,'head')
 bone('jaw',[0,.367,.411],'head')
 ball([0,.362,.447],[.042,.018,.024],shade('a97b5e'),'jaw')
 tube([[-.043,.378,.464],[0,.37,.472],[.043,.378,.464]],[.001,.003,.001],black,'jaw',8,5,(0,1,0))
 finish()

def imported(src,rig):
 _,d,ix,tex=load(Path(os.getenv('ANIMAL_SRC','../src'))/(src+'-s.glb'))
 p=d['POSITION'];p-=(p.max(0)+p.min(0))/2;p/=max(np.ptp(p,axis=0));p[:,1]-=p[:,1].min()
 w=rig(*p.T);w['body']=np.maximum(0,1-sum(w.values()))
 weights=np.column_stack([np.maximum(0,w[k]) for k in bones])
 j=np.argsort(-weights,axis=1)[:,:4];weights=np.take_along_axis(weights,j,axis=1)
 export(id,bones,d,ix,j.astype('u1'),(weights/weights.sum(1,keepdims=True)).astype('f4'),tex,'Grab3D CC0, adapted')
def sentinel(x,y,z):
 bone('body',[0,.368,.086]);bone('chest',[0,.49,.104]);bone('head',[0,.79,.124],'chest');bone('jaw',[0,.846,.21],'head');bone('tail',[0,.258,.021])
 head=smooth(.753,.864,y);jaw=smooth(.22,.26,z)*smooth(.87,.85,y)*head
 tail=smooth(.039,-.074,z)*smooth(.33,.21,y)
 w=dict(chest=smooth(.42,.58,y)*(1-head),head=head-jaw,jaw=jaw,tail=tail)
 for s,k in sides:
  b=bone('back_leg_'+k,[s*.085,.326,.12]);f=bone('back_foot_'+k,[s*.092,.054,.145],b);a=bone('front_leg_'+k,[s*.114,.652,.159],'chest')
  v=smooth(.343,.187,y)*(x*s>0)*(1-tail);t=smooth(.09,.035,y)
  w[b]=v*(1-t);w[f]=v*t
  u=smooth(.167,.23,z)*smooth(.715,.58,y)*smooth(.4,.49,y)*(x*s>0)
  w[a]=u;w['chest']*=1-u
 return w

def pose(act,t):
 u=t*tau;v=sin(u);c=cos(u);walk=act in ('walk','run');run=act=='run';rest=act=='sleep';e=sin(u/2)**4 if act=='eat' else 0;sp=act=='special'
 r={k:[0,0,0] for k in bones};move=A([0.,0.,0.]);stride=0
 h=bones['body'][1][1]
 if 'nape' in bones:
  flamingo=id=='flamingo';pel=id=='pelican'
  step=h*(.82 if run else .58) if walk else 0;duty=.43 if run else .62
  stride=step/duty
  tuck=rest and not flamingo
  drop=h*.51 if tuck else h*(.108 if run else .056) if walk else 0
  bounce=h*(.049 if run else .024)*sin(2*u)**2 if walk else 0
  move[1]=bounce-drop
  r['neck']=[.98*e+.49*rest+.04*v,.085*v,.02*c]
  r['neck_2']=[.39*e-.21*rest+.04*c,0,0];r['nape']=[-.36*e+.02*v,0,0]
  r['head']=[.043*v+.23*e+.6*rest-(.47 if sp and pel else 0),(.13 if walk else .46)*sin(u+.54)+rest*1.54,.14*c]
  r['jaw'][0]=e*(.22-.18*cos(4*u))+(.31*(1-c) if sp and pel else 0)
  r['tail'][0]=.09*sin(2*u)
  for s,k in sides:
   r['wing_'+k][2]=s*((.32-.29*cos(3*u)) if sp and not flamingo else .04+.021*v)
   a,b,d=['bird_'+l+'_'+k for l in ['leg','hock','foot']]
   hip,knee,foot=[bones[l][1] for l in (a,b,d)]
   l1,l2=np.linalg.norm(hip-knee),np.linalg.norm(knee-foot)
   f=(t+.5*(s==1))%1;g=(f-duty)/(1-duty)
   z=step*(.5-f/duty if f<duty else -.5+g*g*(3-2*g))
   lift=(.23 if run else .145)*h*max(0,sin(pi*g))**2 if f>duty and walk else 0
   if flamingo and (sp or rest) and s==1:lift=h*.62;z=.061
   if tuck:z=.051
   dz=foot[2]+z-hip[2];dy=hip[1]+move[1]-foot[1]-lift
   dist=min(l1+l2-.00001,hypot(dy,dz));ang=atan2(dz,dy)
   p=ang-acos(np.clip((l1*l1+dist*dist-l2*l2)/(2*l1*dist),-1,1))
   q=ang+acos(np.clip((l2*l2+dist*dist-l1*l1)/(2*l2*dist),-1,1))
   base=atan2(knee[2]-hip[2],hip[1]-knee[1]);base2=atan2(foot[2]-knee[2],knee[1]-foot[1])
   r[a][0]=base-p;r[b][0]=base2-q-r[a][0];r[d][0]=q-base2+.53*lift/h
   r['lid_'+k][2]=-s*1.38*(1 if rest else max(0,1-abs(t-.73)*25))
 elif id=='meerkat':
  r['head']=[.43*e+.391*rest+.044*v,(1.13 if sp else .36)*v,.093*c];r['chest'][0]=.3*e+.35*rest+.045*c
  r['jaw'][0]=e*.16*(1-cos(5*u));r['tail'][1]=.134*v
  for s,k in sides:
   a=s*v*(.395 if run else .235) if walk else 0
   r['back_leg_'+k][0]=a;r['back_foot_'+k][0]=-a;r['front_leg_'+k][0]=-.38*e-a*.7
  if walk:move[1]=(.014 if run else .007)*v*v;stride=.32 if run else .197
 elif id=='sloth':
  r['body'][2]=.058*v
  r['head']=[-.42*e+.41*rest+.047*v,(.88 if sp else .31)*v,.37*c if sp else .08*c];r['jaw'][0]=.14*e*(1-cos(5*u))
  for s,k in sides:
   a=s*(.48 if run else .28)*v if walk else .045*c
   r['front_leg_'+k][0]=a;r['front_elbow_'+k][0]=-.5*a-.74*e*(s==1)
   r['back_leg_'+k][0]=-a*.71;r['back_knee_'+k][0]=.31*a
  if walk:stride=.39 if run else .236
 else:return habitat_pose(act,t,r)
 return r,move/h,stride/h

def clips():
 folder=Path('animals')/id;folder.mkdir(exist_ok=True)
 for act,sec in zip(['idle','walk','run','eat','sleep','special'],[4.4,{'sloth':4.4,'meerkat':.74,'pelican':1.23,'tortoise':2.46,'turtle':2.15,'whale':3.26,'shark':2.16,'octopus':2.33,'walrus':2.5,'bee':.255,'butterfly':.61,'bat':.45,'hermit':1.25}.get(id,1.1),2.6 if id=='sloth' else 1.39 if id in ('whale','tortoise','turtle','walrus','octopus') else {'bee':.17,'butterfly':.315,'bat':.283}.get(id,.635),3.6,5,3.7]):
  if id in 'lioness treefrog fireflies seastar angelfish seahorse jellyfish littlefish giantclam anemone coral'.split() and act not in ('idle','special'):continue
  samples=64
  frames=[pose(act,j/samples) for j in range(samples)];frames.append(frames[0])
  def keys(data):
   x=np.round(np.column_stack([np.linspace(0,sec,samples+1),data]),5)
   if np.ptp(x[:,1:],axis=0).max()==0:x=x[[0,-1]]
   return x.tolist()
  clip=dict(animal=id,action=act,seconds=sec,loop=True,move=keys([m for r,m,s in frames]),bones={k:keys([r[k] for r,m,s in frames]) for k in bones})
  if frames[0][2]:clip['stride']=round(frames[0][2],5)
  (folder/(act+'.json')).write_text(json.dumps(clip,separators=(',',':'))+'\n')
water_src={'seal':'seal','turtle':'sea-turtle','dolphin':'dolphin','whale':'humpback-whale','shark':'great-white-shark','octopus':'octopus','littlefish':'clownfish'}
def aquatic(x,y,z):
 h={'turtle':.29,'seal':.128,'dolphin':.177,'whale':.154,'shark':.179,'octopus':.172,'littlefish':.285}[id]
 bone('body',[0,h,0]);w={}
 if id=='octopus':
  bone('head',[0,.178,-.055]);w['head']=smooth(.134,.27,y)
  a=(np.arctan2(x,z)/tau*8)%8;rad=np.hypot(x,z)
  for j in range(8):
   sn,cs=sin(j*tau/8),cos(j*tau/8)
   k=bone('arm_'+str(j),[.096*sn,.099,.096*cs])
   b=bone(k+'_tip',[.271*sn,.04,.271*cs],k)
   v=smooth(.073,.204,rad)*(1-w['head'])*np.maximum(0,1-abs((a-j+4)%8-4))
   t=smooth(.214,.353,rad)
   w[k]=v*(1-t);w[b]=v*t
  return w
 hz,hy,jy,fx,fz={'seal':(.235,.206,.274,.12,.248),'turtle':(.282,.344,.366,.147,.209),'dolphin':(.248,.176,.155,.071,.185),'whale':(.176,.16,.178,.072,.209),'shark':(.244,.174,.135,.086,.183),'littlefish':(.19,.28,.218,.11,.11)}[id]
 bone('head',[0,hy,hz]);bone('jaw',[0,jy,hz+.118],'head')
 head=smooth(hz-.076,hz+.088,z)
 if id=='seal':head*=smooth(.102,.223,y)
 jaw=smooth(hz+.083,hz+.168,z)*smooth(jy+.018,jy-.022,y)*head
 w.update(head=head-jaw,jaw=jaw)
 for s,k in sides:
  b=bone('fin_'+k,[s*fx,h*.79,fz])
  mask=smooth(fx*.84,fx*1.64,s*x)*smooth(fz-.25,fz-.033,z)*smooth(fz+.19,fz+.05,z)
  if id!='turtle':mask*=smooth(h*.95,h*.42,y)
  w[b]=mask
  if id=='turtle':
   b=bone('hind_'+k,[s*.114,.265,-.264])
   w[b]=smooth(-.24,-.375,z)*smooth(.04,.115,s*x)
 if id!='turtle':
  prev='body';rem=np.ones(len(x))
  for key,z0 in zip(['tail','tail_2','tail_tip'],[-.021,-.195,-.36]):
   bone(key,[0,h*(.76 if key!='tail' else 1.),z0],prev);prev=key
   a=smooth(z0+.085,z0-.085,z)
   if key!='tail':w[old]-=a
   w[key]=a;old=key
 return w
def pinniped():
 wal=id=='walrus';coat='965e48' if wal else '60402e';h=.232 if wal else .17
 bone('body',[0,h,0]);bone('neck',[0,h,.173]);bone('head',[0,h+.162,.29],'neck');bone('jaw',[0,h+.155,.344],'head')
 bone('tail',[0,h,-.235])
 def folds(p,n):return 8*np.cos(77*p[:,2]+16*p[:,1])
 skin=shade(coat,8,15,folds)
 def blend(p):
  tail=smooth(-.19,-.32,p[:,2]);neck=smooth(.108,.261,p[:,2])
  return dict(body=1-tail-neck,tail=tail,neck=neck)
 tube([[0,.088,-.491],[0,h*.64,-.356],[0,h,-.062],[0,h,.134],[0,h+.092,.234],[0,h+.181,.31]],[.019,h*.45,h*.96,h*.9,.125,.093],skin,blend,32,5)
 r=.14 if wal else .104;c=A([0,h+.196,.326])
 ball(c,[r,r,r*1.19],shade(coat), 'head',m=32)
 eyes(c+[r*.76,.011,r*.648],.016 if wal else .021,'412a1e',forward=1.14)
 for s,k in sides:
  if not wal:ball(c+[s*.098,-.009,-.041],[.012,.031,.016],brown,'head')
  b=bone('fin_'+k,[s*h*.651,h*.724,.133])
  tube([[s*h*.55,h*.81,.146],[s*.254,.1,.057],[s*.32,.058,-.138],[s*.318,.04,-.219]],[(.095,.047),(.069,.031),(.053,.022),(.004,.005)],shade(coat,6),b,20)
  tube([[s*.03,.104,-.361],[s*.074,.068,-.489],[s*.121,.052,-.552]],[(.06,.043),(.072,.019),(.008,.003)],shade(coat,8),'tail')
  ball(c+[s*.041,-.031,.11],[.073 if wal else .051,.054 if wal else .038,.062],shade('ad8364' if wal else '987356',8),'head')
  for i in range(14 if wal else 8):
   pt=c+[s*(.026+i*.004),-.026+rng.uniform(-.022,.015),.162-i*.001]
   tube([pt,pt+[s*.037,-.022,.021],pt+[s*.063,-.092 if wal else -.046,.014]],[.003,.002,.0005],'dec59e','head',6,2)
  if wal:tube([c+[s*.076,-.054,.12],c+[s*.091,-.169,.15],c+[s*.099,-.278,.126]],[.022,.016,.003],ivory,'head')
 ball(c+[0,.002,.153],[.036,.022,.023],black,'head')
 ball(c+[0,-.075,.096],[.064,.024,.056],coat,'jaw')
 finish()
def serpent():
 bone('body',[0,.059,.008]);prev='body'
 for j in range(1,17):
  key='spine_'+str(j);bone(key,[0,.06,.42-(j-1)*.059],prev);prev=key
 def blend(p):
  a=np.clip((.42-p[:,2])/.059+1,1,16)
  return {'spine_'+str(j):np.maximum(0,1-abs(j-a)) for j in range(1,17)}
 def scales(p,n):
  z=p[:,2];a=np.arctan2(n[:,0],n[:,1]);v=np.cos(z*73+2*np.cos(a*3))
  col=np.where((v>.45)[:,None],[59,87,32],[120,157,54])+rng.normal(size=(len(p),1))*8
  col[n[:,1]<-.31]=[221,205,119];return col
 tube([[0,.061,.467],[0,.06,.361],[0,.057,.1],[0,.057,-.21],[0,.038,-.415],[0,.013,-.555]],[.036,.044,.058,.053,.034,.002],scales,blend,24,22)
 bone('head',[0,.066,.411]);bone('jaw',[0,.073,.464],'head')
 ball([0,.084,.474],[.07,.049,.096],shade('81a236'),'head',m=30)
 ball([0,.051,.491],[.06,.019,.078],'e1cc74','jaw')
 eyes([.058,.098,.512],.015,gold,forward=.72)
 bone('tongue',[0,.063,.545],'head')
 for s,k in sides:
  tube([[0,.064,.538],[0,.062,.57],[s*.014,.06,.602]],[.003,.002,.0006],'b52743','tongue')
 finish()
def tortoise():
 bone('body',[0,.242,0]);bone('neck',[0,.163,.223]);bone('head',[0,.209,.352],'neck');bone('jaw',[0,.208,.411],'head')
 def plates(p,n):
  x,y,z=p.T;u=np.arctan2(x/.31,z/.421);v=np.arccos(np.clip((y-.198)/.299,-1,1))
  a=abs(np.sin(5*u+.62*np.floor(v*2.1)));b=abs(np.sin(v*6.55))
  c=np.minimum(a,b);return 19*np.cos(c*8)-63*(c<.18)+24*c
 a,b=np.meshgrid(np.arange(104)*tau/104,np.linspace(-.08,pi/2,32))
 n=np.stack([np.sin(a)*np.cos(b),np.sin(b),np.cos(a)*np.cos(b)],-1)
 scale=A([.311,.299,.421]);put(n*scale+[0,.198,0],n/scale,grid(*a.shape),shade('90703e',5,0,plates),'body')
 ball([0,.166,0],[.33,.065,.44],shade('654426',7),m=42)
 ball([0,.137,0],[.307,.059,.4],shade('c19558',7),m=36)
 tube([[0,.161,.217],[0,.185,.378],[0,.22,.43]],[.089,.067,.057],shade('9c8649'),'neck',18)
 ball([0,.233,.43],[.085,.074,.111],shade('98854c',10,36),'head',m=26)
 ball([0,.195,.463],[.063,.034,.074],shade('bf9f61'),'jaw')
 eyes([.069,.252,.464],.016,gold,forward=.62)
 for s,k in sides:
  for t,name in [(1,'front_leg_'),(-1,'back_leg_')]:
   b=bone(name+k,[s*.18,.176,t*.224])
   tube([[s*.155,.19,t*.202],[s*.249,.118,t*.267],[s*.26,.043,t*.304],[s*.26,.011,t*.304]],[.073,.079,.074,.046],shade('967442',14),b,18)
   for j in [-1,0,1]:
    ball([s*.263+j*.033,.023,t*.305+.057],[.014,.014,.032],ivory,b)
 finish()
def habitat():
 if id in water_src:imported(water_src[id],aquatic)
 elif id in ('walrus','sealion'):pinniped()
 elif id=='snake':serpent()
 elif id=='tortoise':tortoise()
 else:small_build()
def habitat_pose(act,t,r):
 u=t*tau;v=sin(u);c=cos(u);walk=act in ('walk','run');run=act=='run';rest=act=='sleep';e=sin(u/2)**4 if act=='eat' else 0;sp=act=='special'
 amp=1.38 if run else .88 if walk else .14 if rest else .35
 h=bones['body'][1][1];stride=0;move=A([0.,0.,0.])
 if id=='snake':
  r['body'][1]=.22*v*amp;r['head']=[.22*e,.32*c,.048*v];r['jaw'][0]=.18*e*(1-cos(3*u))
  r['tongue'][1]=.21*sin(5*u)
  for j in range(1,17):r['spine_'+str(j)][1]=amp*.369*sin(u-j*.705)
  if sp:
   a=.5*(1-c);pitch=.79*a
   r['body'][0]=-pitch;r['head'][0]=.72*a
   r['spine_5'][0]=pitch
   move[1]=-(.42-4*.059-.008)*sin(pitch)+.004*a
   move[2]=(.42-4*.059-.008)*(1-cos(pitch))
  if walk:stride=.41
 elif id=='tortoise':
  r['head']=[.31*e+.25*rest,.24*v,.06*c];r['neck'][0]=.22*e+.54*rest
  if sp:r['neck'][1]=.48*(1-c);r['head'][1]=-.25*(1-c)
  r['jaw'][0]=.21*e*(1-cos(5*u))
  for s,k in sides:
   for j,key in enumerate(('front_leg_','back_leg_')):
    a=(s*v if j else s*sin(u+pi/2))*amp if walk else 0
    r[key+k]=[a*.412,.31*s*rest,s*.21*abs(a)]
  if walk:stride=.21
 elif id=='octopus':
  r['head']=[.15*v*amp,.17*c,.12*v];move[1]=.036*v*amp
  for j in range(8):
   a=tau*j/8;w=.56*amp*sin(u+j*.68)+e*.37+sp*.61*sin(2*u+j)
   r['arm_'+str(j)]=[w*cos(a),.085*v,-w*sin(a)]
   r['arm_'+str(j)+'_tip']=[-.89*w*cos(a),.127*c,.89*w*sin(a)]
 elif id in water_src or id in ('walrus','sealion'):
  if id=='littlefish':
   amp=1.18 if sp else .38;v=sin(u*4);u*=4;move[2]=.142*sin(t*tau)**3 if sp else .022*sin(t*tau)
  side=id in ('shark','littlefish');fin=id in ('turtle','sealion','walrus')
  r['body']=[.094*v*amp,.085*c*amp,.085*v*amp]
  move[1]=.043*amp*v
  if sp:
   if id=='shark':r['body'][2]=.56*(1-c)
   elif id in ('whale','dolphin'):r['body'][0]=(.68 if id=='whale' else -.76)*v;move[1]=(.18 if id=='dolphin' else -.14)*(1-c)
   elif id=='seal':r['head'][1]=.69*(1-c)
   elif id=='walrus':r['neck'][0]=-.347*(1-c)
  r['head'][0]=.32*e+.1*rest-.053*v;r['head'][1]+=.113*c
  r['jaw'][0]=.146*e*(1-cos(4*u))
  for s,k in sides:
   r['fin_'+k]=[.24*amp*v,s*.163*amp*c,s*(.36 if fin else .154)*amp*v]
   if sp and id=='sealion' and s==1:r['fin_'+k][2]=.64*(1-c)+.22*sin(4*u)
   if 'hind_'+k in r:r['hind_'+k][1]=s*.17*c
  for j,key in enumerate(['tail','tail_2','tail_tip']):
   if key in r:r[key][int(side)]=(.244 if side else .194)*amp*sin(u-j*.91)
  if walk:stride=.78 if run else .55
 else:return small_pose(act,t,r)
 return r,move/h,stride/h

def tiny_rig(x,y,z):
 h={'butterfly':.061,'redcrab':.203,'jellyfish':.683,'treefrog':.237}[id]
 bone('body',[0,h,0]);w={}
 if id=='butterfly':
  bone('head',[0,h,.148]);w['head']=smooth(.124,.217,z)*smooth(.091,.035,abs(x))
  for s,k in sides:
   b=bone('wing_'+k,[s*.02,h,0])
   w[b]=smooth(.016,.05,s*x)*(1-w['head'])
 elif id=='redcrab':
  for s,k in sides:
   b=bone('claw_'+k,[s*.164,.191,.126])
   claw=smooth(.09,.201,z)*smooth(.012,.108,s*x)
   w[b]=claw
   a=smooth(.2,.318,s*x)*(1-claw)
   for j in range(4):
    b=bone('leg_'+k+str(j),[s*.174,.204,.091-j*.095])
    w[b]=a*np.maximum(0,1-abs(np.clip((.103-z)/.114,0,3)-j))
 elif id=='treefrog':
  bone('head',[0,.344,.123]);w['head']=smooth(.282,.407,y)
  for s,k in sides:
   b=bone('back_leg_'+k,[s*.172,.16,-.159]);w[b]=(1-w['head'])*smooth(.02,.19,x*s)*smooth(.01,-.18,z)
   b=bone('front_leg_'+k,[s*.113,.226,.114]);w[b]=smooth(.236,.092,y)*smooth(.015,.168,z)*smooth(.034,.132,s*x)
 else:
  for j in range(8):
   a=tau*j/8;k=bone('bell_'+str(j),[.089*sin(a),.858,.089*cos(a)])
   theta=np.arctan2(x,z)*8/tau;sector=np.maximum(0,1-abs((theta-j+4)%8-4))
   tip=bone('thread_'+str(j),[.113*sin(a),.541,.113*cos(a)],k)
   t=smooth(.601,.45,y)
   w[k]=sector*smooth(.936,.657,y)*(1-t);w[tip]=sector*t
 return w
def bat():
 bone('body',[0,.232,0]);bone('head',[0,.244,.105]);bone('jaw',[0,.239,.158],'head')
 ball([0,.23,.008],[.058,.056,.139],shade('654534',12,29),m=28)
 ball([0,.254,.133],[.055,.051,.06],shade('71523a',9),'head',m=24)
 ball([0,.244,.178],[.029,.021,.036],brown,'head');ball([0,.248,.209],[.019,.013,.012],black,'head')
 ball([0,.225,.182],[.024,.009,.026],'8e6255','jaw')
 eyes([.035,.269,.171],.01,'361d16',forward=1.65)
 for s,k in sides:
  ear=bone('ear_'+k,[.037*s,.271,.124],'head')
  ball([s*.053,.304,.114],[.027,.058,.012],brown,ear,(.13,s*.51,-s*.47))
  ball([s*.056,.306,.122],[.018,.047,.008],'b37663',ear,(.13,s*.51,-s*.47))
  b=bone('wing_'+k,[s*.036,.24,.066]);q=bone('wrist_'+k,[s*.247,.249,.145],b)
  def blend(p):
   t=smooth(.172,.296,p[:,0]*s);return {b:1-t,q:t}
  wrist=A([s*.247,.249,.145])
  tips=A([[s*x,y,z] for x,y,z in [(.051,.237,.083),(.163,.231,.039),(.247,.248,.145),(.552,.205,.014),(.412,.194,-.091),(.289,.191,-.144),(.169,.199,-.155),(.039,.2,-.159),(.034,.224,.014),(.051,.237,.083)]])
  anchor=A([s*.216,.237,.008])
  for j,(a,d) in enumerate(zip(tips,tips[1:])):
   u,v=np.meshgrid(np.linspace(0,1,13),np.linspace(.002,1,10));edge=a+(d-a)*u[...,None]
   if 3<=j<7:edge[:,:,2]+=.029*np.sin(u*pi)
   P=anchor+(edge-anchor)*v[...,None];P[:,:,1]+=.014*np.sin(v*pi)
   N=unit(np.cross(np.gradient(P,axis=1),np.gradient(P,axis=0)))
   if s<0:N=-N
   put(P,N,grid(*u.shape),shade('4b3435',5),blend)
  tube(tips[:3],[.016,.011,.009],brown,blend,10,3,(0,1,0))
  for j in range(3,8):
   end=tips[j];origin=wrist if j!=7 else tips[0]
   tube([origin,(origin+end)*.5+[0,.013,0],end],[.006,.004,.001],'8d6353',blend,8,4,(0,1,0))
  tube([tips[7],[s*.041,.199,-.189]],[.009,.003],black)
 finish()
def bee():
 bone('body',[0,.266,0]);bone('head',[0,.267,.153]);bone('tail',[0,.252,-.104])
 ball([0,.267,.045],[.143,.154,.171],shade('976224',26,20),m=32)
 def stripes(p,n):
  t=p[:,2]+n[:,1]*.019
  return np.where((np.sin(t*47)>.15)[:,None],[222,143,32],[48,32,19])+rng.normal(size=(len(t),1))*15
 tube([[0,.244,-.063],[0,.237,-.217],[0,.251,-.332],[0,.273,-.464]],[(.071,.082),(.15,.144),(.126,.115),(.002,.003)],stripes,'tail',32,13)
 ball([0,.261,.229],[.126,.123,.107],shade('493420',10),'head',m=28)
 for s,k in sides:
  ball([s*.09,.28,.27],[.052,.098,.058],'211d1c','head',(.2,s*.31,s*.3),20)
  ball([s*.104,.322,.312],.009,'d8c9a1','head')
  tube([[s*.041,.324,.304],[s*.079,.381,.365],[s*.135,.371,.428]],[.009,.006,.003],black,'head')
  b=bone('wing_'+k,[s*.08,.377,.086])
  for j in range(2):
   root=A([s*.081,.377,.089-j*.053]);tip=A([s*(.527-.168*j),.419,-.215-j*.139])
   along=tip-root;across=unit(np.cross(along,[0,1,0]))*.091
   u,v=np.meshgrid(np.linspace(.002,.998,26),np.linspace(-1,1,11))
   P=root+along*u[...,None]+across*(v*np.sin(u*pi)**.51*(.62+.63*u))[...,None]
   P[:,:,1]+=.027*np.sin(u*pi)+.014*v*v
   put(P,np.tile([0.,1.,0.],(*u.shape,1)),grid(*u.shape),'dbded0',b)
   for row in [0,4,7,10]:tube(P[row],np.linspace(.004,.001,26),'90774c',b,6,1,(0,1,0))
  for j in range(3):
   z=.154-j*.128;leg=bone('leg_'+k+str(j),[s*.082,.187,z])
   tube([[s*.082,.187,z],[s*.187,.159,z],[s*.237,.047,z+.091*(1-j)],[s*.287,.035,z+.113*(1-j)]],[.026,.022,.012,.003],shade('603814'),leg,12,5,(0,0,1))
   if j==2:ball([s*.226,.083,z-.067],[.03,.048,.034],gold,leg)
 tube([[0,.21,.289],[0,.167,.396],[0,.14,.461]],[.016,.007,.003],brown,'head')
 finish()
def hermit():
 bone('body',[0,.172,0]);bone('head',[0,.155,.088])
 ball([0,.154,.087],[.206,.121,.156],shade('bc4f2c',14),'head',m=28)
 def shell(p,n):return 25*np.cos(67*p[:,2]+4*n[:,0])+13*np.sin(176*p[:,1])
 ball([0,.288,-.149],[.281,.27,.306],shade('b17e59',6,0,shell),m=40)
 u=np.linspace(0,tau*2.48,116);radius=.198*np.exp(-.167*u)
 tube(np.stack([radius*np.cos(u),.319+radius*np.sin(u),-.241-.235*(1-np.exp(-.21*u))],1),.119*np.exp(-.15*u),shade('d6a876',6,0,shell),m=16,steps=1,axis=(0,0,1))
 for s,k in sides:
  for j in range(4):
   z=.155-j*.088;b=bone('leg_'+k+str(j),[s*.132,.126,z])
   tube([[s*.132,.126,z],[s*(.28+.023*j),.19,z],[s*(.366+.012*j),.077,z+.036],[s*.389,.006,z+.095]],[.049,.039,.025,.002],shade('c76239',10),b,14,5,(0,0,1))
  b=bone('claw_'+k,[s*.123,.128,.159],'head');r=.089 if s<0 else .065
  tube([[s*.123,.128,.159],[s*.213,.091,.244],[s*.169,.113,.324]],[.047,.043,.036],shade('b34a2a'),b)
  ball([s*.169,.113,.324],[r,r,.099],shade('c94d2d',11),b)
  for t in [-1,1]:tube([[s*.169,.113+t*.031,.367],[s*.14,.113+t*.041,.435],[s*.12,.114+t*.012,.474]],[.038,.029,.003],shade('dc7851'),b)
  tube([[s*.082,.194,.173],[s*.091,.283,.244]],[.02,.015],'e4935c','head')
  ball([s*.091,.283,.244],.024,black,'head')
  tube([[s*.028,.192,.201],[s*.067,.286,.342],[s*.152,.279,.517]],[.008,.004,.001],brown,'head')
 finish()
def small_build():
 if id=='bat':bat()
 elif id=='bee':bee()
 elif id=='hermit':hermit()
 elif id in ['redcrab','butterfly','jellyfish']:imported({'redcrab':'crab'}.get(id,id),tiny_rig)
 else:extra_build()
def small_pose(act,t,r):
 u=t*tau;v=sin(u);c=cos(u);walk=act in ('walk','run');run=act=='run';rest=act=='sleep';e=sin(u/2)**4 if act=='eat' else 0;sp=act=='special'
 h=bones['body'][1][1];move=A([0.,0.,0.]);stride=0
 if id in ('bee','butterfly','bat'):
  batwing=id=='bat';bee0=id=='bee';flaps=1 if walk else 3 if bee0 else 2
  flap=sin(u*flaps)
  move[1]=h*(.04 if rest else .24 if sp else .138)*flap
  r['body']=[(.072*v+.68*e) if not rest else (1.48 if batwing else 0),.148*v, .72*v if sp and batwing else .083*c]
  r['head']=[.36*e,.21*c,.09*v]
  if batwing:r['jaw'][0]=.19*e*(1-cos(5*u))
  if bee0:r['tail'][0]=.1*v
  for s,k in sides:
   w=.134 if bee0 else .31
   a=(1.37 if id=='butterfly' else -1.17 if batwing else -.1) if rest else w+(.65 if walk else .84 if run else .21 if e else .416)*flap
   if sp and id=='butterfly':a=.08+.095*flap
   r['wing_'+k]=[.068*v,s*.132*c,s*a]
   if batwing:r['wrist_'+k][2]=s*(.31*sin(u*flaps-.9) if not rest else -.72)
   if bee0:
    for j in range(3):r['leg_'+k+str(j)][0]=.12*v-.35*e+.04*j
  if walk:stride=.359 if run else .225
 elif id in ('hermit','redcrab'):
  if id=='hermit':
   r['head'][0]=.32*e+.37*rest+.49*sp*(1-c)
  r['body'][2]=.029*v
  for s,k in sides:
   r['claw_'+k]=[-.51*e*(1+sin(3*u+s))-.51*(1-c)*sp*(id=='redcrab'),-s*.46*e,s*.116*c]
   for j in range(4):
    a=u+pi*j+s*pi/2
    r['leg_'+k+str(j)]=[0,.11*sin(a) if walk else .017*v,s*(.206*max(0,cos(a)) if walk else .026*v)]
  if walk:move[0]=.039*v
 else:return extra_pose(act,t,r)
 return r,move/h,stride/h

def lioness():
 coat='bc834d';cream='e7c397'
 bone('body',[0,.372,0]);bone('chest',[0,.38,.16]);bone('neck',[0,.439,.242],'chest');bone('head',[0,.49,.328],'neck');bone('jaw',[0,.463,.413],'head')
 def bind(p):
  w=smooth(.001,.229,p[:,2]);return dict(body=1-w,chest=w)
 tube([[0,.365,-.389],[0,.381,-.29],[0,.393,-.113],[0,.367,.1],[0,.38,.22],[0,.416,.319]],[(.002,.012),(.12,.146),(.103,.118),(.141,.166),(.133,.165),(.034,.049)],shade(coat,6,38),bind,34,6)
 tube([[0,.401,.14],[0,.44,.223],[0,.497,.338],[0,.496,.399]],[.137,.136,.108,.068],shade(coat,7,38),'neck',26)
 ball([0,.506,.389],[.111,.104,.117],shade('c68a51',8,32),'head',m=36)
 ball([0,.492,.466],[.059,.061,.086],shade(coat),'head',(-.34,0,0),24)
 for s,k in sides:
  ear=bone('ear_'+k,[s*.072,.566,.344],'head')
  ball([s*.094,.591,.343],[.045,.054,.021],brown,ear,(-.19,s*.341,-.4*s),24)
  ball([s*.094,.592,.356],[.038,.047,.016],shade('deb885'),ear,(-.19,s*.34,-s*.4),24)
  ball([s*.055,.513,.482],[.027,.015,.012],'39231c','head',(.05,s*.43,s*.19))
  ball([s*.056,.514,.488],.012,'d5a650','head')
  ball([s*.057,.514,.496],.008,black,'head');ball([s*.058,.519,.502],.003,ivory,'head',m=10)
  ball([s*.033,.458,.503],[.049,.034,.056],shade(cream,6,20),'head')
  for i in range(4):
   q=[s*.054,.453+i*.005,.543-i*.001]
   tube([q,[s*.104,.449+i*.006,.57],[s*.142,.436+i*.011,.583]],[.001,.0008,.00025],ivory,'head',6,2,(0,1,0))
  for front in (True,False):
   z=.21 if front else -.279;x=.084*s
   b=bone(('front_leg_' if front else 'back_leg_')+k,[x,.374,z],'chest' if front else 'body')
   q=[[x,.477,z-.018],[x,.343,z],[x,.226,z-.043],[x,.104,z-.011],[x,.039,z]] if front else [[x,.478,z],[x,.355,z+.03],[x,.238,z+.089],[x,.139,z-.02],[x,.035,z+.011]]
   tube(q,[.017,.066 if front else .081,.045 if front else .053,.026,.024],shade(coat,6,13),b,20,5)
   ball([x,.031,z+.023],[.042,.03,.06],shade(coat),b)
   for j in [-1,0,1]:ball([x+j*.022,.021,z+.069-.006*abs(j)],[.016,.02,.023],shade(cream),b)
 ball([0,.482,.55],[.036,.018,.017],'49302b','head')
 ball([0,.43,.489],[.06,.021,.054],black,'jaw')
 ball([0,.422,.493],[.056,.024,.051],cream,'jaw')
 bone('tail',[0,.417,-.324]);bone('tail_2',[0,.213,-.466],'tail')
 def tail(p):
  w=smooth(.26,.135,p[:,1]);return dict(tail=1-w,tail_2=w)
 tube([[0,.42,-.307],[0,.394,-.409],[0,.199,-.468],[.036,.092,-.497],[.144,.068,-.51]],[.024,.019,.014,.012,.01],shade(coat),tail,12,6,(0,0,1))
 ball([.148,.066,-.505],[.045,.021,.019],shade('543123'),'tail_2',(0,-.24,0))
 finish()
def treefrog():
 bone('body',[0,.205,0]);bone('head',[0,.26,.142]);bone('jaw',[0,.221,.215],'head')
 ball([0,.212,-.051],[.167,.136,.31],shade('59a832',8,58),ang=(-.26,0,0),m=30)
 ball([0,.271,.19],[.215,.128,.185],shade('6ab139',5,45),'head',m=30)
 ball([0,.216,.211],[.203,.074,.161],shade('eadba9'),'jaw',m=24)
 for s,k in sides:
  ball([s*.135,.353,.238],[.085,.096,.093],shade('60942c'),'head',m=24)
  ball([s*.155,.367,.276],[.076,.077,.069],'d93c17','head',m=24)
  ball([s*.191,.374,.326],[.016,.057,.018],black,'head',(0,s*.621,0))
  ball([s*.196,.396,.339],.011,ivory,'head')
  ball([s*.055,.3,.36],[.006,.009,.006],brown,'head')
  for front in (True,False):
   z=.15 if front else -.195
   b=bone(('front_leg_' if front else 'back_leg_')+k,[s*.096,.214,z])
   path=[[s*.097,.213,.15],[s*.243,.132,.038],[s*.233,.037,.276]] if front else [[s*.086,.156,-.188],[s*.212,.194,-.026],[s*.295,.071,-.309],[s*.317,.03,-.095]]
   tube(path,[.048,.042,.022] if front else [.077,.068,.041,.023],shade('75b333',7,22),b,16,5)
   if not front:ball([s*.159,.192,-.081],[.043,.065,.157],'347997',b,m=18)
   for j in range(-1,3):
    p=A(path[-1]);tip=p+[s*(j-.19)*.068,-p[1]+.015,.119-.024*abs(j)]
    tube([p,tip],[.015,.008],'f4831f',b,8);ball(tip,[.023,.014,.024],'ff9829',b,m=12)
 finish()
def lights():
 bone('body',[0,.422,0])
 for j in range(7):
  p=A([.38*sin(2.44*j),.4+.27*sin(j*1.76),.404*cos(j*2.44)])
  b=bone('bug_'+str(j),p+[0,-.092,0]);tip=bone('lamp_'+str(j),p,b)
  ball(p,[.021,.02,.052],black,b)
  ball(p+[0,0,.036],[.019,.019,.021],'b54821',b)
  ball(p+[0,0,-.052],[.018,.017,.027],'edff45',tip)
  for s,k in sides:
   ball(p+[s*.025,.012,-.015],[.013,.004,.051],'acb09c',b,(.19,-s*.62,0),12)
   tube([p+[s*.009,.006,.046],p+[s*.022,.014,.081]],[.002,.001],black,b,6)
 finish()
def star():
 bone('body',[0,.066,0]);ball([0,.071,0],[.164,.061,.164],shade('d45824',12),m=26)
 for j in range(5):
  u=j*tau/5;d=A([sin(u),0,cos(u)])
  b=bone('arm_'+str(j),d*.109+[0,.066,0])
  path=[d*a+[0,h,0] for a,h in [(.041,.076),(.166,.066),(.366,.037),(.466,.016)]]
  tube(path,[(.11,.062),(.091,.059),(.045,.034),(.008,.009)],shade('e36e33',12,44),b,16,4,(cos(u),0,-sin(u)))
  for a in np.linspace(.121,.434,10):
   for s in [-1,0,1]:
    ball(d*a+A([0,.17-.296*a-.011*abs(s),0])+A([cos(u),0,-sin(u)])*(.47-a)*s*.153,.016-.02*a,'ffbf77',b,m=8)
 finish()
def reef_fish():
 horse=id=='seahorse'
 bone('body',[0,.49,0]);bone('head',[0,.778,.012] if horse else [0,.45,.15])
 if horse:
  bone('tail',[0,.329,-.011]);bone('tail_tip',[0,.096,-.158],'tail')
  tube([[0,.272,.016],[0,.479,.028],[0,.656,-.067],[0,.792,-.027]],[.061,.128,.074,.094],shade('e9a32e',11,17),'body',22,6)
  ball([0,.811,.026],[.102,.104,.149],shade('e5a030',10),'head',m=26)
  tube([[0,.817,.06],[0,.766,.172],[0,.735,.295]],[.077,.031,.036],gold,'head',18)
  eyes([.086,.833,.074],.027,brown)
  tube([[0,.346,.021],[0,.17,.034],[0,.084,-.072],[0,.101,-.186],[0,.181,-.21],[0,.195,-.133],[0,.15,-.133]],[.073,.054,.037,.025,.02,.014,.003],shade('e19626'),lambda p:{'tail':smooth(-.17,-.072,p[:,2]),'tail_tip':1-smooth(-.17,-.072,p[:,2])},16,6)
  for j in range(7):
   a=.348+.056*j
   ball([0,a,-.083-.021*j],[.017,.029,.046],shade('b5632a'),m=10)
  for j in range(4):tube([[0,.875,-.074+j*.035],[0,.971-.019*abs(j-2),-.112+j*.046]],[.031,.002],gold,'head')
 else:
  bone('tail',[0,.445,-.179]);bone('tail_tip',[0,.445,-.284],'tail')
  def stripes(p,n):
   v=p[:,2]+.124*(p[:,1]-.46)
   return np.where((abs(np.sin(18*v+.17))<.389)[:,None],[29,36,50],[224,211,159])+rng.normal(size=(len(p),1))*6
  ball([0,.445,0],[.088,.271,.293],stripes,m=52)
  for s in [-1,1]:
   tube([[0,.461+s*.17,.069],[0,.461+s*.31,-.093],[0,.461+s*.437,-.252]],[(.027,.161),(.016,.089),(.002,.004)],shade('ca8e34',11),'body',14,7)
  tube([[0,.446,-.195],[0,.446,-.28],[0,.446,-.429]],[(.04,.109),(.02,.047),(.007,.153)],shade('ebae43',11),'tail_tip',18,5)
  ball([0,.432,.241],[.054,.068,.079],shade('dfac3b'),'head')
  eyes([.051,.483,.216],.029,gold)
  for s in [-1,1]:tube([[s*.021,.354,.116],[s*.042,.128,.022],[s*.053,.03,-.087]],[.009,.004,.001],'ffdfa3')
 for s,k in sides:
  b=bone('fin_'+k,[s*.059,.561,-.018] if horse else [s*.062,.428,.09])
  ball(bones[b][1]+[s*.048,0,-.051],[.011,.043,.088],'ffce70',b,(.18,-s*.65,0))
 finish()
def reef():
 bone('body',[0,.189,0])
 if id=='giantclam':
  for j in [1,-1]:
   b=bone('valve_'+str(j),[0,.251,-.267])
   a,t=np.meshgrid(np.linspace(-pi*.49,pi*.49,86),np.linspace(.01,1,24))
   length=.723*(1+.065*np.cos(12*a));z=length*np.cos(a)*t-.267;x=.681*length*np.sin(a)*t
   h=(.191*np.sin(t*2.07)+.046*np.cos(a*12)*t)*np.cos(a*.63)
   P=np.stack((x,.251+j*h,z),-1)
   N=unit(np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1)))*j
   put(P,N,grid(*a.shape),shade('c9ad8b',8),b)
   tube(P[-1],np.full(86,.014),'f7e4bb',b,8,1,(0,1,0))
   tube(P[-1]*[.95,1,.95]-[0,.027*j,0],np.full(86,.023),shade('2774a1',17),b,10,1,(0,1,0))
  ball([0,.251,.025],[.217,.052,.167],shade('415480',14))
 elif id=='anemone':
  tube([[0,0,0],[0,.214,0],[0,.312,0]],[.221,.162,.274],shade('bd5b4a'),m=36)
  ball([0,.292,0],[.281,.055,.281],shade('ee9360'),m=32)
  for j in range(12):
   u=tau*j/12;d=A([sin(u),0,cos(u)]);b=bone('tendril_'+str(j),d*.142+[0,.279,0])
   for i in range(4):
    p=d*(.064+.053*i)+[0,.306,0];end=p+d*(.076+i*.046)+[.048*sin(j+i),rng.uniform(.197,.405),.046*cos(j+i)]
    tube([p,p*.6+end*.4+d*.072,end],[.022,.019,.013],shade('ea8669' if i%2 else 'f3a874'),b,9,5)
    ball(end,.023,'ffdd98',b,m=10)
 else:
  ball([0,.064,0],[.346,.067,.221],shade('926a55',12),m=22)
  for j in range(9):
   u=j*2.4;d=A([sin(u),0,cos(u)]);p=d*.117+[0,.041,0];b=bone('polyp_'+str(j),p)
   end=p+d*.216+[0,.51+.199*sin(j),0]
   tube([p,p*.5+end*.5+d*.035,end],[.058,.043,.022],shade('dd6144',10),b,13,5)
   ball(end,.023,'f69b79',b)
   for l in range(5):
    q=p+(end-p)*(.23+l*.137)
    tip=q+[.107*cos(l*2+j),.131,.092*sin(l*2+j)]
    tube([q,tip-[0,.086,0],tip],[.033,.024,.016],shade('e77353'),b,10,4)
    ball(tip,.017,'ffaf8b',b,m=10)
 finish()
def extra_build():
 {'lioness':lioness,'treefrog':treefrog,'fireflies':lights,'seastar':star,'seahorse':reef_fish,'angelfish':reef_fish}.get(id,reef)()
def extra_pose(act,t,r):
 u=t*tau;v=sin(u);c=cos(u);sp=act=='special';a=.5*(1-c);h=bones['body'][1][1];m=A([0.,0.,0.])
 if id=='lioness':
  r['chest'][0]=.013*v;r['neck'][0]=-.16*a*sp;r['head']=[.041*c,(.79 if sp else .204)*v,.064*v]
  r['tail'][1]=.22*c;r['tail_2'][1]=.43*sin(2*u-.61)
  for s,k in sides:r['ear_'+k][1]=s*.31*sin(2*u+s)
 elif id=='treefrog':
  jump=sp*max(0,-cos(u))**2
  m[1]=.443*jump;r['body'][0]=-.43*jump*v;r['head'][1]=.198*v
  for s,k in sides:
   r['back_leg_'+k][0]=.931*jump;r['front_leg_'+k][0]=-.49*jump
 elif id=='fireflies':
  for j in range(7):
   r['bug_'+str(j)]=[.34*cos(u+j),.51*sin(u+j),.316*sin(2*u+j)]
   r['lamp_'+str(j)][0]=1.54*(1+cos((2 if sp else 1)*u+j))
 elif id=='seastar':
  for j in range(5):
   q=tau*j/5;l=(.65 if sp else .107)*(.5+.5*cos(u+j))
   r['arm_'+str(j)]=[-l*cos(q),.039*v,l*sin(q)]
 elif id=='jellyfish':
  m[1]=.114*v
  for j in range(8):
   q=tau*j/8;l=(.315 if sp else .148)*v
   r['bell_'+str(j)]=[l*cos(q),0,-l*sin(q)];r['thread_'+str(j)]=[.143*sin(2*u+j),0,.126*cos(u+j)]
 elif id in ('seahorse','angelfish'):
  m[1]=.043*v;r['body'][1]=.18*c;r['head'][0]=.094*v
  if id=='seahorse':r['tail'][0]=.19*v;r['tail_tip'][0]=(.84 if sp else .28)*v
  else:r['tail'][1]=.291*v;r['tail_tip'][1]=.32*sin(u-.42)
  for s,k in sides:r['fin_'+k][1]=s*(.73 if sp else .27)*sin(4*u)
 elif id=='giantclam':
  for s,k in sides:r['valve_'+str(s)][0]=s*(.203 if sp else .057)*a
 elif id=='coral':
  for j in range(9):r['polyp_'+str(j)][2]=(.024 if sp else .009)*sin(u+.53*j)
 else:
  for j in range(12):
   q=tau*j/12;l=.59*a if sp else .097*v
   r['tendril_'+str(j)]=[-l*cos(q)+.154*sin(u+j),0,l*sin(q)+.173*cos(u+j)]
 return r,m/h,0

def build(name):
 global bones,parts,count,id,rng
 id=name;bones={};parts=[];count=0;rng=np.random.default_rng(528)
 if id in ('ostrich','pelican','flamingo'):waders()
 elif id=='meerkat':imported(id,sentinel)
 elif id=='sloth':sloth()
 else:habitat()
 clips()
if __name__=='__main__':
 for name in sys.argv[1:]:build(name)
