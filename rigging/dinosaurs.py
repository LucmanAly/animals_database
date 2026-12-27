"""Six original Animal Database drafts. Run python rigging/dinosaurs.py from repo root."""
from collection import *
# Common coordinates are for staging, not a comparison of real sizes.
# Base, dorsal bands, ventral skin, neck root, skull pivot, jaw length, width, height
spec={
 'trex':('94704a','4b3529','e2bd89',(.61,.325),(.724,.514),.387,.126,.149),
 'triceratops':('547f79','28434b','c6b88c',(.473,.315),(.458,.505),.282,.127,.116),
 'stegosaurus':('799358','385643','e1c499',(.435,.312),(.329,.544),.168,.064,.066),
 'brachiosaurus':('648492','344456','dfc9a2',(.635,.309),(1.25,.668),.188,.068,.086),
 'velociraptor':('ad612d','452f33','f6d8a2',(.508,.285),(.645,.454),.28,.07,.079),
 'ankylosaurus':('946547','543928','ebc591',(.342,.31),(.297,.466),.201,.126,.076)}
bipeds=('trex','velociraptor')
def spine(p):
 z=p[:,2];a=smooth(-.15,-.367,z);b=smooth(-.399,-.655,z);c=smooth(-.68,-.893,z)
 return {'body':1-a,'tail':a-b,'mid':b-c,'tip':c}
def skin(p,n):
 x,y,z=p.T
 stripes=.5+.5*np.cos(31*z+2.6*np.sin(y*12)+.81*np.sin(46*y+z*13))
 m=smooth(.49,.96,stripes)*smooth(-.26,.54,n[:,1])
 c=blend(rgb(base),rgb(dark),m*.86)
 c=blend(c,rgb(light),smooth(-.23,-.82,n[:,1]))
 return c+w.rng.normal(size=(len(p),1))*8
def spike(p,q,r,b='head',col='e8d7af',curve=(0,0,0)):
 p=A(p);q=A(q);v=q-p
 tube([p,p+.49*v+curve,q],[r,r*.595,.00065],shade(col,4),b,12,4,(0,1,0) if abs(v[0])>abs(v[1]) else (1,0,0))
def trunk():
 global profile
 h=.534 if bi else .495
 if swift:h=.472
 if tank:h=.35
 bone('body',[0,h,0]);bone('tail',[0,h,-.242]);bone('mid',[0,h-.067,-.527],'tail');bone('tip',[0,h-.107,-.784],'mid')
 bone('neck',[0,*root]);bone('throat',[0,*((A(root)+pivot)/2)],'neck');bone('head',[0,*pivot],'throat')
 # Taper the caudal series continuously out of the hips.
 profile=[(-1.18 if bi else -1.02, .489 if swift else .342 if bi else .236,.001,.001),
 (-.905,.436 if swift else .351 if bi else .262,.031,.032),(-.64,h-.086,.058,.074),(-.415,h-.054,.095,.122)]
 if tank:profile=[(-.956,.21,.002,.003),(-.775,.217,.042,.04),(-.551,.263,.071,.067),(-.402,.314,.146,.099)]
 if bi:profile +=[(-.185,h,.12,.155),(-.018,h,.162,.196),(.162,h-.003,.178,.203),(.303,h+.037,.146,.16),(.386,h+.052,.101,.105),(.431,h+.078,.003,.002)]
 else:profile+=[(-.266,h,.193,.202),(-.128,h+.008,.245,.26),(.083,h-.014,.258,.257),(.281,h+.093*long-.061*steg,.194,.201),(.377,h+.109*long-.07*steg,.128,.145),(.464,h+.103*long-.08*steg,.002,.002)]
 if swift:profile=[(z,y,x*.68,r*.648) for z,y,x,r in profile]
 if tank:profile=[(z,y,x*(1.23 if z>-.4 else 1),r*.701) for z,y,x,r in profile]
 loft(profile,skin,spine,52,10)
 span=A(pivot)-root
 def weights(p):
  t=(p[:,1:]-root)@span/(span@span)
  a=smooth(-.24,.19,t);b=smooth(.266,.721,t);c=smooth(.759,1.09,t)
  return {'body':1-a,'neck':a-b,'throat':b-c,'head':c}
 rad=.143 if rex else .085 if swift else .116 if long else .1 if steg else .128
 center=A(root)+span*.48+[-.019 if bi else .002,.036 if long else -.02]
 tube([[0,root[0]-.046,root[1]-.118],[0,*root],[0,*center],[0,*pivot],[0,pivot[0],pivot[1]+.064]],
      [rad*.69,rad,rad*(.71 if long else .79),rad*(.415 if long else .62),.009],skin,weights,34,9)
