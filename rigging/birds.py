"""Rig a simplified Grab3D bird with named bones. Run from repository root.
python rigging/birds.py hen /path/to/chicken-s.glb
Input is a single, untransformed mesh, float32 positions/normals/UVs, JPEG color.
"""
import numpy as np, json,struct,sys
from pathlib import Path
from scipy.spatial.transform import Rotation as Rot
from math import sin,cos
# sagittal landmarks in original model height units, (height, forward)
# pelvis, neck base, skull, jaw, tail, wing, knee, hock, ankle, half stance
SPEC={
 'hen':[(.44,.03),(.59,.218),(.837,.308),(.866,.386),(.55,-.262),(.556,.163),(.338,.099),(.161,.004),(.028,.051),.114],
 'eagle':[(.39,.092),(.695,.198),(.862,.254),(.89,.362),(.243,-.139),(.65,.166),(.32,.219),(.16,.126),(.077,.16),.102],
 'owl':[(.387,.055),(.598,.082),(.741,.101),(.763,.234),(.251,-.127),(.569,.093),(.264,.128),(.133,.059),(.06,.098),.078],
 'parrot':[(.49,.267),(.668,.339),(.842,.407),(.856,.509),(.41,.007),(.676,.315),(.471,.372),(.356,.277),(.296,.328),.061],
 'penguin':[(.26,-.02),(.742,.018),(.89,.015),(.941,.095),(.145,-.112),(.72,.049),(.187,.035),(.086,-.044),(.033,-.023),.077]}
def smooth(a,b,u):
 t=np.clip((u-a)/(b-a),0,1);return t*t*(3-2*t)
def align(id,p,n):
 p/=p[:,1].max()
 def turn(axis,deg,pivot,w=1.):
  r=Rot.from_euler(axis,deg*np.broadcast_to(w,len(p))[:,None],degrees=True)
  p[:]=r.apply(p-pivot)+pivot;n[:]=r.apply(n)
 x,y,z=p.T
 if id=='owl':
  turn('y',-31,(0,0,0),1-smooth(.56,.76,y))
  p[:,0]-=.053*smooth(.53,.74,y)
 if id=='parrot':
  turn('y',-77,(.017,.873,.408),smooth(.67,.814,y))
  p[:,0]+=.024
 if id=='penguin':turn('y',-21,(0,.89,.02),smooth(.72,.87,y))
 if id in ('parrot','eagle','owl','penguin'):
  # Clear the floor with long feathers without moving the talons.
  pivot,ang,a,b=dict(parrot=(.30,23,.30,-.30),eagle=(-.04,18,.04,-.25),owl=(-.045,23,.01,-.19),penguin=(-.08,13,-.07,-.20))[id]
  turn('x',ang,(0,SPEC[id][4][0],pivot),smooth(a,b,z)*(1-smooth(.38,.64,y)))
 # Balance toe pads on the same horizontal plane.
 dz=dict(hen=-.06,eagle=.01,owl=-.045,parrot=.17,penguin=-.079)[id]
 foot=(z>dz)&(y<SPEC[id][8][0]+.048)
 floor=[]
 for sign in [1,-1]:
  f=foot&(x*sign>0)
  floor.append(float(y[f].min()))
 offset=min(floor)
 y-=offset
 for h,s in zip(floor,[1,-1]):
  y[:]-=(h-offset)*smooth(0,.045,x*s)*smooth(.155,.04,y)*smooth(dz-.04,dz,z)
 return offset
