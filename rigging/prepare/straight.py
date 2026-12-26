import sys;sys.path.insert(0,'rigging/prepare')
from rig import *;from rl import load,normals
import trimesh,json,time
from scipy.ndimage import label
CFG=dict(
 lion=dict(f='lion',yaw=.47,mid=-.09,face=1.12,facey=(1.05,1.6),J=dict(body=(1.08,-.62),chest=(1.02,-.05),neck=(1.10,.55),neck_2=(1.24,.78),head=(1.34,.97),tail=(1.15,-.84),tail_2=(.98,-1.05),tail_3=(.70,-1.18),tail_tip=(.48,-1.32),front_leg=(.92,.72),front_elbow=(.68,.58),front_knee=(.22,.62),front_foot=(.07,.70),back_leg=(1.02,-.62),back_knee=(.66,-.50),back_hock=(.36,-.82),back_foot=(.07,-.70)),tip=(.40,-1.45),wx=(.15,.14)),
 tiger=dict(f='tiger',yaw=.726,mid=-.16,face=.78,facey=(.82,1.25),J=dict(body=(.85,-.42),chest=(.78,.0),neck=(.85,.42),neck_2=(.95,.58),head=(1.02,.72),tail=(.88,-.62),tail_2=(.65,-.78),tail_3=(.35,-.85),tail_tip=(.13,-.98),front_leg=(.72,.58),front_elbow=(.50,.45),front_knee=(.17,.50),front_foot=(.05,.58),back_leg=(.76,-.42),back_knee=(.47,-.32),back_hock=(.21,-.55),back_foot=(.05,-.42)),tip=(.07,-1.15),wx=(.13,.13)))
