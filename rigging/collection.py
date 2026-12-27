"""Original sculpted models, Y up, +Z forward. Run from the repository root."""
import wild as w
from wild import A, bone, ball, tube, shade, unit, smooth, sides, grid, put, tau, PchipInterpolator
from refine import solve, arc, world, apply
import numpy as np
from math import cos,sin,pi
import json,sys
from pathlib import Path
def start(name):
 w.id=name;w.parts=[];w.count=0;w.bones={};w.rng=np.random.default_rng(117)
def rgb(hex):return A(list(bytes.fromhex(hex)),float)
def blend(lo,hi,t):return lo+(hi-lo)*np.clip(t,0,1)[...,None]
def loft(profile,col,b='body',detail=36,steps=6,shape=None):
 # Each row gives depth, height of the center, half width and half height.
 q=A(profile);z=np.linspace(q[0,0],q[-1,0],steps*(len(q)-1)+1)
 y,rx,ry=PchipInterpolator(q[:,0],q[:,1:])(z).T
 a=np.arange(detail)*tau/detail
 x=rx[:,None]*np.cos(a);h=y[:,None]+ry[:,None]*np.sin(a)
 P=np.stack([x,h,np.broadcast_to(z[:,None],x.shape)],-1)
 if shape:P=shape(P)
 N=unit(np.cross(np.roll(P,-1,1)-np.roll(P,1,1),np.gradient(P,axis=0)))
 put(P,N,grid(*x.shape),col,b)
def fade(key,child,a,b,axis=2):
 def weights(p):
  t=smooth(a,b,p[:,axis]);return {key:1-t,child:t}
 return weights
def eye(c,r,iris,forward=1,skin='745136',parent='head'):
 for s,k in sides:
  p=A(c)*[s,1,1];d=unit(A([s,0,forward],float));lid=bone('lid_'+k,p-d*r*.9,parent)
  ball(p,r*1.14,'2b1c18',parent,m=18)
  ball(p+d*r*.32,r*.951,iris,parent,m=18)
  ball(p+d*r*.682,r*.681,'100f12',parent,m=18)
  ball(p+d*r*1.28+[-r*.19,r*.286,0],r*.158,'fffbeb',parent,m=10)
  # Eyelid rotates from inside the brow over the cornea.
  a,v=np.meshgrid(np.linspace(-1.49,1.49,13),np.linspace(-1.5,1.52,11))
  side=unit(np.cross([0,1,0],d));up=A([0.,1.,0.])
  n=(np.cos(a)*np.cos(v))[...,None]*d+np.sin(a)[...,None]*side+(np.sin(v)*np.cos(a))[...,None]*up
  p0=w.bones[lid][1];p1=p+d*r*.48+n*r*1.15
  R=w.Rotation.from_rotvec(side*-1.49).as_matrix()
  put((p1-p0)@R.T+p0,n@R.T,grid(*a.shape),skin,lid)
def hair(b,count,length,base,mask=lambda p:p[:,1]>-1,down=(0,-1,-.27)):
 p,n=w.parts[-1][:2];rng=w.rng
 ix=rng.choice(np.where(mask(p))[0],count)
 p=p[ix];n=n[ix]
 u=unit(n*.48+down+rng.normal(size=n.shape)*.133)
 t=unit(np.cross(n,u))
 r=rng.uniform(.54,1.33,size=(count,1))*length
 P=np.stack((p-n*.002-r*t*.149,p+n*.003+u*r*.41,p-n*.002+r*t*.149,p+n*.005+u*r),axis=1)
 F=np.arange(count)[:,None]*4+[0,1,3,3,1,2]
 c=rgb(base)+rng.normal(size=(count,1))*19
 colors=(c[:,None,:]+A([-5,8,-6,15])[None,:,None]).reshape(-1,3)
 put(P,np.broadcast_to(n[:,None,:],P.shape),F,colors,b)
