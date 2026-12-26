"""Bake via python pose.py moves/group2.py. Stride is total travel per loop in body heights."""
from pose import Rig, gait, bake, R
from pathlib import Path
import math
MOVES={}
animals=['cow','sheep','goat','zebra','bear']
def wave(x):return math.sin(math.tau*x)
def pulse(t,c,w):return math.cos(math.pi*.5*min(1,abs(t-c)/w))**2

def install(i,a):
    if not (Path(R) / 'test_models' / f'{a}.glb').exists(): return
    r=Rig(a,a)
    walk,run,step,dash,lift,bob,rest=[
        (1.56,.86,.86,1.23,.095,.012,.474),
        (1.10,.66,.82,1.19,.115,.017,.445),
        (1.01,.61,.89,1.42,.154,.022,.449),
        (1.22,.70,1.04,1.64,.15,.019,.53),
        (1.65,.88,.90,1.36,.122,.023,.41)][i]
    def clip(action,dur):
        fast=action=='run'; moving=fast or action=='walk'
        stride=dash if fast else step
        duty=(.42 if fast else .64)
        phases=([0,.5,.5,0] if i in (0,1) else [.0,.12,.45,.57]) if fast else [0,.5,.25,.75]
        def pose(t):
            u=t/dur; w=wave(u); v=wave(2*u); h=wave(3*u); sleep=action=='sleep'
            blink=sum(pulse(t,z,.15) for z in [1.14+i*.16,3.67-i*.095]) if dur>3 else 0
            p=dict(move=[0,-.012+.006*v,0],body=[.005*v,.01*w,0],chest=[-.009*v,0,.008*w],neck=[.04*v,.09*w,0],neck_2=[0,.06*w,0],head=[-.025*h,.072*w,.055*v],jaw=[0,0,0],
                   tail=[.06*w,.12*v,.17*v],tail_2=[0,.21*v,.23*h],tail_tip=[0,.26*h,.22*w])
            for s,k in [('l',1),('r',-1)]:
                p['ear_'+s]=[0,k*(.08*h+.29*pulse(u,.28+.16*k,.053)),k*.09*v]
            if moving:
                for key,ph in zip(['back_l','back_r','front_l','front_r'],phases):
                    front=key.startswith('front')
                    p[key]=gait(u-ph,duty,stride*duty,lift*(1.53 if fast else 1)*(.86 if not front else 1),toe=.29 if i==4 else .42,fold=(.64 if i==4 else .95) if front else .61)
                p['move']=[(.013 if fast else .033)*w,(-.052+.043*wave(2*u+.32)) if fast else -.032+bob*wave(2*u+.1),0]
                p['body']=[.038*w if fast else .008*v,.025*w,.032*w]
                p['chest']=[-.045*w if fast else .004*v,-.057*w,-.049*w]
                p['neck']=[(.08 if fast else .044)*v,.038*w,0]
                p['head']=[-.06*wave(2*u-.12),.023*w,0]
                p['tail']=[(-.3 if fast else -.10) if i in (0,3) else -.06*w,.19*w,.17*w]
            if sleep:
                blink=1
                p.update(move=[0,-rest+.006*w,0],body=[.018,0,0],chest=[.028+.009*w,0,0],neck=[(.195 if i==0 else .345),.18,0],neck_2=[.26,.22,0],head=[.13+.017*w,.18,-.08])
                if i==4:p.update(neck=[.135,.13,0],neck_2=[.12,.16,0],head=[.04+.009*w,.12,0])
                if i in (0,3):p['tail']=[-.75,0,-.64];p['tail_2']=[-.34,0,-.47]
                for s,k in [('l',1),('r',-1)]:
                    p['front_'+s]=dict(at=[.04*k,.001,.39 if i==4 else -.15],shank=.18 if i==4 else 1.33,foot=.05 if i==4 else 1.0)
                    p['back_'+s]=dict(at=[.07*k,.002,.23],shank=-1.15,foot=-.61)
            if action=='eat':
                p['jaw']=[.056*(1+wave(7*u)),.025*wave(7*u+.25),0]
                p['move']=[0,(-.090 if i==2 else -.045),0];p['chest']=[.104 if i==2 else .044,0,0]
                lo,hi=0,1.49 if i==2 else 1.67
                for _ in range(13):
                    d=(lo+hi)*.5
                    p.update(neck=[(d*.70 if i==2 else d*.82),.035*w,0],neck_2=[(d*.49 if i==2 else d*.40),0,0],head=[(-.16 if i==2 else -.265)*d+.026*wave(7*u),-.042*w,0])
                    r.solve(p,False)
                    if r.point('mouth_tip','head')[1]/r.high>(.272 if i==2 else .105)+.026*v+.013*wave(7*u):lo=d
                    else:hi=d
            if action=='special':
                k=pulse(u,.48,.46)
                if i==0:
                    p.update(neck=[-.165*k,.16*w,0],head=[-.16*k,.05*v,.11*v],jaw=[.21*k,0,0],tail=[-.1,.48*v,.55*v])
                if i==1:
                    p.update(neck=[-.08*k,.29*v,0],head=[-.09*k,.21*v,.26*w],ear_l=[0,.36*h,.14*v],ear_r=[0,-.36*h,-.14*v],jaw=[.14*pulse(u,.39,.23),0,0])
                if i==2:
                    jump=pulse(u,.49,.223);bend=pulse(u,.25,.14)+pulse(u,.74,.14)
                    p.update(move=[0,-.013+.354*jump-.14*bend,0],body=[-.18*v*jump,0,0],neck=[-.24*k,0,0],head=[.16*k,0,.09*w])
                    for j in ['front_l','front_r','back_l','back_r']:
                        p[j]=dict(at=[0,.53*jump,.03*jump],shank=(1.05 if 'front' in j else .1)*jump,foot=.48*jump)
                if i==3:
                    p.update(neck=[-.14*k,.185*wave(5*u)*k,0],head=[-.049*k,.09*wave(5*u)*k,.22*wave(5*u)*k],tail=[-.28*k,0,.64*v],front_l=dict(at=[0,.2*k,.13*k],shank=.89*k,foot=.64*k))
                if i==4:
                    p.update(neck=[-.31*k,.22*w,0],head=[-.32*k,.17*w,.065*v],jaw=[.16*k,0,0],chest=[-.042*k,0,0],move=[.024*w,-.049*k,0])
            for s,k in [('l',1),('r',-1)]:p['lid_'+s]=[-.55*blink,0,0] if i==4 else [0,k*.55*blink,0]
            return p
        MOVES[a,action]=lambda:bake(r,pose,dur,True,a,action,**({'stride':stride} if moving else {}))
    for action,dur in zip(('walk','run','special','sleep','eat','idle'),(walk,run,[3.2,2.7,1.45,2.55,3.7][i],4.5,4.7,5.55)):clip(action,dur)
for i,a in enumerate(animals):install(i,a)
