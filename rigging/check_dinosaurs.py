"""Validate planted foot vertices and food contacts in exported drafts."""
import check_contacts as checks
from check_contacts import read,world,apply,motion,sides,json,Path,np
def contacts(id,B,d):
 out=[]
 for s,k in sides:
  for j,l in enumerate(['rear'] if 'forel' not in B else ['rear','fore']):
   foot=l+'foot'+k
   valid=np.where(d['JOINTS_0'][:,0]==list(B).index(foot))[0]
   i=valid[np.argmin(d['POSITION'][valid,1])]
   out.append((None,None,i,.5*(s>0)+.25*j,0.))
 return out
if __name__=='__main__':
 checks.legs=contacts
 for a in json.loads(Path('catalog.json').read_text())['animals']:
  if a['group']!=12:continue
  id=a['id'];B=read(id)[0]
  for act in ('walk','run'):
   slip,height,low,jump=checks.check(id,act)
   assert slip<.0001 and height<.0002 and low>-.0015 and jump<.02
  clip=json.loads(Path(a['motions']['eat']['file']).read_text())
  meal=clip['meal'];M=world(B,*motion(B,clip,meal['at']))
  assert np.linalg.norm(apply(M[meal['bone']],meal['point'])-meal['location'])<1.e-5
  assert a['sounds']['eat']['seconds']==clip['seconds']
