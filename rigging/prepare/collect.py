import sys;sys.path.insert(0,'rigging/prepare')
from rl import *
from PIL import Image
S=lambda x,a,b:(lambda u:u*u*(3-2*u))(np.clip((x-a)/(b-a),0,1))
O='rigging/work/'
import shutil
for a,src in dict(lion='s_lion',tiger='s_tiger',horse='s_arabian-horse',fox='t_fox').items():
    Z=dict(np.load(f'rigging/work/t_{a}.npz'));v=Z['v']
    if a=='lion': v[:,0]+=.052*S(v[:,2],.2,.45)*S(-v[:,1],-.95,-.55)+.004*S(v[:,2],.8,1.1)*S(v[:,1],.95,1.1)
    if a=='tiger': v[:,0]+=.034*S(v[:,2],.45,.8)*S(v[:,1],.6,.85)
    v[:,1]-=np.quantile(v[:,1],.0005)
    np.savez(O+a+'.npz',**Z)
    m=load(f'rigging/work/{src}.glb')[3];m.baseColorTexture.convert('RGB').save(O+a+'_color.jpg',quality=88)
    n=m.normalTexture or load('rigging/work/s_arctic-wolf.glb')[3].normalTexture
    n.convert('RGB').save(O+a+'_normal.jpg',quality=85);print(a,m.baseColorTexture.size,n.size)
    if a in('lion','tiger'):shutil.copy(f'rigging/work/t_{a}.json',O+a+'.json')
