"""Sample actual skinned contact points, including between stored keys."""
from refine import *
def sample(d,B,M,ids):
 mat=np.array([np.column_stack(M[k]) for k in B])
 w=d['WEIGHTS_0'][ids];j=d['JOINTS_0'][ids]
 p=d['POSITION'][ids]
 return np.einsum('ni,nijk,nk->nj',w,mat[j],np.column_stack([p,np.ones(len(p))]))
def check(id,act):
 B,g,d,_,_=read(id);h=B['body'][1][1]
 L=legs(id,B,d);clip=json.loads(Path(f'animals/{id}/{act}.json').read_text())
 axis=0 if clip['travelAxis']=='x' else 2
 shifts=[];errors=[];low=0.;jump=0
 bucket=[[] for _ in L];prev=None
 for f in np.linspace(0,1,201):
  r,m=motion(B,clip,f);M=world(B,r,m)
  q=sample(d,B,M,[l[2] for l in L])
  if prev is not None:jump=max(jump,np.max(np.linalg.norm(q-prev,axis=1)))
  prev=q
  if round(f*200)%4==0:
   low=min(low,sample(d,B,M,np.where(d['POSITION'][:,1]<.154)[0])[:,1].min(initial=0))
  for j,(keys,end,i,phase,y) in enumerate(L):
   phase=(f-phase)%1
   if phase<=clip['stance']+1e-7:
    errors.append(abs(q[j,1]-(y if id=='sloth' else 0)))
    bucket[j].append(q[j,axis]+phase*h*clip['stride'])
 slip=max(np.ptp(row) for row in bucket)
 print('%10s %4s  %.6f %.6f  %.5f %.5f'%(id,act,slip,max(errors),low,jump))
 return slip,max(errors),low,jump
if __name__=='__main__':
 print('Animal / gait / stance drift / height error / penetration / max frame step')
 for id in sorted(walking):
  for act in ('walk','run'):
   slip,height,low,jump=check(id,act)
   assert slip<.0001 and height<.0002 and low>-.0015 and jump<.016,(id,act)
 for row in groups:
  name=row['id'];clip=json.loads(Path(row['motions']['eat']['file']).read_text())
  B=read(name)[0];meal=clip['meal']
  M=world(B,*motion(B,clip,meal['at']))
  q=apply(M[meal['bone']],meal['point'])
  if meal['kind']=='flower':q[1]-=.04*meal['size']
  assert np.linalg.norm(q-meal['location'])<.00001,name
  assert row['sounds']['eat']['seconds']==clip['seconds']
 print('Verified 20 food anchors and clip durations.')
