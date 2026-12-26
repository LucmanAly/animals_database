"""After using simp.mjs with 44000 target faces on each source, run from the repository root.
Use the s_<slug>.glb names under rigging/work, including s_polar-bear.glb.
"""
import sys;sys.path.insert(0,'rigging/prepare')
from rl import *
from PIL import Image
from scipy.spatial.transform import Rotation
S=lambda x,a,b:(lambda u:u*u*(3-2*u))(np.clip((x-a)/(b-a),0,1))
O='rigging/work/'
for i,a in enumerate(['cow','sheep','goat','zebra','bear']):
 f=O+'s_'+('polar-bear' if i==4 else a)+'.glb';v,t,u,m=load(f);n=normals(f)
 def yaw(rad,w=1,x=0,z=0):
  R=Rotation.from_euler('y',rad).as_matrix()
  v[:]+=((v-[x,0,z])@(R.T-np.eye(3)))*np.atleast_1d(w)[:,None];n[:]+=(n@(R.T-np.eye(3)))*np.atleast_1d(w)[:,None]
 if i==4:
  yaw(-.63);v[:,0]-=.117;
  from scipy.spatial import cKDTree
  import scipy.sparse as sp
  inds=np.where((v[:,1]<.47)&(v[:,2]>-.18))[0];q=cKDTree(v[inds]);N,L=sp.csgraph.connected_components(q.sparse_distance_matrix(q,.041))
  sign=np.tanh(v[:,0]*13)*S(v[:,2],-.25,.04)
  for j in np.argsort(-np.bincount(L))[:2]:
   idx=inds[L==j];sign[idx]=np.sign(v[idx,0].mean())
  v[:,2]-=(.177+.075*S(-v[:,1],-.3,-.10))*sign*S(-v[:,1],-.81,-.47)
  v[:,0]+=.089*sign*S(-v[:,1],-.185,-.03)
  yaw(.68,S(v[:,2],.25,.86)*S(v[:,1],.48,.67),0,.59);v[:,0]+=.007*S(v[:,2],.5,.85)
 if i==0:
  v[:,0]+=.086;yaw(-.61,S(v[:,2],.33,.78),0,.51);v[:,0]+=.036*S(v[:,2],.52,.92)
 if i==1:yaw(-.51,S(v[:,2],.19,.46),0,.30)
 if i==2:yaw(-.63,S(v[:,2],.23,.48),0,.31)
 if i==3:
  v[:,0]-=.015;yaw(.23,S(v[:,2],.45,.84),0,.48);v[:,0]-=.032*S(v[:,2],.4,.84);v[:,2]-= .088*np.sign(v[:,0])*S(-v[:,1],-.91,-.1)*S(-v[:,2],.32,.59)+.024*np.sign(v[:,0])*S(-v[:,1],-.8,-.1)*S(v[:,2],.1,.2)
 np.savez(O+a+'.npz',v=v,f=t,uv=u,n=n)
 for b,k in [(m.baseColorTexture,'color'),(m.normalTexture,'normal')]:
  im=b.convert('RGB') if b else Image.new('RGB',(8,8),(128,128,255));im.thumbnail((1536,1536));im.save(O+a+'_'+k+'.jpg',quality=88)
