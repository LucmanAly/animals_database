"""Facial landmarks and fitted mouth lining for the third group. All lengths in aligned mesh coordinates."""
import numpy as np

def smooth(x, a, b):
    u = np.clip((x-a)/(b-a), 0, 1)
    return u*u*(3-2*u)

# Center on the painted sockets, then cast along the outward normal.
eyes = {
    'giraffe': ((.21,4.791,1.416), .048,.036,.5),
    'hippo': ((.184,1.06,.585), .022,.020,1.44),
    'camel': ((.108,1.968,1.174), .028,.018,.52),
    'monkey': ((.078,1.355,.784), .016,.014,3.2),
    'fennec': ((.092,1.146,.817), .033,.028,3.0)
}

def eye_surface(P, H, out, rw, rh):
    """A shallow corneal dome with a dark rim, amber iris and two catchlights."""
    q, t = np.linspace(0,1,H.shape[0])[:,None], np.linspace(0,2*np.pi,H.shape[1])
    x, y = q*np.cos(t), q*np.sin(t)
    bulge = rh*(.025+.22*(1-q*q))
    light = (.8-.37*y+.09*np.cos(t*35))*smooth(q,.51,.66)*smooth(q,.98,.81)
    col = np.array([.068,.041,.036]) + light[...,None]*[.265,.14,.069]
    col += np.exp(-((x+.1)**2+(y-.43)**2)*5)[...,None]*[.104,.135,.174]
    for cx,cy,r in [(-.28,.36,.146),(.22,.18,.055)]:
        sheen = np.exp(-((x-cx)**2+(y-cy)**2)/(r*r))
        col += sheen[...,None]*.95
    P.grid(H+bulge[...,None]*out, np.clip(col,0,1), 'head')

def muzzle(a,v,f,uv,nn,W,names,J,c,line,cut,parts):
    """Split only the lower muzzle. Duplicate the exact cut edge for the two lips.
    Each lining triangle uses the same jaw weight as the corresponding lip vertex."""
    P=parts()
    x,y,z=v.T
    cz,cy=c['mouth'][-1]
    hz,hy=c['hinge']
    length=c['mouth'][0][0]-cz
    width={'giraffe':.129,'camel':.126,'monkey':.101,'fennec':.101}[a]
    region=(z>cz-.48*length)&(abs(y-cy)<1.25*length)&(abs(x)<width*1.88)
    v,f,(uv,nn,W),d=cut(v,f,[uv,nn,W],y-line(x,z),region)
    x,y,z=v.T
    lower=(d[f].max(1)<=0)&(z[f].max(1)>cz-.30*length)
    onbottom=np.zeros(len(v),bool)
    onbottom[f[lower]]=True
    twin=np.flatnonzero(onbottom & (d==0) & (z>cz-.25*length))
    remap=np.arange(len(v))
    remap[twin]=len(v)+np.arange(len(twin))
    f[lower]=remap[f[lower]]
    # Gradually transfer the cheek near the hinge, keeping the nostrils still.
    influence=smooth(z,cz+.015*length,cz+.49*length)
    lower_weight=np.where(d==0,0.,np.where(d<0,1.,0.))
    blend=smooth(z,hz,cz+.015*length)*smooth(-d,-.19*length,.18*length)
    weight=blend*(1-influence)+lower_weight*influence
    weight*=smooth(y,c['under']-.045,c['under'])*smooth(abs(x),width*1.7,width*1.21)
    weight=np.r_[weight,(blend*(1-influence)+influence)[twin]]
    v,uv,nn,W=(np.concatenate([q,q[twin]]) for q in (v,uv,nn,W))
    # The face and its lining must never drift apart under neck articulation.
    rigid=smooth(v[:,2],hz,cz+.015*length)*smooth(v[:,1],c['under']-.08,c['under']-.01)
    rigid*=smooth(v[:,1],cy+2.15*length,cy+length)
    rigid[np.r_[twin,remap[twin]]]=1
    W*=1-rigid[:,None]
    W[:,names.index('head')]+=rigid
    J['jaw']=np.array([0,hy,hz])
    W=np.c_[W*(1-weight[:,None]),weight]
    names.append('jaw')
    edge=v[twin]
    order=np.argsort(np.arctan2(edge[:,0],edge[:,2]-cz+.26*length))
    edge=edge[order]
    assert len(edge)>7 and edge[:,0].min()<0<edge[:,0].max(), a
    # A recessed throat closes the view through the far side of the mouth.
    center=np.array([0,cy,cz+.04*length])
    for lower,sg in [(False,1),(True,-1)]:
        w=weight[remap[twin] if lower else twin][order]
        ring=np.linspace(0,1,9)[:,None,None]
        surface=edge[None,:,:]*(1-ring)+ring*center
        surface[:,:,1]+=sg*.12*length*np.sin(ring[:,:,0]*np.pi*.5)
        color=np.array([.205,.086,.076])*(1-ring)+np.array([.069,.018,.026])*ring
        if lower:
            pink=smooth(ring,.1,.34)*smooth(ring,.96,.51)
            color=color+pink*np.array([.25,.095,.101])
        weights=(1-ring[:,:,0])*w+ring[:,:,0]*float(lower)
        P.grid(surface,color,[float(u) for u in weights.ravel()],sg>0)
        if lower:
            wall=np.stack([edge*.936+center*.064,edge*.936+center*.064])
            wall[0,:,1]+=.012*length
            wall[1,:,1]-=.012*length
            # Keep the corner web short to leave the middle open.
            for side in (np.flatnonzero(edge[:,2]<cz+.29*length),):
                for sign in (-1,1):
                    ids=side[edge[side,0]*sign>0]
                    if len(ids)>1:
                        P.grid(wall[:,ids],np.array([.18,.061,.063]),
                               list(weight[twin[order[ids]]].tolist())+list(w[ids].tolist()))
    back=np.stack([edge[[0,-1]],edge[[0,-1]]])
    back[:,:,0]*=.73
    back[0,:,1]+=.16*length
    back[1,:,1]-=.16*length
    P.grid(back,np.array([.091,.032,.031]),['head']*2+['jaw']*2)
    return v,f,uv,nn,W,P
