import sys;sys.path.insert(0,'rigging/prepare')
from rl import load,smooth_normals
import numpy as np,trimesh
from PIL import Image
v,f,uv,m=load('rigging/work/s_arctic-wolf.glb');v0=v.copy();v[:,0]-=np.where(v[:,2]>.55,-.045,0)*0
S=lambda x,a,b:(lambda u:u*u*(3-2*u))(np.clip((x-a)/(b-a),0,1))
x,y,z=v.T.copy()
c=-.03*0
# middle line: the head sits at x=-.055, the body at -.03
mid=-.03-.022*S(z,.3,.65);x=x-mid
# tail first (behind and below the rump): fuller and longer, swung into the middle
tm=(z<-.50)&(y<.93);k=S(-z,.50,.60)*S(-(y-.95),0,.05)
A=np.array([0,.86,-.50]);B=np.array([.10,.27,-.78]);ax=(B-A);L=np.linalg.norm(ax);ax/=L;P=np.c_[x,y,z];t=(P-A)@ax;C=A+t[:,None]*ax;r=P-C
ax2=np.array([0,-.52,-.62]);ax2/=np.linalg.norm(ax2)
K=np.cross(ax,ax2);s=np.linalg.norm(K);co=ax@ax2;K/=s;Km=np.array([[0,-K[2],K[1]],[K[2],0,-K[0]],[-K[1],K[0],0]]);R=np.eye(3)+s*Km+(1-co)*Km@Km
T=A+(t*1.22)[:,None]*ax2+(r@R.T)*(1+.55*S(t,.05,.3))[:,None];P=P*(1-k[:,None])+T*k[:,None];tail=k;x,y,z=P.T
# ears smaller and rounder
hm=S(z,.50,.60)
for sd in(1,-1):
    e=S(y,1.03,1.09)*(np.sign(x)==sd)*hm;b=np.array([sd*.10,1.055,.625]);sc=1-.42*e
    x=b[0]+(x-b[0])*(1-.25*e);y=b[1]+(y-b[1])*sc;z=b[2]+(z-b[2])*(1-.15*e)
# shorter, finer muzzle; rounder, bigger head
mz=S(z,.68,.74);z=np.where(z>.70,.70+(z-.70)*.72,z);x=x*(1-.10*mz)
h=S(z,.46,.60)*S(y,.70,.85);ctr=np.array([0,.95,.60]);q=1+.15*h;x=ctr[0]*0+x*q;y=ctr[1]+(y-ctr[1])*q;z=ctr[2]+(z-ctr[2])*q
# finer nose and muzzle, wide forehead
g=S(z,.735,.80);x=x*(1-.30*g);y=.875+(y-.875)*(1-.24*S(z,.79,.83)*(abs(y-.875)<.09))
# short legs, round body
nl=1-tail
yl=np.where(y<.07,y,np.where(y<.45,.07+(y-.07)*.55,y-.38*.45));y=y*(tail)+yl*nl-tail*.38*.45
b=np.exp(-((z-.0)/.42)**2)*S(y,.28,.45)*nl;x=x*(1+.10*b)
for sd in(1,-1):
  for zc in(.40,-.36):
    g=S(-y,-.30,-.18)*(np.sign(x)==sd)*np.exp(-((z-zc)/.16)**4)*nl;x=x+(x-sd*.12)*.18*g;z=z+(z-zc)*.12*g
z=np.where(z>.35,z-.05,np.where(z<-.30,z+.05,z-.05*np.sin(np.clip((z+.30)/.65,0,1)*np.pi-np.pi/2)))
v=np.c_[x,y,z];v[:,1]-=v[:,1].min() if 0 else 0
# coat: white with a cool shade, dark eyes
im=np.asarray(m.baseColorTexture.convert('RGB')).astype(np.float32)/255;H,W=im.shape[:2]
l=im@np.array([.3,.59,.11],np.float32);gray=np.repeat(l[...,None],3,2);sat=im.max(2)-im.min(2)
dark=np.clip((.33-l)/.12,0,1)[...,None];white=np.clip(.70+.24*(l-.45)/.5,.40,.93)[...,None]*np.array([.975,.985,1.]);new=white*(1-dark)+gray*.55*dark
from PIL import ImageDraw
def paint(keep):  # texture pixels that belong to these triangles only
    I=Image.new('L',(W,H));d=ImageDraw.Draw(I)
    for t in f[keep]: d.polygon([(float(uv[i,0]%1*W),float((1-uv[i,1]%1)*H)) for i in t],fill=255,outline=255)
    return np.asarray(I)>0
C0=v0[f].mean(1);fx=C0[:,0]+.055
eye=paint((C0[:,2]>.68)&(C0[:,2]<.765)&(abs(C0[:,1]-.985)<.024)&(abs(fx)>.022)&(abs(fx)<.085))
nose=paint(((C0[:,2]>.77)&(C0[:,1]<.95)&(C0[:,1]>.80))|(C0[:,1]<.045))
new=np.where((nose|eye)[...,None],new,white)
iris=eye&(sat>.18)&(l<.72);new[iris]=im[iris]*np.array([.38,.26,.22])
new=np.where((eye&(l<.45))[...,None],im*.45,new)
m.baseColorTexture=Image.fromarray((np.clip(new,0,1)*255).astype(np.uint8));
trimesh.Trimesh(v,f,process=False,visual=trimesh.visual.TextureVisuals(uv=uv,material=m)).export('rigging/work/t_fox.glb')

sys.path.insert(0,'rigging')
from body import spread
NN=smooth_normals(v,f);k=S(v[:,2],.60,.66)[:,None];q=spread(v,f,NN,14);NN=NN*(1-k)+q*k
np.savez('rigging/work/t_fox.npz',v=v,f=f,uv=uv,n=NN)