out={}
for a in sys.argv[1:]:
    c=CFG[a];v,f,uv,m=load(f'rigging/work/s_{c["f"]}.glb');cs,sn=np.cos(c['yaw']),np.sin(c['yaw']);Ry=np.array([[cs,0,sn],[0,1,0],[-sn,0,cs]]);v=v@Ry.T;nn=normals(f'rigging/work/s_{c["f"]}.glb')@Ry.T
    v[:,0]-=c['mid'];H=v[:,1].max()
    # feet: four clusters
    lo=v[v[:,1]<.05*H];hh,x,z=np.histogram2d(lo[:,0],lo[:,2],bins=60);L,n=label(hh>0,np.ones((3,3)));ft=[]
    for i in range(1,n+1):
        w=np.argwhere(L==i);ft.append((len(w),x[w[:,0]].mean(),z[w[:,1]].mean()))
    ft=[q for q in sorted(ft)[::-1] if q[2]>-.95*(H if a=='lion' else .75)][:4];ft.sort(key=lambda q:-q[2]);FT={}
    for fb,pair in(('front',ft[:2]),('back',ft[2:])):
        for s,q in zip('rl',sorted(pair,key=lambda q:q[1])):FT[fb,s]=q[1:]
    print(a,FT)
    # head yaw by mirror symmetry of the face
    fv=v[(v[:,2]>c['face'])&(v[:,1]>c['facey'][0])&(v[:,1]<c['facey'][1])]
    best=(9,)
    for y in np.radians(np.arange(5,60,1.5)):
        q=fv@np.array([[np.cos(-y),0,np.sin(-y)],[0,1,0],[-np.sin(-y),0,np.cos(-y)]]).T;top=q[q[:,2]>np.quantile(q[:,2],.45)];tr=cKDTree(top)
        for o in np.arange(-1.1,.3,.01):
            r=top[::7].copy();r[:,0]=2*o-r[:,0];e=np.minimum(tr.query(r)[0],.05).mean()
            if e<best[0]:best=(e,y,o)
    print(' head yaw',np.degrees(best[1]),best)
    J={}
    ty=best[1];d=np.array([np.sin(ty),0,np.cos(ty)])
    for b,q in c['J'].items():
        if b.startswith(('front','back')):
            fb=b.split('_')[0];k={'leg':0,'elbow':.5,'knee':.9 if fb=='front' else .35,'hock':.85,'foot':1}[b.split('_')[1]]
            for s in 'lr':
                px,pz=FT[fb,s];J[f'{b}_{s}']=np.array([ (1 if s=='l' else -1)*c['wx'][fb=='back']*(1-k)+px*k,q[0],q[1]+(pz-c['J'][fb+'_foot'][1])*k])
        else: J[b]=np.array([0.,q[0],q[1]])
    # tail and neck follow the body sideways
    for b in J:
        if b.startswith('tail'):
            s=v[(abs(v[:,1]-J[b][1])<.05)&(abs(v[:,2]-J[b][2])<.12)&(v[:,2]<c['J']['tail'][1]+.05)];J[b][0]=np.median(s[:,0]) if len(s) else 0
    # head joint: on the mirror plane of the face
    n=np.array([np.cos(ty),0,-np.sin(ty)]);J['head'][0]=(best[2]-J['head'][2]*n[2])/n[0];J['neck_2'][0]=J['head'][0]*.4
    tips=dict(head=J['head']+d*.30*H/1.77-[0,.08,0],tail_tip=np.array([J['tail_tip'][0],*c['tip']]))
    for s in 'lr':
        for fb in('front','back'):tips[f'{fb}_foot_{s}']=J[f'{fb}_foot_{s}']+[0,-.02,.07]
    t0=time.time();names,W=weights(v,f,segments(J,tips));print(' weights',round(time.time()-t0,1))
    r=solver(J);tail={}
    def yawto(b,k): # turn that brings the piece into the middle plane
        q=J[k]-J[b];return np.arctan2(q[0],q[2]) if 0 else 0
    p=dict(neck=[0,-ty*.3,0],neck_2=[0,-ty*.35,0],head=[0,-ty*.35,0])
    zf=np.mean([FT['front',s][1] for s in 'lr']);zb=np.mean([FT['back',s][1] for s in 'lr']);xf=(FT['front','l'][0]-FT['front','r'][0])/2;xb=(FT['back','l'][0]-FT['back','r'][0])/2;xf,xb=min(xf,.16*H/1.77*1.05),min(xb,.15*H/1.77*1.05)
    for fb,X,Z in(('front',xf,zf),('back',xb,zb)):
        for s,k in(('l',1),('r',-1)):p[f'{fb}_{s}']=dict(at=[(k*X-FT[fb,s][0])/r.high,0,(Z-FT[fb,s][1])/r.high])
    # yaw of the paws: measured from the paw shape is small, left as it is
    r.solve(p)
    # tail: swing each piece into the middle plane
    P,D=r.P,r.D
    prev='body'
    ch=['tail','tail_2','tail_3','tail_tip'];nx=J|{'end':tips['tail_tip']}
    pos=J['tail']*[0,1,1]
    for b,k in zip(ch,ch[1:]+['end']):
        q=nx[k]-J[b];L=np.linalg.norm(q);yz=np.array([0,q[1],q[2]]);yz*=L/np.linalg.norm(yz);ax=np.cross(q,yz);s_=np.linalg.norm(ax)/L/L;co=q@yz/L/L
        K=np.zeros((3,3))
        if s_>1e-6:
            u=ax/np.linalg.norm(ax);K=np.array([[0,-u[2],u[1]],[u[2],0,-u[0]],[-u[1],u[0],0]])
        D[b]=np.eye(3)+s_*K+(1-co)*K@K;P[b]=pos;pos=pos+yz
    nv=skin(v,W,names,J,D,P)
    nn=sum(W[:,i:i+1]*(nn@D[b].T) for i,b in enumerate(names));nn/=np.linalg.norm(nn,axis=1,keepdims=True);np.savez(f'rigging/work/t_{a}.npz',v=nv,f=f,uv=uv,n=nn)
    # keep a mirror-true midline: shift head sideways to x=0
    fx=nv[(nv[:,2]>c['face'])&(nv[:,1]>c['facey'][0])&(nv[:,1]<c['facey'][1])];print(' face mid',fx[:,0].mean(),'pos head',P['head'])
    mesh=trimesh.Trimesh(nv,f,process=False,visual=trimesh.visual.TextureVisuals(uv=uv,material=m));mesh.export(f'rigging/work/t_{a}.glb')
    json.dump({b:list(map(float,P[b])) for b in P},open(f'rigging/work/t_{a}.json','w'))