def face():
 y,z=pivot;L,W,H=length,width,height
 def pt(x,h,t):return [x*W,y+h*H,z+t*L]
 bone('jaw',pt(0,-.319,.128),'head')
 def section(t,j,rx,ry):return (z+t*L,y+j*H,rx*W,ry*H)
 snub=.77 if rex or tank else .58 if bi else .508
 loft([section(*s) for s in [(-.188,.15,.004,.005),(-.064,.133,.831,.726),(.158,.169,1,.935),(.39,.131,.925,.786),(.66,.048,snub,.61),(.885,.054,snub*.94,.556),(1.012,-.087,.04,.044)]],shade(base,8,17),'head',36,6)
 # Dark mouth lining, tongue and an independently hinged lower jaw.
 loft([section(*s) for s in [(-.061,-.322,.013,.003),(.162,-.532,.884,.393),(.54,-.64,snub+.033,.291),(.855,-.631,snub*.892,.243),(.995,-.561,.014,.017)]],shade(light,6),'jaw',32)
 for b,h in [('head',-.483),('jaw',-.441)]:
  ball(pt(0,h,.535),[W*snub,H*.119,L*.445],'4c2525',b,m=24)
 ball(pt(0,-.36,.566),[W*.481,H*.111,L*.36],'bd6361','jaw',m=20)
 eye(pt(.879,.413,.337),min(H*.182,.021),'d38a28',.54,dark)
 for s,k in sides:
  ball(pt(s*.825,.63,.313),[W*.208,H*.163,L*.186],shade(dark,6),'head',(.163,0,s*.21),18)
  ball(pt(s*snub*.912,.212,.849),[.008,H*.099,L*.042],'372923','head',(-.19,s*.296,0),14)
  for j in range(6):
   ball(pt(s*(.994-j*.028),.015,.131+.056*j),[.006,.008,.009],shade(dark,7),'head',m=8)
  if bi:
   for j in range(10):
    t=.383+.057*j;x=s*(snub+.117*(1-t)-.143*max(0,t-.84)*8)
    spike(pt(x,-.391,t),pt(x*.97,-.61-.094*sin(pi*j/10),t-.018),H*.065)
    if j%2==0:spike(pt(x*.79,-.57,t+.02),pt(x*.741,-.32,t+.031),H*.047,'jaw')
  if rex:
   ball(pt(.646*s,.771,.305),[.032,.038,.054],shade('935232'),'head',(.35,0,-s*.42))
 if not bi and not long:
  tube([pt(0,-.003,.819),pt(0,-.165,.985),pt(0,-.578,1.061)],[(W*.54,H*.436),(W*.419,H*.221),(.003,.003)],shade('493c34',7),'head',22,6)
 if long:ball(pt(0,.646,.349),[.049,.051,.068],shade(base),'head',(.347,0,0),24)
 return ('meat' if bi else 'leaf','head',pt(0,-.578,1.009),.056 if bi else .062)