def sloth():
 bone('body',[0,.329,-.022]);bone('neck',[0,.337,.157]);bone('head',[0,.376,.258],'neck');bone('jaw',[0,.32,.387],'head')
 coat=shade('846d54',10,13,lambda p,n:9*np.sin(73*p[:,2]+14*p[:,1]))
 b=fade('body','neck',.087,.286)
 loft([(-.387,.371,.003,.005),(-.339,.362,.119,.121),(-.241,.342,.182,.169),(-.081,.312,.194,.195),(.06,.32,.176,.18),(.166,.343,.15,.153),(.262,.373,.106,.11),(.319,.385,.004,.009)],coat,b)
 hair(b,2200,.057,'836d54')
 # Face markings follow a continuous skull. Dark eye bands sweep toward the ears.
 def mask(p,n):
  x=np.abs(p[:,0]);y=p[:,1]-.395;z=p[:,2]
  rad=(x/.152)**2+((y+.007)/.137)**2
  m=smooth(1.07,.79,rad)*smooth(.332,.391,z)
  fur=blend(rgb('81684e'),rgb('efd5ae'),m)
  band=((x-.115)/.09)**2+((y-.024+.54*(x-.066))/.038)**2
  fur=blend(fur,rgb('493026'),smooth(1.34,.76,band)*smooth(.34,.397,z))
  return fur+w.rng.normal(size=(len(p),1))*5
 ball([0,.393,.322],[.171,.164,.163],mask,'head',m=64)
 hair('head',690,.032,'a0815f',lambda p:p[:,2]<.404)
 eye([.063,.419,.469],.0168,'65371d',forward=2.54,skin='543527')
 ball([0,.375,.462],[.079,.055,.039],shade('dcb88d',4),'head',m=32)
 ball([0,.392,.495],[.041,.024,.02],'302322','head',m=24)
 for s,k in sides:
  ball([s*.019,.391,.511],[.009,.006,.004],'110e10','head',(.11,.31*s,.24*s),14)
 tube([[-.064,.356,.48],[-.038,.346,.492],[0,.343,.496],[.039,.346,.492],[.064,.356,.48]],[.001,.003,.0037,.003,.001],'472c22','head',10,5,(0,1,0))
 ball([0,.329,.454],[.063,.028,.037],shade('cfa578',5),'jaw',m=24)
 for s,k in sides:
  for front in [True,False]:
   l='front' if front else 'back';sign=1 if front else -1
   z=.133 if front else -.209
   a=[s*.119,.367,z];e=[s*.195,.528,z+sign*.176];q=[s*.07,.769,z+sign*.069+.036*s]
   upper=bone(l+'_leg_'+k,a);lower=bone(l+('_elbow_' if front else '_knee_')+k,e,upper)
   hand=bone('grip_'+l+k,q,lower)
   def weights(p):
    h=p[:,1];lo=smooth(.463,.592,h);hi=smooth(.699,.768,h)
    return {upper:1-lo,lower:lo-hi,hand:hi}
   tube([[s*.083,.323,z],a,[s*.18,.459,z+sign*.117],e,[s*.172,.604,e[2]-.018*sign],[s*.104,.696,q[2]],q,[s*.056,.805,q[2]]],[.027,.077,.064,.058,.05,.046,.038,.024],coat,weights,20,5)
   hair(weights,374,.036,'80664e')
   ball([s*.058,.792,q[2]],[.035,.037,.049],shade('62503e'),hand,m=18)
   for j in [-1,0,1]:
    d=q[2]+.029*j
    tube([[s*.056,.802,d],[s*.046,.831,d],[s*.008,.855,d],[s*-.032,.849,d],[s*-.055,.814,d]],[.012,.011,.009,.006,.0008],shade('dac7a1',3),hand,10,5,(0,0,1))
 return ('leaf','head',[0,.343,.494],.055)
