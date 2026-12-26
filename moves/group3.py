"""Bake via python pose.py moves/group3.py. Stride is total travel per loop in body heights."""
from pose import Rig, gait, bake, R
from pathlib import Path
import math
MOVES={}
animals=['giraffe','hippo','camel','monkey','fennec']
def wave(x):return math.sin(math.tau*x)
def pulse(t,c,w):return math.cos(math.pi*.5*min(1,abs(t-c)/w))**2

def install(i,a):
    if not (Path(R) / 'test_models' / f'{a}.glb').exists(): return
    r=Rig(a,a)
    walk,run,step,dash,lift,bob,rest=[
        (1.76,.88,1.03,1.55,.102,.012,.73),
        (1.35,.73,.66,.96,.093,.011,.246),
        (1.55,.87,.95,1.39,.102,.019,.60),
        (1.08,.62,.79,1.27,.117,.023,.53),
        (.94,.52,.96,1.52,.136,.018,.58)][i]
    def clip(action,dur):
        fast=action=='run'; moving=fast or action=='walk'
        stride=dash if fast else step
        duty=(.42 if fast else .64)
        phases=([0,.5,.5,0] if i==1 else [.0,.12,.45,.57]) if fast else [0,.5,.09,.59] if i in (0,2) else [0,.5,.25,.75]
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
                p['move']=[(.018 if fast else .045 if i in (0,2) else .025)*w,(-.052+.043*wave(2*u+.32)) if fast else -.032+bob*wave(2*u+.1),0]
                p['body']=[.038*w if fast else .008*v,.025*w,.032*w]
                p['chest']=[-.045*w if fast else .004*v,-.057*w,-.049*w]
                p['neck']=[(.08 if fast else .044)*v,.038*w,0]
                p['head']=[-.06*wave(2*u-.12),.023*w,0]
                p['tail']=[(-.3 if fast else -.10) if i in (0,2) else -.06*w,.19*w,.17*w]
            if i==1:p['jaw']=[-.255+.021*v,0,0]
            if i==3:
                p['tail']=[.06*v,.31*w,.18*h]
                p['tail_2']=[.105*w,.22*v,.07*h]
            if sleep:
                blink=1
                p.update(move=[0,-rest+.006*w,0],body=[.006,0,0],chest=[.009*v,0,0],neck=[.28,.18,0],neck_2=[.175,.15,0],head=[.155+.017*w,.18,-.08])
                if i==0:
                    p.update(neck=[-.36,.30,0],neck_2=[-.23,.1,0],head=[.55+.023*w,.45,0])
                if i==1:p.update(neck=[.18,.16,0],neck_2=[.01,0,0],head=[.02+.015*w,.17,.05])
                if i==2:p.update(neck=[.254,.19,0],neck_2=[.27,.22,0],head=[.19+.021*w,.37,-.14])
                if i==3:p.update(head=[.41+.01*w,.32,-.1],tail=[.06,.55,0])
                if i==4:p.update(neck=[.33,-.49,0],neck_2=[.19,-.56,0],head=[.32+.01*w,-.45,-.18],tail=[-.55,.54,-.36],tail_2=[-.18,.54,-.23])
                if i in (0,2):p['tail']=[-.83,0,-.73];p['tail_2']=[-.57,0,-.47]
                for s,k in [('l',1),('r',-1)]:
                    p['front_'+s]=dict(at=[.052*k,0,[-.145,.21,-.12,.46,.39][i]],shank=[1.47,.22,1.36,-1.31,-1.09][i],foot=.53 if i in (0,2) else .06)
                    p['back_'+s]=dict(at=[.064*k,0,.207],shank=-1.13,foot=-.51)
            if action=='eat':
                p['jaw']=[(-.198 if i==1 else .055)+(.075 if i==1 else .049)*wave(6*u),.018*wave(6*u+.25),0]
                if i==0:p.update(neck=[-.108+.019*v,.03*v,0],neck_2=[-.151+.015*w,0,0],head=[-.25+.035*h,0,.08*w])
                else:
                    p['move']=[0,-.056,0];p['chest']=[.039,0,0]
                    lo,hi=0,1.6
                    for _ in range(12):
                        d=(lo+hi)*.5
                        p.update(neck=[d*.69,.024*w,0],neck_2=[d*.41,0,0],head=[(-.41 if i==4 else -.16)*d+.018*wave(6*u),-.01*w,0])
                        r.solve(p,False)
                        if r.point('mouth_tip','head')[1]/r.high>[0,.31,.56,.64,.558][i]+.025*v:lo=d
                        else:hi=d
                    if i==4:
                        for side in ("l","r"):p["ear_"+side]=[-1.13,.04*w,0]
            if action=='special':
                k=pulse(u,.5,.46)
                if i==0:
                    p.update(neck=[-.27*k,.22*w,.055*w],neck_2=[-.17*k,.14*w,0],head=[-.17*k,.28*v,.18*w],jaw=[.09*k,0,0])
                if i==1:
                    p.update(neck=[-.285*k,.058*w,0],head=[-.32*k,.12*w,.045*v],jaw=[-.264+.88*k,0,0],ear_l=[0,.29*h,.15*v])
                    blink=max(blink,k**5)
                if i==2:
                    p.update(neck=[.25*k,.16*w,0],neck_2=[.202*k,.14*v,0],head=[.134*v,.16*w,.20*w],jaw=[.11*k,0,0],tail=[-.12,.34*w,.32*v])
                if i==3:
                    p.update(neck=[-.15*k,-.24*k,0],head=[.018,-.38*k,-.15*k],tail=[-.33*k,.68*k,.28*w],tail_2=[-.24*k,.39*w,0],move=[.072*k,-.05*k,0],front_r=dict(at=[-.15*k,.7*k,.335*k],shank=-.98*k,foot=-1.35*k))
                if i==4:
                    p.update(neck=[-.112*k,.31*v,0],head=[-.13*k,.21*v,.26*w],ear_l=[0,.46*v,-.27*k],ear_r=[0,-.45*h,.28*k],tail=[-.35*k,.36*h,0])
            for s,k in [('l',1),('r',-1)]:p['lid_'+s]=[-.55*blink,0,0] if i in (1,3,4) else [0,k*.55*blink,0]
            return p
        MOVES[a,action]=lambda:bake(r,pose,dur,True,a,action,**({'stride':stride} if moving else {}))
    for action,dur in zip(('walk','run','special','sleep','eat','idle'),(walk,run,[3.7,3.6,3.4,3.1,3.2][i],4.5,4.7,5.55)):clip(action,dur)
for i,a in enumerate(animals):install(i,a)
