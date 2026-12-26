"""Start with s_<name>.glb in rigging/work. Grab3D meshes simplified to 52k faces, Mint originals unchanged."""
import sys
sys.path.insert(0,'rigging/prepare')
from rl import load,normals
import numpy as np
from PIL import Image
S=lambda x,a,b:(lambda u:u*u*(3-2*u))(np.clip((x-a)/(b-a),0,1))
O='rigging/work/'
for a,src in zip(['giraffe','hippo','camel','monkey','fennec'],['giraffe','hippopotamus','dromedary-camel','olive-baboon','kit-fox']):
 path=O+'s_'+src+'.glb'
 v,f,uv,m=load(path);n=normals(path)
 v[:,1]-=v[:,1].min()
 x,y,z=v.T
 if a=='camel': z+=np.tanh(20*x)*.084*S(-y,-1.17,-.1)
 if a=='monkey':
  z-=np.tanh(24*x)*(.084-.032*S(z,-.05,.26))*S(-y,-.75,-.16)
  y-=.04*S(-y,-.36,0)*S(-z,-.28,.15)
  y[:]=np.maximum(0,y)
 if a=='fennec':
  ear=S(y,1.18,1.48)
  x*=1+.15*ear+.09*S(z,.50,.74)
  y+=.07*ear
  z-=.044*S(z,.76,.95)
 np.savez(O+a+'.npz',v=v,f=f,uv=uv,n=n)
 for b,k in [(m.baseColorTexture,'color'),(m.normalTexture,'normal')]:
  im=b.convert('RGB') if b else Image.new('RGB',(8,8),(128,128,255));im.thumbnail((1536,1536));im.save(O+a+'_'+k+'.jpg',quality=89)
