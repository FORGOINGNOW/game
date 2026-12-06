"""Deterministic game simulation with a player-level currency and pity state."""
from collections import defaultdict
from datetime import date, datetime, time, timedelta
import json
from math import exp

import numpy as np

START = date(2026, 1, 1)
DAYS = 84
END = START + timedelta(days=DAYS)
NAMES = ("login_log","recharge_order","gacha_detail","resource_flow","quest_battle_log","onboarding")
TIMES = dict(zip(NAMES,(2,2,3,2,4,3)))


def local(day, hour=0):
    return datetime.combine(day,time(hour))


def weight(t):
    if 1<=t<=3:
        return 3.5*exp(-.3*(t-1))
    if 22<=t<=24:
        return 2.2*exp(-.3*(t-22))
    return .75+.25*exp(-.05*t)


def draw(rng, pity, guarantee, up, off, common):
    chance = min(1,.006+.06*max(0,pity-73)) if pity<90 else 1
    if rng.random()<chance:
        featured=guarantee or rng.random()<.5
        return (up if featured else off),5,1,int(not featured)
    rarity=4 if rng.random()<.13 else 3
    return common[rarity-3],rarity,pity+1,guarantee


def simulate(seed=942):
    rng=np.random.default_rng(seed)
    facts={name:[] for name in NAMES}
    dims={"dim_user_info":[], "dim_item_config":[], "dim_gacha_pool":[], "dim_version":[]}
    pools={}
    serial=0

    def key():
        nonlocal serial
        serial+=1
        return f"{serial:032x}"

    def emit(name,*args):
        k=key()
        facts[name].append((k,uid,*args))
        return k

    def flow(item,delta,reason,ref):
        nonlocal stamp
        before=balance[item]
        after=before+delta
        if after<0:
            raise ValueError("insufficient currency")
        balance[item]=after
        stamp+=timedelta(microseconds=1)
        emit("resource_flow",stamp,item,"IN" if delta>0 else "OUT",abs(delta),before,after,reason,day,ref)

    for item,name,kind,rarity in [(101,"免费原石","currency",1),(102,"付费结晶","currency",1),
        (103,"金币","currency",1),(104,"体力","currency",1),(201,"纠缠之缘","gacha_ticket",1),
        (1001,"初始旅伴","character",4),(1002,"常驻旅伴","character",5),(1003,"巡游者","character",4),(1004,"远行者","character",5),
        (2001,"练习长剑","weapon",3),(2002,"常驻长剑","weapon",5),(2003,"锻造长剑","weapon",4)]:
        dims["dim_item_config"].append((item,name,kind,rarity))
    for index in range(4):
        start=START+timedelta(days=21*index)
        stop=start+timedelta(days=21)
        for offset,kind,item in [(0,"limited_char",1010+index),(1,"limited_weapon",2010+index)]:
            pid=20260101+index*10+offset
            dims["dim_item_config"].append((item,f"限定 {kind} {index+1}","character" if offset==0 else "weapon",5))
            pools[pid]=(kind,item)
            dims["dim_gacha_pool"].append((pid,f"第 {index+1} 期 {kind}",kind,item,local(start),local(stop)))
    dims["dim_gacha_pool"].append((20260999,"常驻","standard",1002,local(START),local(END)))
    pools[20260999]=("standard",1002)
    for k in range(2):
        d=START+timedelta(days=42*k)
        dims["dim_version"].append((k+1,d,d+timedelta(days=41)))

    uid=100000000
    for register_offset in range(DAYS):
        for _ in range(720 if register_offset==0 else 24):
            uid+=1
            registered=START+timedelta(days=register_offset)
            reg=local(registered,7)
            funnel=rng.random()
            cohort_stage=[("INSTALL",0),("CREATE",0)]
            for stage,prob in [("PROLOGUE",.78),("UNLOCK",.68),("FIRST_TEN",.62),("D1_RETURN",.45)]:
                if funnel<prob:
                    cohort_stage.append((stage,int(stage=="D1_RETURN")))
            channel=str(rng.choice(["appstore","bilibili","taptap","official_pc","douyin_ad"]))
            device=str(rng.choice(["high","mid","low"],p=[.27,.52,.21]))
            segment=str(rng.choice(["non_payer","minnow","dolphin","whale"],p=[.806,.143,.041,.010]))
            schedule=defaultdict(list)
            for k in range(4):
                begin=21*k
                possible=np.arange(max(begin,register_offset),begin+21)
                if not len(possible):
                    continue
                wp=np.array([weight(int(n)%42+1) for n in possible])
                early=possible[possible<begin+3]
                tail=possible[possible>=begin+3]
                choices=early if len(early) and (not len(tail) or rng.random()<.84) else tail
                weights=np.array([wp[int(n-possible[0])] for n in choices])
                selected=int(rng.choice(choices,p=weights/weights.sum()))
                if segment!="non_payer" or (funnel<.68 and rng.random()<.76):
                    amount={"non_payer":0,"minnow":30,"dolphin":198,"whale":648}[segment]
                    n={"non_payer":20,"minnow":30,"dolphin":50,"whale":100}[segment] if funnel<.68 else 0
                    if segment=="minnow" and k==3:
                        amount=0
                    weapon=int(rng.random()<.12 and segment in {"dolphin","whale"})
                    schedule[selected].append((20260101+k*10+weapon,n,amount))
            if funnel<.62:
                schedule[register_offset].insert(0,(20260999,10,0))
            skill=rng.random()
            challenge = set()
            if skill>.48:
                for start in range(0,DAYS,14):
                    valid=list(range(max(start,register_offset),start+14))
                    if valid:
                        choices=valid[-2:] if rng.random()<.76 else valid
                        challenge.add(int(rng.choice(choices)))
            story_day=min(DAYS-1,register_offset+int(rng.integers(3,8)))
            story_days={v: v+int(rng.integers(3,8)) for v in (0,42) if register_offset<v}
            state=defaultdict(lambda:(1,0))
            balance=defaultdict(int)
            owned={1001:reg}
            growth={}
            paid_total=0
            first_pay=None
            retained={}
            for offset in range(register_offset,DAYS):
                day=START+timedelta(days=offset)
                age=offset-register_offset
                t=offset%42+1
                p=(.12+.44*exp(-age/14))*(.75+.5*skill)*weight(t)
                if day.weekday()>=5 and t not in (1,2,3,22,23,24):
                    p*=1.15
                active=age==0 or (funnel<.45 if age==1 else rng.random()<min(.95,p))
                batches=schedule[offset] if age!=1 or active else []
                if age==1 and not active:
                    if offset%21!=20:
                        schedule[offset+1].extend(schedule[offset])
                active=active or bool(batches) or (age>1 and offset in challenge)
                active=active or (age>1 and offset in growth)
                if not active:
                    continue
                stamp=local(day,7)+timedelta(minutes=30) if uid%17==0 else local(day,8)
                duration=1800 if uid%211==0 and age==0 else int(rng.integers(450,6300))
                fps=float(rng.uniform(*{"high":(48,60),"mid":(32,57),"low":(15,43)}[device]))
                emit("login_log",stamp,stamp+timedelta(seconds=duration),duration,fps,day,0)
                for stage,delta in cohort_stage:
                    if age==delta:
                        emit("onboarding",stage,local(day,8)+timedelta(minutes={"INSTALL":1,"CREATE":2,"PROLOGUE":3,"UNLOCK":4,"FIRST_TEN":61,"D1_RETURN":1}[stage]),day)
                stamp=local(day,9)
                for request,pulls,amount in batches:
                    if amount:
                        stamp+=timedelta(microseconds=1)
                        product="monthly_card" if amount==30 else f"topup_{amount}"
                        count=int(rng.integers(4,8)) if segment=="whale" else 1
                        for _ in range(count):
                            k=emit("recharge_order",stamp,product,amount,"SUCCESS",day,request)
                            if first_pay is None:
                                first_pay=stamp
                            paid_total+=amount
                            flow(102,amount*10,"RECHARGE",k)
                            stamp+=timedelta(microseconds=1)
                    for _ in range(pulls//10):
                        kind,up=pools[request]
                        bid=key()
                        source=102 if balance[102]>=1600 and amount else 101
                        if source==101:
                            flow(101,1640,"EVENT_REWARD",bid)
                        flow(source,-1600,"GACHA_EXCHANGE",bid)
                        flow(201,10,"GACHA_EXCHANGE",bid)
                        for pos in range(1,11):
                            pity,guarantee=state[kind]
                            item,rarity,next_pity,next_guarantee=draw(rng,pity,guarantee,up,
                                2002 if kind=="limited_weapon" else 1004 if kind=="standard" else 1002,
                                (2001,2003 if kind=="limited_weapon" else 1003))
                            draw_id=key()
                            flow(201,-1,"GACHA_DRAW",draw_id)
                            stamp+=timedelta(microseconds=1)
                            facts["gacha_detail"].append((draw_id,uid,request,stamp,10,201,pity,guarantee,item,rarity,day,bid,pos,"paid" if source==102 else "free"))
                            state[kind]=(next_pity,next_guarantee)
                            if 1000<=item<2000 and item not in owned:
                                owned[item]=stamp
                                if 1010<=item<1020 and skill>.38:
                                    growth.setdefault(offset+int(rng.integers(3,8)),[]).append(item)
                stamp=local(day,13)
                def quest(kind,stage,result="COMPLETE",star=None,retry=0,lineup=None):
                    emit("quest_battle_log",kind,stage,stamp,stamp+timedelta(minutes=12),result,star,retry,lineup,day)
                if offset==story_day or offset in story_days.values():
                    quest("MAIN_QUEST",f"STORY_V{(offset//42)+1}")
                    quest("SIDE_QUEST",f"EXPLORATION_V{(offset//42)+1}")
                if offset in growth:
                    for item in growth[offset]:
                        flow(104,120,"DAILY_QUEST",str(item))
                        flow(104,-120,"DOMAIN_COST",str(item))
                        flow(301,12,"DOMAIN_REWARD",str(item))
                        flow(301,-12,"ASCENSION",str(item))
                        quest("DAILY_DOMAIN",f"ASCEND_{item}")
                if offset in challenge:
                    eligible=[x for x,acq in owned.items() if acq.date()<day or x==1001]
                    lineup=json.dumps(eligible[:4])
                    stars=3 if rng.random()<.45 else int(rng.integers(0,3))
                    quest("ABYSS",f"ABYSS_{offset//14+1}_12", "COMPLETE" if stars else "FAIL",stars,int(rng.integers(0,9)),lineup)
            actual="non_payer" if paid_total==0 else "minnow" if paid_total<99 else "dolphin" if paid_total<1000 else "whale"
            dims["dim_user_info"].append((uid,reg,registered,channel,device,first_pay,actual))
    dims["dim_item_config"].append((301,"突破材料","material",1))
    return dims,facts
