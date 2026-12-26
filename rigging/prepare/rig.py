import sys;sys.path[:0]=['.','rigging/prepare']
import numpy as np,scipy.sparse as sp
from scipy.sparse.csgraph import dijkstra
from scipy.ndimage import binary_fill_holes,binary_closing
from scipy.spatial import cKDTree
PAR=dict(body=None,chest='body',neck='chest',neck_2='neck',head='neck_2',jaw='head',ear_l='head',ear_r='head',lid_l='head',lid_r='head',tail='body',tail_2='tail',tail_3='tail_2',tail_tip='tail_3')
for s in 'lr':PAR.update({f'front_leg_{s}':'chest',f'front_elbow_{s}':f'front_leg_{s}',f'front_knee_{s}':f'front_elbow_{s}',f'front_foot_{s}':f'front_knee_{s}',f'back_leg_{s}':'body',f'back_knee_{s}':f'back_leg_{s}',f'back_hock_{s}':f'back_knee_{s}',f'back_foot_{s}':f'back_hock_{s}'})
def weights(v,f,segs,res=90,p=5,smooth=8,rigid=()):
    """segs: {bone:[(a,b),...]} -> (names, W) by distance through the inside of the body"""
    lo=v.min(0);h=(v[:,1].max()-v[:,1].min())/res;lo=lo-4*h;dim=np.ceil((v.max(0)-lo)/h).astype(int)+5
    t=v[f];ar=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1);rng=np.random.default_rng(0)
    k=np.maximum(1,(ar/h/h*3).astype(int)+1);idx=np.repeat(np.arange(len(f)),k);r=rng.random((len(idx),2));m=r.sum(1)>1;r[m]=1-r[m];P=t[idx,0]+r[:,:1]*(t[idx,1]-t[idx,0])+r[:,1:]*(t[idx,2]-t[idx,0])
    G=np.zeros(dim,bool);q=((np.vstack([P,v])-lo)/h).astype(int);G[tuple(q.T)]=1;G=binary_fill_holes(binary_closing(G,iterations=1))|G
    for ax in range(3): G|=np.stack([binary_fill_holes(s) for s in np.moveaxis(G,ax,0)],ax) if ax==1 else False  # level slices close leaks
    ids=-np.ones(dim,int);c=np.argwhere(G);ids[tuple(c.T)]=np.arange(len(c));R=[];C=[];D=[]
    for o in [(a,b,e) for a in(-1,0,1) for b in(-1,0,1) for e in(-1,0,1) if (a,b,e)>(0,0,0)]:
        n=ids[tuple((c+o).T)];g=n>=0;R.append(np.where(g)[0]);C.append(n[g]);D.append(np.full(g.sum(),np.linalg.norm(o)*h))
    A=sp.csr_matrix((np.concatenate(D),(np.concatenate(R),np.concatenate(C))),shape=(len(c),)*2);tree=cKDTree(c*h+lo+h/2);vi=tree.query(v)[1];names=list(segs);W=[]
    for b in names:
        S=np.vstack([np.linspace(a,e,max(2,int(np.linalg.norm(np.subtract(e,a))/h*1.5))) for a,e in segs[b]]);W.append(dijkstra(A,directed=False,indices=np.unique(tree.query(S)[1]),min_only=True)[vi])
    d=np.maximum(np.array(W).T,h*.6);d[~np.isfinite(d)]=1e6;w=(d.min(1,keepdims=True)/d)**p
    w/=w.sum(1,keepdims=True)
    # smooth over the surface, seams welded
    u,inv=np.unique(np.round(v/1e-5).astype(np.int64),axis=0,return_inverse=True);inv=inv.ravel();n=len(u);e=inv[np.vstack([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])];M=sp.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr();M.data[:]=1;M=sp.diags(1/np.maximum(M.sum(1).A1 if hasattr(M.sum(1),'A1') else np.asarray(M.sum(1)).ravel(),1))@M
    x=np.zeros((n,len(names)));x[inv]=w
    for _ in range(smooth): x=.5*x+.5*(M@x)
    return names,x[inv]
def segments(J,tips):
    S={}
    for b,p in PAR.items():
        if b not in J: continue
        kids=[k for k in J if PAR[k]==b]
        if b=='body': S[b]=[(J[b],J['chest']),(J[b],J['tail'])]
        elif b=='chest': S[b]=[(J[b],J['neck'])]
        elif b in tips: S[b]=[(J[b],tips[b])]
        else: S[b]=[(J[b],J[k]) for k in kids if k.split('_')[0] not in('jaw','ear','lid')] or [(J[b],J[b])]
    return S
def skin(v,W,names,J,D,P):
    o=np.zeros_like(v)
    for i,b in enumerate(names): o+=W[:,i:i+1]*((v-J[b])@D[b].T+P[b])
    return o
def solver(J):
    import pose
    r=pose.Rig.__new__(pose.Rig);r.rest={k:np.array(x,float) for k,x in J.items()};r.high=r.rest['body'][1];r.map={k:k for k in J};r.nodes=r.rest;return r