def legs():
 for s,k in sides:
  for j,l in enumerate(['rear'] if bi else ['rear','fore']):
   x=s*(.105 if swift else .141 if bi else .191 if tank else .141)
   z=0 if bi else .269 if j else -.199
   y=w.bones['body'][1][1]+(.083*long-.077*steg)*j
   r=.068 if swift else .102 if rex else .076 if long else .074 if tank else .059 if j else .083
   dz=-.063 if j else .161 if bi else .088
   a=[x,y,z];e=[x,y*.556,z+dz];q=[x,.057,z+.02]
   upper=bone(l+k,a);lower=bone(l+'shin'+k,e,upper);foot=bone(l+'foot'+k,q,lower)
   def weights(p):
    t=p[:,1];a=smooth(e[1]-.066,e[1]+.066,t);b=smooth(.052,.107,t)
    return {upper:a,lower:b-a,foot:1-b}
   hock=[x,y*.309,z-(.046 if bi else -.007)]
   tube([[x*.838,y+r*.843,z],a,[x,y*.79,z+dz*.485],e,hock,q,[x,.025,q[2]]],
    [.015,r*1.101,r*1.09,r*.79,r*(.431 if bi else .739),r*(.337 if bi else .78),.012],shade(base,8,14),weights,22,5)
   ball([x,.034,q[2]],[r*.73,.034,r*.913],shade(base),foot,m=18)
   for i in [-1,0,1]:
    pt=[x+i*r*.524,.024,q[2]+r*(1.35 if bi else .828)-abs(i)*.015]
    ball(pt,[r*.316,.024,r*(.825 if bi else .424)],shade(base),foot,(0,i*.196,0),14)
    p=A(pt)+[0,0,r*(.672 if bi else .247)]
    if swift and i==-s:
     tube([pt,p+[0,.055,-.023],p+[0,.072,.004],p+[0,.033,.048]],[.019,.016,.011,.001],'302822',foot)
    else:spike(p,p+[.012*i,-.017,.044 if bi else .026],.015,foot,'49392d',(0,.009,0))
  if bi:
   x=s*(.096 if swift else .139)
   a=[x,.48 if swift else .504,.291];e=[x*1.326,a[1]-.112,.197 if swift else .245]
   wrist=[x*1.588,e[1]+.005,.361 if swift else .372]
   upper=bone('arm'+k,a);lower=bone('wrist'+k,e,upper)
   tube([a,e,wrist],[.043,.026,.015],shade(base),fade(upper,lower,a[1]-.051,e[1],1),m=18,steps=6)
   for i in range(3 if swift else 2):
    p=A(wrist)+[s*.01*i,-i*.015,.023+.007*i]
    tube([wrist,p,p+[0,-.018,.021],p+[0,-.033,.014]],[.009,.009,.006,.0005],'423328',lower,m=10)
   if swift:
    for i in range(13):
     p=A(e)+(A(wrist)-e)*(i/12)
     tube([p,p+[s*.036,-.061,-.061],p+[s*.084,-.143,-.142-.057*i/12]],[(.001,.001),(.009,.021),(.001,.001)],['293c43','41636a','d49041'][i%3],lower,10,4)
def display():
 P=PchipInterpolator(A(profile)[:,0],A(profile)[:,1:])
 if tri:
  # Flared parietal shield, scalloped edge with small epoccipitals.
  y,z=pivot
  ball([0,y+.146,z-.043],[.237,.221,.045],shade('33555a',8),'head',(-.441,0,0),44)
  for s,k in sides:
   ball([s*.089,y+.175,z-.013],[.079,.139,.022],shade('a5593d',9),'head',(-.44,0,-s*.52),24)
   ball([s*.102,y+.201,z-.007],[.04,.063,.016],shade('efaf58',8),'head',(-.44,0,-s*.52),18)
   spike([s*.077,y+.083,z+.063],[s*.148,y+.331,z+.341],.043,curve=(0,.027,-.018))
  spike([0,y+.038,z+.221],[0,y+.139,z+.277],.036)
  for a in np.linspace(-2.18,2.18,17):
   p=A([.229*sin(a),y+.143+.191*cos(a),z-.043-.09*cos(a)])
   spike(p,p+[.034*sin(a),.038*cos(a),-.011],.019)
 if steg:
  for j,z in enumerate(np.linspace(-.68,.348,17)):
   y,x,r=P(z);h=.064+.218*np.exp(-((z+.137)/.343)**2)
   s=(-1)**j;pt=A([s*.034,y+r-.049,z])
   tube([pt,pt+[s*.014,.46*h,-.033],pt+[s*.029,.694*h,-.042],pt+[s*.051,h,-.045]],
    [(.022,.047),(.025,h*.304),(.016,h*.248),(.002,.006)],
    lambda p,n:blend(rgb('803a2c'),rgb('f1aa53'),(p[:,1]-pt[1])/h)+w.rng.normal(size=(len(p),1))*7,spine,18,5)
  for s,k in sides:
   for z in [-.89,-.781]:
    spike([s*.018,.276,z],[s*.174,.417,z-.103],.024,spine)
 if tank:
  ball([0,.205,-.946],[.143,.084,.119],shade('8a735b'), 'tip',m=22)
  for s,k in sides:
   ball([s*.078,.22,-.935],[.086,.076,.11],shade('b79365'), 'tip',m=16)
   for dy in [.04,-.03]:spike([s*.104,.305+dy,.487],[s*.179,.32+dy*1.77,.421],.027)
  for j,z in enumerate(np.linspace(-.61,.326,12)):
   y,x,r=P(z)
   for i in range(-4,5):
    a=i*.304;p=A([x*sin(a),y+r*cos(a),z])
    rad=min(.054,x*.256)
    ball(p,[rad,.032,rad],shade('654934',10),spine,(0,0,-a),10)
    spike(p,p+[(.122 if abs(i)==4 else .056)*sin(a),.075*cos(a),-.039],rad*.772,spine,'c39967')
 if swift:
  for s,k in sides:
   for j in range(16):
    z=-1.101+j*.032;y=P(z)[0]
    ball([.043*s,y,z],[.038,.009,.139],shade('324c53' if j%3 else 'e5bb75'),spine,(-.064,-.338*s,0),12)
  for i in range(9):
   ball([0,.708,.431+.009*i],[.015,.018,.084-i*.004],shade('56312b' if i%2 else 'd77a38'),'head',(.43-.045*i,0,0),12)
 if rex or long:
  for z in np.linspace(-.832,.237,36):
   y,x,r=P(z)
   ball([0,y+r-.003,z],[.014,.014,.02],dark,spine,m=8)