def bind(id,p,h):
 x,y,z=p.T;u=np.abs(x)
 S=[(a-h,b) for a,b in SPEC[id][:-1]];w=SPEC[id][-1]
 bones={};weights={}
 def add(key,parent,i,side=0):
  a,b=S[i];bones[key]=(parent,[side,a,b]);weights[key]=np.zeros(len(y))
 add('body',None,0);add('neck','body',1);add('head','neck',2);add('jaw','head',3);add('tail','body',4)
 neck= smooth(S[1][0]-.09,S[1][0]+.082,y)
 if id=='hen':neck*=smooth(.025,.2,z)
 if id=='parrot':neck*=smooth(.155,.32,z)
 head=neck*smooth(S[2][0]-.087,S[2][0]+.025,y)
 jy,jz=S[3]
 slope=dict(hen=-.18,eagle=-.08,parrot=.22,owl=-.3,penguin=.10)[id]
 jaw=head*smooth(jz-.009,jz+.032,z)*smooth(.008,-.008,y-jy-slope*(z-jz))
 weights.update(neck=neck-head,head=head-jaw,jaw=jaw)
 tailmask=smooth(S[4][1]+.052,S[4][1]-.114,z)*(1-neck)
 if id=='hen':tailmask*=smooth(.37,.59,y)
 elif id=='penguin':tailmask*=smooth(.34,.12,y)
 else:tailmask*=smooth(S[4][0]+.19,S[4][0]-.03,y)
 weights['tail']=tailmask
 spare=1-neck-tailmask
 for side,k in [(1,'l'),(-1,'r')]:
  leg,hock,foot=['bird_'+n+'_'+k for n in ('leg','hock','foot')]
  add(leg,'body',6,w*side);add(hock,leg,7,w*side);add(foot,hock,8,w*side)
  wing='wing_'+k;add(wing,'body',5,side*dict(hen=.163,eagle=.177,owl=.159,parrot=.098,penguin=.121)[id])
  sep=smooth(-.025,.025,x*side)
  a=S[6][0];b=S[7][0];c=S[8][0]
  lo=dict(hen=-.085,eagle=-.012,owl=-.05,parrot=.147,penguin=-.111)[id]
  legmask=sep*spare*smooth(a+.037,b+.02,y)*smooth(lo,lo+.066,z)
  if id=='penguin':legmask*=smooth(.202,.145,u)
  low=legmask*smooth(b+.043,b-.024,y)
  tip=low*smooth(c+.052,c+.010,y)
  weights[leg]=legmask-low;weights[hock]=low-tip;weights[foot]=tip
  if id=='penguin':wingmask=smooth(.137,.184,u)*smooth(.17,.26,y)
  else:
   zmax=dict(hen=.25,eagle=.21,parrot=.38,owl=.182)[id]
   width=dict(hen=.135,eagle=.162,parrot=.071,owl=.132)[id]
   wingmask=smooth(width-.026,width+.054,u)*smooth(zmax+.06,zmax-.09,z)*smooth(b,a,y)
  weights[wing]=(spare*sep-legmask)*wingmask
 weights['body']=np.maximum(0,1-sum(weights.values()))
 W=np.asarray(list(weights.values())).T;J=np.argsort(-W,axis=1)[:,:4];W=np.take_along_axis(W,J,axis=1);W/=W.sum(1)[:,None]
 return bones,J.astype('u1'),W.astype('f4')
# Center, approximate eye normal, radius, feather color. In aligned mesh space.
EYES={'hen':([.045,.89,.35],(.97,.23),.010,[177,84,51]),
      'owl':([.058,.786,.209],(.18,.98),.026,[134,106,67]),
      'eagle':([.045,.894,.35],(.64,.77),.015,[196,174,132]),
      'parrot':([.049,.688,.49],(1,.05),.009,[220,208,197]),
      'penguin':([.044,.947,.083],(.97,.23),.014,[80,40,38])}
def lids(id,d,tex,bones,J,W,ix):
 from PIL import Image
 import io
 im=np.asarray(Image.open(io.BytesIO(tex)).convert('RGB'),dtype=float)
 def color(rgb):
  a=im[::3,::3];j,i=np.unravel_index(np.argmin(((a-rgb)**2).sum(2)),a.shape[:2]);return [(i*3+.5)/im.shape[1],(j*3+.5)/im.shape[0]]
 eye,normal,r,col=EYES[id];pal=[color(col),color([44,32,25])]
 P=d['POSITION'];tri=P[ix.reshape(-1,3)]
 for s,side in [(1,'l'),(-1,'r')]:
  e=np.array(eye);e[0]*=s
  if id=='owl':e[0]+=.011
  if id=='parrot':e=np.array([.093,.682,.473] if s>0 else [.008,.704,.506])
  n=np.array([normal[0]*s,0,normal[1]]);n/=np.linalg.norm(n)
  up=np.array([0,1.,0]);tan=np.cross(up,n)
  # Intersect a ray with the actual facial surface.
  v=tri-e;xy=np.stack((v@tan,v@up),-1)
  sub=xy[(xy.min(1)<=0).all(1)&(xy.max(1)>=0).all(1)]
  pts=tri[(xy.min(1)<=0).all(1)&(xy.max(1)>=0).all(1)]
  A=np.concatenate([sub,np.ones((*sub.shape[:2],1))],2)
  ok=np.abs(np.linalg.det(A))>1e-12
  w=np.linalg.inv(A[ok])[:,2,:];pts=(w[:,:,None]*pts[ok]).sum(1)[w.min(1)>-1e-5]
  if len(pts):e=e+np.max((pts-e)@n)*n
  pivot=e-1.92*r*n
  bone=len(bones);bones['lid_'+side]=('head',pivot.tolist())
  vertices=[];uv=[];indices=[]
  for k in range(12):
   u=-1+2*k/11;v=np.sqrt(max(0,1-u*u))
   for j,q in enumerate([-1,-.23,-.23,-.08,-.08,1]):
    vertices.append(e+tan*u*r*1.12+up*r*q*v+n*r*((.61 if id=='penguin' else .28)-.31*(u*u+q*q*v*v)))
    uv.append(pal[1 if j in (2,3) else 0])
   if k:
    for m in [0,2,4]:
     a=len(d['POSITION'])+(k-1)*6+m
     indices.extend([a,a+6,a+1,a+1,a+6,a+7])
  rest=Rot.from_rotvec(-1.55*tan)
  d['POSITION']=np.vstack([d['POSITION'],rest.apply(vertices-pivot)+pivot]).astype('f4')
  d['NORMAL']=np.vstack([d['NORMAL'],np.tile(rest.apply(n),(len(uv),1))]).astype('f4')
  d['TEXCOORD_0']=np.vstack([d['TEXCOORD_0'],uv]).astype('f4')
  J=np.vstack([J,np.tile([bone,0,0,0],(len(uv),1))]).astype('u1')
  W=np.vstack([W,np.tile([1,0,0,0],(len(uv),1))]).astype('f4')
  ix=np.concatenate([ix.flatten(),indices])
 return J,W,ix

