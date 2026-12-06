"""Business analysis on the validated v2 warehouse snapshot."""
from html import escape
import json

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from rpg_quality import rows
from rpg_report import table

FEATURES=["online_minutes","prologue","unlocked","first_ten","d0_draws","d0_paid","domain"]


def pity_survival(histogram):
    """Exclusive risk sets: censored sequences contribute through their final draw."""
    observed={int(r["length"]):r for r in histogram}
    risk=sum(r["events"]+r["censored"] for r in histogram)
    total=risk
    survival=1.
    mean=0.
    curve=[]
    for step in range(1,91):
        if not risk:
            break
        row=observed.get(step,{"events":0,"censored":0})
        mean+=survival
        survival*=1-row["events"]/risk
        curve.append({"draw":step,"risk":risk,"five_star_cdf":1-survival})
        risk-=row["events"]+row["censored"]
    return {"sequences":total,"completed":sum(r["events"] for r in histogram),
            "censored":sum(r["censored"] for r in histogram),"restricted_mean":mean,
            "last_supported_draw":len(curve),"curve":curve}


def retention_model(cur):
    data=pd.DataFrame(rows(cur,"""
    WITH onboarding AS (
      SELECT o.uid,MAX(stage='PROLOGUE') AS prologue, MAX(stage='UNLOCK') AS unlocked,
      MAX(stage='FIRST_TEN') AS first_ten
      FROM dwd_onboarding o JOIN dim_user_info u ON u.uid=o.uid AND o.dt=u.register_dt
      WHERE stage IN ('PROLOGUE','UNLOCK','FIRST_TEN') GROUP BY o.uid
    ), draws AS (
      SELECT g.uid,COUNT(*) AS d0_draws FROM dwd_gacha_detail g JOIN dim_user_info u
      ON u.uid=g.uid AND g.dt=u.register_dt GROUP BY g.uid
    ), domains AS (
      SELECT q.uid,COUNT(*) AS domain FROM dwd_quest_battle_log q JOIN dim_user_info u
      ON q.uid=u.uid AND q.dt=u.register_dt WHERE activity_type='DAILY_DOMAIN' GROUP BY q.uid
    )
    SELECT u.uid,u.register_dt,s.daily_online_sec/60 AS online_minutes,COALESCE(o.prologue,0) AS prologue,
    COALESCE(o.unlocked,0) AS unlocked,COALESCE(o.first_ten,0) AS first_ten,
    COALESCE(g.d0_draws,0) AS d0_draws,s.total_recharge_rmb AS d0_paid,
    COALESCE(q.domain,0) AS domain,1-y.is_active_today AS target
    FROM dim_user_info u JOIN dws_user_daily_snapshot s ON s.uid=u.uid AND s.dt=u.register_dt
    JOIN dws_user_daily_snapshot y ON y.uid=u.uid AND y.dt=u.register_dt+INTERVAL 7 DAY
    LEFT JOIN onboarding o ON o.uid=u.uid LEFT JOIN draws g ON g.uid=u.uid LEFT JOIN domains q ON q.uid=u.uid
    ORDER BY u.register_dt,u.uid
    """))
    data["register_dt"]=pd.to_datetime(data.register_dt)
    splits=[data.loc[data.register_dt.between(a,b)] for a,b in [
        ("2026-01-01","2026-01-24"),("2026-02-01","2026-02-11"),("2026-02-19","2026-03-18")]]
    if not data.uid.is_unique or any(
        a.register_dt.max()+pd.Timedelta(days=7)>=b.register_dt.min() or
        not set(a.uid).isdisjoint(b.uid) for a,b in zip(splits,splits[1:])):
        raise RuntimeError("Registration cohorts overlap in labels or accounts")
    train,val,test=splits

    def forest(leaves):
        return HistGradientBoostingClassifier(max_leaf_nodes=leaves,learning_rate=.07,max_iter=65,random_state=942)

    tuning=[]
    for leaves in (3,7,15):
        m=forest(leaves).fit(train[FEATURES],train.target)
        tuning.append({"leaves":leaves,"validation_ap":average_precision_score(val.target,m.predict_proba(val[FEATURES])[:,1])})
    best=max(tuning,key=lambda t:t["validation_ap"])["leaves"]
    score={}
    fit=pd.concat([train,val])
    for name,m in [("常数基线",DummyClassifier(strategy="prior")),
                   ("逻辑回归",make_pipeline(StandardScaler(),LogisticRegression(max_iter=300))),
                   ("直方图梯度提升树",forest(best))]:
        m.fit(fit[FEATURES],fit.target)
        p=m.predict_proba(test[FEATURES])[:,1]
        high=np.argsort(-p,kind="stable")[:len(p)//5]
        score[name]={"AP":average_precision_score(test.target,p),"AUC":roc_auc_score(test.target,p),
                     "Brier":brier_score_loss(test.target,p),"Top20":float(test.target.iloc[high].mean())}
    importance=permutation_importance(m,test[FEATURES],test.target,scoring="average_precision",random_state=942,n_repeats=5)
    return {"features":FEATURES,"splits":[{"start":str(x.register_dt.min().date()),"end":str(x.register_dt.max().date()),
            "players":len(x),"positive":float(x.target.mean())} for x in splits],
            "validation":tuning,"best_leaves":best,"scores":score,
            "importance":dict(zip(FEATURES,map(float,importance.importances_mean)))}


def analyze(cur,base):
    sequences=rows(cur,"""
      WITH numbered AS (
        SELECT g.*,p.pool_type,COALESCE(SUM(output_rarity=5) OVER(
          PARTITION BY uid,p.pool_type ORDER BY gacha_time,gacha_id
          ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING),0) AS cycle
        FROM dwd_gacha_detail g JOIN dim_gacha_pool p USING(pool_id)
      ), histories AS (
        SELECT uid,pool_type,cycle,MAX(pity_count) AS length,MAX(output_rarity=5) AS hit
        FROM numbered GROUP BY uid,pool_type,cycle
      )
      SELECT pool_type,length,SUM(hit) AS events,COUNT(*)-SUM(hit) AS censored
      FROM histories GROUP BY pool_type,length ORDER BY pool_type,length
    """)
    survival={kind:pity_survival([r for r in sequences if r["pool_type"]==kind])
              for kind in sorted({r["pool_type"] for r in sequences})}
    content=rows(cur,"""
      WITH first_completion AS (
        SELECT q.uid,q.stage_id,v.version_id,MIN(q.dt) AS completed,v.start_dt
        FROM dwd_quest_battle_log q JOIN dim_version v ON q.dt BETWEEN v.start_dt AND v.end_dt
        WHERE activity_type IN ('MAIN_QUEST','SIDE_QUEST') AND result_status='COMPLETE'
        GROUP BY q.uid,q.stage_id,v.version_id,v.start_dt
      )
      SELECT version_id,stage_id,COUNT(*) AS completed,
      SUM(DATEDIFF(completed,start_dt)<7) AS week1,
      SUM(DATEDIFF(completed,start_dt)<14) AS fortnight
      FROM first_completion GROUP BY version_id,stage_id ORDER BY version_id,stage_id
    """)
    cohorts=rows(cur,"""
      SELECT v.version_id,u.channel_id,COUNT(*) AS players,
      COUNT(s7.uid) AS mature7,SUM(COALESCE(s7.is_active_today,0)) AS returned7,
      COUNT(s30.uid) AS mature30,SUM(COALESCE(s30.is_active_today,0)) AS returned30
      FROM dim_user_info u JOIN dim_version v ON u.register_dt BETWEEN v.start_dt AND v.end_dt
      LEFT JOIN dws_user_daily_snapshot s7 ON s7.uid=u.uid AND s7.dt=u.register_dt+INTERVAL 7 DAY
      LEFT JOIN dws_user_daily_snapshot s30 ON s30.uid=u.uid AND s30.dt=u.register_dt+INTERVAL 30 DAY
      GROUP BY v.version_id,u.channel_id ORDER BY v.version_id,u.channel_id
    """)
    if sum(c["players"] for c in cohorts)!=base["counts"]["dim_user_info"]:
        raise RuntimeError("Channel cohorts do not reconcile to the user dimension")
    if sum(m["completed"] for m in survival.values())!=sum(d["five_stars"] for d in base["daily"]):
        raise RuntimeError("Pity intervals do not reconcile to five-star draws")
    phases=[]
    days=base["daily"]
    for v in range(2):
        current=days[v*42:(v+1)*42]
        for label,a,b in [("上半开池 3 日",0,3),("首轮内容消耗",3,14),("上半尾段",14,21),
                          ("下半开池 3 日",21,24),("下半尾段",24,42)]:
            part=current[a:b]
            phases.append({"version":v+1,"phase":label,"mean_dau":sum(x["dau"] for x in part)/len(part),
                           "draws":sum(x["draws"] for x in part),"gross_rmb":sum(x["gross_rmb"] for x in part)})
    model=retention_model(cur)
    return {"phases":phases,"survival":survival,"content":content,"cohorts":cohorts,"model":model}


def report(r,base):
    percent=lambda a,b:f"{a/b:.1%}" if b else "未成熟"
    phases=table(["版本","阶段","日均 DAU","抽数","成功流水（元）"],
        [(x["version"],x["phase"],f'{x["mean_dau"]:,.1f}',f'{x["draws"]:,}',f'{x["gross_rmb"]:,.0f}') for x in r["phases"]])
    content=table(["版本","内容","完成人数","7 日内完成占比","14 日内完成占比"],
        [(g["version_id"],g["stage_id"],g["completed"],percent(g["week1"],g["completed"]),
          percent(g["fortnight"],g["completed"])) for g in r["content"]])
    risk=table(["池类型","已出五星序列","右删失序列","有观测支撑的末抽","受限平均抽数"],
        [(k,x["completed"],x["censored"],x["last_supported_draw"],f'{x["restricted_mean"]:.1f}') for k,x in r["survival"].items()])
    curve=r["survival"]["limited_char"]["curve"]
    line=" ".join(f'{8+4*x["draw"]},{112-100*x["five_star_cdf"]:.1f}' for x in curve)
    channels=table(["版本","来源","注册","D7 成熟","D7","D30 成熟","D30"],
        [(x["version_id"],x["channel_id"],x["players"],x["mature7"],percent(x["returned7"],x["mature7"]),
          x["mature30"],percent(x["returned30"],x["mature30"])) for x in r["cohorts"]])
    pools=table(["限定卡池","前三日流水","前三日抽数","样本抽数","两项均在 60%–75%"],
        [(x["pool_name"],percent(x["launch_revenue_share"],1),percent(x["launch_draw_share"],1),x["draws"],
          "是" if all(.60<=q<=.75 for q in (x["launch_revenue_share"],x["launch_draw_share"])) else "否")
          for x in base["pools"] if x["pool_type"]!="standard" and x["launch_revenue_share"] is not None])
    model=r["model"]
    scores=table(["模型","AP","AUC","Brier","最高 20% 风险组实际未回访"],
        [(k,f'{x["AP"]:.3f}',f'{x["AUC"]:.3f}',f'{x["Brier"]:.3f}',percent(x["Top20"],1)) for k,x in model["scores"].items()])
    splits=table(["用途","注册期起","注册期止","样本数","未回访率"],
        [(n,x["start"],x["end"],x["players"],percent(x["positive"],1)) for n,x in zip(["训练","调参","留出测试"],model["splits"])])
    imp=table(["首日可用特征","打乱后的平均 AP 降幅"],
        [(k,f"{v:+.4f}") for k,v in sorted(model["importance"].items(),key=lambda pair:-pair[1])])
    growth=table(["角色","满七日获取人数","7 日突破率"],[(x["cid"],x["eligible"],percent(x["upgraded"],x["eligible"])) for x in base["growth"]])
    abyss=table(["高难期","参与人数","满星率","末 48 小时挑战占比","平均重开"],
        [(x["stage_id"],x["players"],percent(x["full_star_users"],x["players"]),percent(x["last_48h"],x["attempts"]),
          f'{x["mean_retries"]:.1f}') for x in base["abyss"]])
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RPG v2 经营分析与模型复盘</title><style>
body{{margin:0;background:#ecf2f6;color:#183149;font:16px/1.6 "Microsoft YaHei",sans-serif}}main{{max-width:1080px;margin:auto;padding:24px 16px}}section,header{{background:white;border-radius:12px;padding:24px;margin:0 0 16px}}header{{background:#203b55;color:white}}a{{color:inherit}}h1,h2{{margin:0 0 12px}}table{{border-collapse:collapse;width:100%;font-size:14px}}th,td{{text-align:left;padding:7px;border-bottom:1px solid #dce5ed}}th{{background:#e9f0f6}}.scroll{{overflow:auto;margin:12px 0}}svg{{width:min(100%,530px);display:block}}small{{color:#496078}}</style>
<main><header><h1>内容向 RPG v2 · 经营与模型复盘</h1><p>两个 42 天模拟版本 · <a href="RPG数据底座重建.html">数据底座验收</a></p></header>
<section><h2>版本节奏与卡池放量</h2><p>按版本内相同阶段比 DAU、抽卡和成功流水。判断卡池开局偏弱时，分别看流水和参与抽数，并核对样本规模。文档区间用于模拟校准。</p>{phases}{pools}</section>
<section><h2>抽卡保底与未完成序列</h2><p>每次出五星开启下一次等待。同一玩家、同一池类型跨卡池延续。观测结束仍未出五星的序列按最后一次抽数右删失。用 Kaplan–Meier 估计累计出金率，表中均值只累加到有观测支撑的末抽。玩家何时停止抽卡可能和消费意愿、保底进度有关，因此该曲线不能直接解释为真实出率或规则概率。</p>{risk}
<svg viewBox="0 0 400 128" role="img" aria-label="限定角色池累计出金曲线"><line x1="8" x2="368" y1="112" y2="112" stroke="#a5bccb"/><polyline points="{escape(line)}" fill="none" stroke="#216486" stroke-width="2"/><text x="12" y="126" font-size="10">第 1 抽</text><text x="323" y="126" font-size="10">第 90 抽</text></svg></section>
<section><h2>内容消耗、角色成长与高难</h2><p>剧情和探索的 7／14 日占比以最终完成人数为分母，用于看消耗时点。上线触达率需要曝光分母。突破率仅用满七日的角色获取队列。深渊末 48 小时占比用于评估结算压力。</p>{content}{growth}{abyss}</section>
<section><h2>获客与回流</h2><p>渠道队列分别使用已成熟的 D7、D30 分母。第二版本尾部注册玩家仍需等待观察期。模拟渠道没有获客成本或真实归因，无法判断投放回报。</p>{channels}</section>
<section><h2>首日预测 D7 未回访</h2><p>首日结束后打分，只用首日时长、序章、解锁、十连、抽数、充值和副本参与。不使用历史累计付费分层或后续回访字段。按注册日顺序切分，留七天成熟间隔。梯度提升树在验证集比较 3／7／15 个叶节点，选中 {model["best_leaves"]}，再与基线一起用训练、验证集合重训。当前按事件业务日回看首日数据。正式上线还需按接收时间重放，验证迟到事件对评分的影响。留出结果只衡量模拟数据。</p>{splits}{scores}{imp}</section>
</main></html>"""


def publish_business(result,base,output):
    output.mkdir(parents=True,exist_ok=True)
    (output/"rpg_v2_business.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    (output/"RPG经营与模型复盘.html").write_text(report(result,base),encoding="utf8")
