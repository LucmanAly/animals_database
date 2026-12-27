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
 for act,sec in zip(['idle','walk','run','eat','sleep','special'],[4.4,{'sloth':4.4,'meerkat':.74,'pelican':1.23}.get(id,1.1),2.6 if id=='sloth' else .635,3.6,5,3.7]):
  samples=64
  frames=[pose(act,j/samples) for j in range(samples)];frames.append(frames[0])
  def keys(data):
   x=np.round(np.column_stack([np.linspace(0,sec,samples+1),data]),5)
   if np.ptp(x[:,1:],axis=0).max()==0:x=x[[0,-1]]
   return x.tolist()
  clip=dict(animal=id,action=act,seconds=sec,loop=True,move=keys([m for r,m,s in frames]),bones={k:keys([r[k] for r,m,s in frames]) for k in bones})
  if frames[0][2]:clip['stride']=round(frames[0][2],5)
  (folder/(act+'.json')).write_text(json.dumps(clip,separators=(',',':'))+'\n')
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