def build(id,path):
 with open(path,'rb') as f:
  n=struct.unpack('<I',f.read(20)[12:16])[0];g=json.loads(f.read(n));f.read(8);b=f.read()
 def buf(i):
  a=g['bufferViews'][i];s=a.get('byteOffset',0);return b[s:s+a['byteLength']]
 def get(i):
  a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];return np.ndarray((a['count'],dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4)[a['type']]),{5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']],buffer=buf(a['bufferView']),offset=a.get('byteOffset',0),strides=(v['byteStride'],4) if 'byteStride' in v else None).copy()
 pr=g['meshes'][0]['primitives'][0];d={k:get(i) for k,i in pr['attributes'].items()};ix=get(pr['indices']);tex=buf(g['images'][0]['bufferView'])
 p=d['POSITION'];h=align(id,p,d['NORMAL']);bones,J,W=bind(id,p,h)
 J,W,ix=lids(id,d,tex,bones,J,W,ix);p=d["POSITION"]
 chunks=bytearray();views=[];acc=[];nodes=[];mats=[]
 def chunk(data):
  views.append(dict(buffer=0,byteOffset=len(chunks),byteLength=len(data)));chunks.extend(data);chunks.extend(bytes(-len(data)%4));return len(views)-1
 def put(a,typ='VEC3',ct=5126,**kw):
  acc.append(dict(bufferView=chunk(a.tobytes()),type=typ,count=len(a),componentType=ct,**kw));return len(acc)-1
 names=list(bones)
 for key,(par,pos) in bones.items():
  mat=np.eye(4);mat[3,:3]=-np.array(pos);mats.append(mat)
  t=np.array(pos)
  if par:t-=bones[par][1];nodes[names.index(par)].setdefault('children',[]).append(len(nodes))
  nodes.append(dict(name=key,translation=t.tolist()))
 nodes.append(dict(name=id,mesh=0,skin=0))
 attrs=dict(POSITION=put(p,min=p.min(0).tolist(),max=p.max(0).tolist()),NORMAL=put(d['NORMAL']),TEXCOORD_0=put(d['TEXCOORD_0'],'VEC2'),JOINTS_0=put(J,'VEC4',5121),WEIGHTS_0=put(W,'VEC4'))
 prim=dict(attributes=attrs,indices=put(ix.astype('<u4'),'SCALAR',5125),material=0)
 skin=dict(joints=list(range(len(names))),skeleton=0,inverseBindMatrices=put(np.array(mats,'<f4'),'MAT4'))
 mat=dict(doubleSided=True,pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=0,roughnessFactor=.88))
 img=dict(bufferView=chunk(tex),mimeType='image/jpeg')
 out=dict(asset=dict(version="2.0",generator='Animals database / birds',copyright="Grab3D CC0, adapted"),scene=0,scenes=[dict(nodes=[0,len(names)])],nodes=nodes,skins=[skin],meshes=[dict(primitives=[prim])],materials=[mat],textures=[dict(source=0)],images=[img],accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(chunks))])
 js=json.dumps(out,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
 raw=struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(chunks),len(js),b'JSON')+js+struct.pack('<I4s',len(chunks),b'BIN\0')+chunks
 Path('test_models/'+id+'.glb').write_bytes(raw)
 Path('maps/'+id+'.json').write_text(json.dumps({k:k for k in names},indent=1)+'\n')
 print(id,h,p.min(0),p.max(0),len(raw))
if __name__=='__main__':build(*sys.argv[1:])
