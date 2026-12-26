import trimesh,numpy as np,json,struct
def load(f):
    s=trimesh.load(f,process=False);m=list(s.geometry.values())[0];n=[x for x in s.graph.nodes_geometry][0];T,_=s.graph[n];v=np.array(m.vertices)@T[:3,:3].T+T[:3,3];return v,np.array(m.faces),np.array(m.visual.uv),m.visual.material
def feet(v,h):
    from scipy.cluster.vq import kmeans2
    lo=v[v[:,1]<h];q=lo[:,[0,2]];c=np.array([[q[:,0].min(),q[:,1].max()],[q[:,0].max(),q[:,1].max()],[q[:,0].min(),q[:,1].min()],[q[:,0].max(),q[:,1].min()]]);c,l=kmeans2(q,c,minit='matrix',iter=50);return c,np.bincount(l)

def normals(f):
    s=trimesh.load(f,process=False);m=list(s.geometry.values())[0];n=[x for x in s.graph.nodes_geometry][0];T,_=s.graph[n];return np.array(m.vertex_normals)@T[:3,:3].T
def smooth_normals(v,f):
    u,inv=np.unique(np.round(v/1e-6).astype(np.int64),axis=0,return_inverse=True);inv=inv.ravel();t=v[f];fn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);N=np.zeros((len(u),3))
    for k in range(3): np.add.at(N,inv[f[:,k]],fn)
    N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12);return N[inv]
