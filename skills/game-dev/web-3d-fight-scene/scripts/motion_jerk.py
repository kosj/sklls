#!/usr/bin/env python3
"""motion_probe.py 기록 두 개(<이름>_old.json, <이름>_new.json)를 비교한다. 히트스톱 프레임은 뺀다.
tip_jerk: 칼끝 위치 3차 차분(작을수록 매끈), switch_acc: 동작이 바뀌는 프레임의 가속(튐), idle_head_jerk: 대기 동작 중 머리 떨림. 단위 mm/프레임.
"""
import json, sys, math
def nrm(v): return math.sqrt(sum(x*x for x in v))
def stats(f):
    R=json.load(open(f)); out={}
    F=len(R[0]['fr'])
    sw=[]; jerk=[]; idle=[]
    for fi in range(F):
        for key in ['tip','head','hip']:
            for i in range(2,len(R)-1):
                if R[i]['freeze'] or R[i+1]['freeze'] or R[i-1]['freeze'] or R[i-2]['freeze']: continue
                p=[R[j]['fr'][fi][key] for j in (i-2,i-1,i,i+1)]
                j3=nrm([p[3][k]-3*p[2][k]+3*p[1][k]-p[0][k] for k in range(3)])
                a=nrm([p[3][k]-2*p[2][k]+p[1][k] for k in range(3)])
                c=[R[j]['fr'][fi]['clip'] for j in (i-1,i,i+1)]
                if key=='tip': jerk.append(j3)
                if c[0]!=c[1] or c[1]!=c[2]: sw.append(a)
                if key=='head' and all(x and x.startswith(('idle','focus','stand')) for x in c): idle.append(j3)
    s=sorted(jerk); si=sorted(idle) or [0]
    return {'tip_jerk_mean_mm':round(1000*sum(jerk)/len(jerk),3),'tip_jerk_p99_mm':round(1000*s[int(len(s)*.99)],2),'switch_acc_max_mm':round(1000*max(sw),1),'switch_acc_mean_mm':round(1000*sum(sw)/len(sw),2),'idle_head_jerk_mm':round(1000*sum(si)/len(si),3)}
for b in sys.argv[1:]:
    print(b,'old',stats('%s_old.json'%b)); print(b,'new',stats('%s_new.json'%b))