def walrus():
 bone('body',[0,.238,-.084]);bone('neck',[0,.245,.179]);bone('head',[0,.349,.314],'neck')
 bone('jaw',[0,.327,.463],'head');bone('tail',[0,.153,-.376])
 def skin(p,n):
  x,y,z=p.T
  return blend(rgb('694137'),rgb('b2765e'),.41+.20*n[:,1]+.079*np.sin(z*92+y*24)+.11*np.sin(x*36-z*14))+w.rng.normal(0,5,(len(p),1))
 def blubber(p):
  x,y,z=p.T;t=smooth(-.516,-.26,z);r=smooth(.106,.326,z);a=smooth(.282,.415,z)
  return {'tail':1-t,'body':t-r,'neck':r-a,'head':a}
 def rolls(P):
  x,y,z=P.transpose(2,0,1)
  wave=.012*np.sin(72*z-9*y+.4*np.sin(24*x))*smooth(.009,.135,z)*smooth(.394,.286,z)
  wave+=.005*np.sin(43*z-5*y)*smooth(-.54,-.17,z)
  P[:,:,0]*=1+wave/.26;P[:,:,1]+=wave*smooth(.13,.38,y)
  return P
 loft([(-.608,.121,.012,.009),(-.526,.132,.107,.092),(-.433,.159,.153,.126),(-.279,.208,.219,.188),(-.056,.237,.274,.231),(.087,.238,.263,.231),(.184,.25,.235,.223),(.251,.295,.204,.206),(.327,.367,.179,.181),(.391,.391,.169,.161),(.468,.389,.145,.132),(.539,.37,.079,.082),(.552,.365,.003,.004)],skin,blubber,64,6,rolls)
 eye([.123,.435,.457],.014,'473225',1.23,'86523e')
 ball([0,.301,.478],[.118,.057,.091],shade('654138',7),'jaw',m=24)
 # Muzzle lobes, parted nostrils, fine vibrissae and tapered ivory.
 for s,k in sides:
  b=bone('pad_'+k,[s*.064,.387,.457],'head')
  ball([s*.065,.371,.516],[.097,.081,.081],shade('c18e71',8,7),b,(.13,.11*s,-.18*s),32)
  ball([s*.028,.425,.559],[.037,.023,.027],shade('865748'),b,m=18)
  ball([s*.023,.432,.58],[.0095,.013,.005],'321e1b',b,(-.44,.31*s,-.36*s),14)
  for j in range(44):
   angle=.34+1.24*(j%11)/11;v=(j//11)*.19-.066
   pt=A([s*(.055+.078*cos(angle)),.391-.071*v,.52+.073*sin(angle)])+w.rng.normal(size=3)*.003
   dx=s*(.018+.059*cos(angle));dy=w.rng.uniform(.068,.115)
   tube([pt,pt+[dx*.72,-dy*.35,.022],pt+[dx,-dy,.026]],[.0026,.0019,.0005],['d4ac7b','e0bf92','c89a69'][j%3],b,5,2)
  tube([[s*.113,.353,.517],[s*.127,.294,.534],[s*.141,.203,.539],[s*.15,.109,.515],[s*.15,.062,.485]],[.033,.031,.025,.014,.001],shade('f5e3bd',3),'head',20,5)
  fin=bone('fin_'+k,[s*.171,.166,.118]);tip=bone('paddle_'+k,[s*.318,.064,.049],fin)
  hand=fade(fin,tip,.248*s,.349*s,0)
  tube([[s*.124,.194,.109],[s*.241,.126,.118],[s*.325,.06,.063],[s*.362,.041,-.045],[s*.38,.035,-.112]],[(.089,.057),(.089,.047),(.088,.034),(.079,.023),(.035,.014)],skin,hand,22,5,axis=(0,0,1))
  for j in range(5):
   x=s*(.305+.026*j);d=-.145-.046*cos((j-2)*.74)
   tube([[s*.342,.05,.023],[x,.035,-.095],[x+s*.018,.024,d]],[.03,.019,.004],shade('704638',5),tip,10,4,(0,1,0))
  rear=bone('fluke_'+k,[s*.06,.124,-.479],'tail')
  tube([[s*.048,.119,-.457],[s*.093,.114,-.579],[s*.148,.096,-.676],[s*.157,.082,-.713]],[(.068,.06),(.081,.031),(.092,.021),(.063,.004)],skin,rear,16)
  for j in range(5):
   x=s*(.077+.036*j)
   tube([[s*.089,.108,-.55],[x,.089,-.663],[x+.021*s,.063,-.758+.009*abs(j-1)]],[.028,.021,.005],shade('704538'),rear,9)
 return ('clam','head',[0,.323,.588],.05)
def base_pose(id,B,t,act):
 u=t*tau;v=sin(u);c=cos(u);m=np.zeros(3);r={k:np.zeros(3) for k in B}
 walk=act in ('walk','run');fast=act=='run';rest=act=='sleep';special=act=='special'
 e=smooth(.094,.456,t)*(1-smooth(.543,.866,t)) if act=='eat' else 0
 bite=smooth(.305,.412,t)*(1-smooth(.457,.52,t))+.21*(1-cos(u*7))*smooth(.49,.57,t)*(1-smooth(.73,.861,t))
 blink=1 if rest else max(0,1-abs(t-.721)*23)
 for s,k in sides:
  d=unit(A([s,0,2.54 if id=='sloth' else 1.23]))
  r['lid_'+k]=w.Rotation.from_rotvec(1.49*blink*np.cross([0,1,0],d)).as_euler('XYZ')
 r['jaw'][0]=(.27 if id=='sloth' else .39)*(bite if act=='eat' else 0)
 if id=='sloth':
  duty=.7 if fast else .763;stride=(.173 if fast else .115) if walk else 0
  m[1]=.009+.006*cos(2*u) if walk else .006+.003*v
  r['head'][:]=[-.421*e+.305*rest+.045*v,(-.37+.84*sin(u)) if special else -.36+.21*v,.41*c if special else .094*c]
  r['neck'][0]=.052*sin(u-.38)-.128*e
  for s,k in sides:
   for j,(l,mid) in enumerate([('back','knee'),('front','elbow')]):
    keys=[l+'_leg_'+k,l+'_'+mid+'_'+k,'grip_'+l+k]
    foot=B[keys[-1]][1];target=foot.copy()
    if walk:
     d,h=arc((t-.5*(s>0)-.25*j)%1,duty,stride);target[2]+=d;target[1]+=.033*h
    solve(r,B,keys,foot,target,m)
  return r,m,stride,duty
 power=1.21 if fast else .89 if walk else .063 if rest else .212
 m[1]=.043*v*power+.022*e
 if act=='eat':m[2]=.175*e
 r['body'][:]=[.062*v*power,.07*c*power,.085*sin(u+.384)*power]
 r['neck'][0]=.383*e+.38*rest-.445*special*(1-c)+.035*v
 r['head'][:]=[.157*e+.18*rest-.133*(1-c)*special+.036*c,.165*v,.049*sin(u*2)]
 if special:r['jaw'][0]=.145*(1-c)
 r['tail'][0]=.27*sin(u+.82)*power
 for s,k in sides:
  r['fin_'+k][:]=[.19*power*v,s*.361*c*power,s*.355*power*v]
  r['paddle_'+k][2]=s*.257*power*sin(u-.89)
  r['fluke_'+k][:]=[.28*power*sin(u-1.26),s*.253*power*c,s*.115*v]
  r['pad_'+k][0]=.061*sin(u*4)*(.36+e)
 return r,m,.641 if walk else 0,None
def write(id,B,meal,act,seconds,pose):
 folder=Path('animals')/id;folder.mkdir(exist_ok=True)
 n=100;frames=[pose(id,B,j/n,act) for j in range(n)]
 frames.append(frames[0]);h=B['body'][1][1]
 def keys(a):
  x=np.round(np.column_stack((np.linspace(0,seconds,n+1),a)),6)
  return (x if np.ptp(x[:,1:],axis=0).max()>0 else x[[0,-1]]).tolist()
 clip=dict(animal=id,action=act,loop=True,seconds=seconds,refinement=2,move=keys([m/h for _,m,_,_ in frames]),bones={k:keys([r[k] for r,*_ in frames]) for k in B})
 if frames[0][2]:
  clip['travelAxis']='z';clip['stride']=round(frames[0][2]/h,6)
  if frames[0][3]:clip['stance']=frames[0][3]
 if act=='eat':
  kind,boneid,pt,sz=meal;r,m,_,_=frames[46]
  anchor=apply(world(B,r,m)[boneid],pt)
  clip['meal']=dict(kind=kind,bone=boneid,point=pt,size=sz,at=.46,location=anchor.round(6).tolist())
 (folder/(act+'.json')).write_text(json.dumps(clip,separators=(',',':'))+'\n')
def build(id):
 start(id);meal=sloth() if id=='sloth' else walrus();w.finish()
 times=[5.6,5.8,3.9,3.6,6.7,5.6] if id=='sloth' else [4.6,2.42,1.28,3.6,5.5,4.06]
 for act,seconds in zip(('idle','walk','run','eat','sleep','special'),times):
  write(id,w.bones,meal,act,seconds,base_pose)
if __name__=='__main__':
 for name in sys.argv[1:]:build(name)