def pose(id,B,t,act):
 r={k:np.zeros(3) for k in B};m=np.zeros(3)
 u=t*tau;v=sin(u);c=cos(u);fast=act=='run';walk=act in ('run','walk')
 rest=act=='sleep';special=act=='special';eat=act=='eat'
 e=(smooth(.079,.426,t)-smooth(.519,.849,t))*eat
 show=(1-c)*.5*special
 stride=((.49 if fast else .33) if bi else (.298 if fast else .228)) if walk else 0
 duty=(.438 if bi else .551) if fast else (.601 if bi else .69)
 m[1]=(.028 if bi else .009)*(-.69-cos(2*u-.37))*(1 if fast else .5) if walk else .003*v
 m[1]-=(.254 if bi else .173 if not tank else .117)*rest+(.053 if bi else .018)*e
 for s,k in sides:
  for j,l in enumerate(['rear'] if bi else ['rear','fore']):
   keys=[l+k,l+'shin'+k,l+'foot'+k];q=B[keys[-1]][1];target=q.copy()
   if walk:
    d,h=arc((t-.5*(s>0)-.25*j)%1,duty,stride);target[1:]+=[(.098 if bi else .059)*h,d]
   solve(r,B,keys,q,target,m)
  if bi:
   r['arm'+k][:]=[.35*s*v*walk+.13*c,.07*s,-s*.147+s*(1.17*show+1.01*rest)*swift]
   r['wrist'+k][0]=.183*c+.188*e
  d=unit(A([s,0,.54]));blink=1 if rest else max(0,1-abs(t-.69)*28)
  r['lid_'+k]=w.Rotation.from_rotvec(1.49*blink*np.cross([0,1,0],d)).as_euler('XYZ')
 for j,key in enumerate(('tail','mid','tip')):
  r[key][1]=(.165 if walk else .091 if not rest else .016)*sin(u-.67*j)+(.47 if tank or steg else .162)*special*sin(u*2-.37*j)*show
  r[key][0]=.045*cos(u-.77*j)+.045*rest
 bend=(.77 if bi else .32 if long else .21 if steg or tank else .48)*e
 pitch=bend+.045*v+(.054*cos(2*u) if walk else 0)+.108*rest
 r['neck'][:]=[pitch-(.397 if bi else .222 if long else .085)*show,.15*v+.43*special*tri*sin(2*u),.03*c]
 r['throat'][0]=pitch*.444-.273*long*show
 r['head'][:]=[.193*e-.047*c-.254*show*(rex or tri),.117*sin(u+.39)+.47*rest,.068*v+special*.153*sin(2*u)]
 r['jaw'][0]=.018+.018*c+(.345*(smooth(.276,.415,t)-smooth(.454,.516,t))+.11*(1-cos(7*u))*(smooth(.5,.56,t)-smooth(.727,.865,t)))*eat+(.712 if rex else .326)*show
 return r,m,stride,duty if walk else None
def build_dino(id):
 global base,dark,light,root,pivot,length,width,height,bi,rex,tri,steg,long,swift,tank
 base,dark,light,root,pivot,length,width,height=spec[id]
 bi=id in bipeds;rex,tri,steg,long,swift,tank=[id==key for key in spec]
 start(id);trunk();food=face();legs();display();w.finish()
 walk,run={'trex':(1.46,.814),'triceratops':(1.78,1.06),'stegosaurus':(2,1.28),'brachiosaurus':(2.48,1.59),'velociraptor':(.92,.52),'ankylosaurus':(1.91,1.21)}[id]
 for act,seconds in zip(('idle','walk','run','eat','sleep','special'),[4.46,walk,run,3.6,5.82,4.2]):
  write(id,w.bones,food,act,seconds,pose)
if __name__=='__main__':
 for id in sys.argv[1:] or spec:build_dino(id)
