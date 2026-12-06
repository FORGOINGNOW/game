"""Aggregate diagnosis and point-in-time D7 prediction."""
from datetime import date, timedelta
from html import escape
import json

import numpy as np
import optuna
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["minutes", "tutorial", "story", "crash", "android"]
REASONS = {"duplicate": "重放重复", "unknown_player": "缺失或无效玩家", "bad_time": "注册前或无效时间",
           "bad_duration": "异常时长", "bad_money": "无效金额或订单", "invalid_refund": "无有效原单",
           "duplicate_order": "重复购买订单", "bad_kind": "未知事件"}
ORIGIN = date(2026, 1, 1)


def query(conn, statement):
    with conn.cursor() as cur:
        cur.execute(statement)
        return pd.DataFrame(cur.fetchall(), columns=[col[0] for col in cur.description])


def partitions(frame):
    day = (pd.to_datetime(frame.cohort) - pd.Timestamp(ORIGIN)).dt.days
    splits = [frame.loc[day.between(lo, hi)] for lo, hi in [(0, 27), (35, 48), (56, 76)]]
    assert sum(len(s) for s in splits) > 0
    for left, right in zip(splits, splits[1:]):
        assert max(left.cohort) + timedelta(days=7) < min(right.cohort)
        assert set(left.player_id).isdisjoint(right.player_id)
    return splits


def model(conn):
    frame = query(conn, """
SELECT p.player_id, p.cohort, (p.platform='Android') AS android,
 COALESCE(SUM(CASE WHEN e.kind='session' THEN e.payload ELSE 0 END),0) AS minutes,
 MAX(IF(e.kind='tutorial',1,0)) AS tutorial, MAX(IF(e.kind='story',1,0)) AS story,
 MAX(IF(e.kind='crash',1,0)) AS crash, 1-COALESCE(d.active,0) AS target,
 MAX(e.received_utc) AS last_input
FROM ods_players p
LEFT JOIN dwd_events e ON p.player_id=e.player_id AND e.biz_date=p.cohort
 AND e.received_utc<TIMESTAMPADD(HOUR,16,p.cohort)
 AND e.kind IN ('session','tutorial','story','crash')
LEFT JOIN dws_player_day d ON p.player_id=d.player_id AND d.biz_date=TIMESTAMPADD(DAY,7,p.cohort)
WHERE p.cohort<='2026-03-18'
GROUP BY p.player_id,p.cohort,p.platform,d.active
""")
    assert frame.player_id.is_unique
    assert frame.last_input.dropna().lt((pd.to_datetime(frame.cohort) + pd.Timedelta(hours=16)).loc[frame.last_input.notna()]).all()
    train, val, test = partitions(frame)
    x, y = train[FEATURES], train.target
    vx, vy = val[FEATURES], val.target
    tx, ty = test[FEATURES], test.target
    optuna.logging.set_verbosity(optuna.logging.WARNING)

    def objective(trial):
        params = {"max_depth": trial.suggest_int("max_depth", 2, 9),
                  "min_samples_leaf": trial.suggest_int("min_samples_leaf", 8, 100, log=True),
                  "max_features": trial.suggest_float("max_features", .4, 1)}
        forest = RandomForestClassifier(n_estimators=120, random_state=42, n_jobs=2, **params)
        forest.fit(x, y)
        return average_precision_score(vy, forest.predict_proba(vx)[:, 1])

    study = optuna.create_study(direction="maximize", sampler=optuna.samplers.TPESampler(seed=42, n_startup_trials=5))
    study.optimize(objective, n_trials=16)
    models = {"常数基线": DummyClassifier(strategy="prior"),
              "逻辑回归": make_pipeline(StandardScaler(), LogisticRegression(max_iter=500)),
              "随机森林": RandomForestClassifier(n_estimators=120, random_state=42, n_jobs=2, **study.best_params)}
    fit = pd.concat([train, val])
    scores = {}
    for name, estimator in models.items():
        estimator.fit(fit[FEATURES], fit.target)
        predicted = estimator.predict_proba(tx)[:, 1]
        top = np.argsort(-predicted, kind="stable")[:int(.2 * len(test))]
        scores[name] = {"AP": average_precision_score(ty, predicted), "ROC AUC": roc_auc_score(ty, predicted),
                        "Brier": brier_score_loss(ty, predicted), "Top20 hit rate": float(ty.iloc[top].mean())}
    perm = permutation_importance(models["随机森林"], tx, ty, scoring="average_precision", n_repeats=8, random_state=42)
    return {
        "splits": [{"start": str(s.cohort.min()), "end": str(s.cohort.max()), "n": len(s), "positive": float(s.target.mean())}
                   for s in (train, val, test)],
        "scores": scores, "best": study.best_params, "val_ap": study.best_value,
        "trials": [{"params": t.params, "ap": t.value} for t in study.trials],
        "importance": dict(zip(FEATURES, map(float, perm.importances_mean))),
        "logit_coef": dict(zip(FEATURES, map(float, models["逻辑回归"].steps[-1][1].coef_[0]))),
        "late_d0_events": int(query(conn, """SELECT COUNT(*) AS n FROM dwd_events e JOIN ods_players p USING(player_id)
             WHERE e.biz_date=p.cohort AND e.kind IN ('session','tutorial','story','crash')
             AND e.received_utc>=TIMESTAMPADD(HOUR,16,p.cohort)""").n.iloc[0]),
    }


def summaries(conn):
    daily = query(conn, "SELECT * FROM ads_daily ORDER BY biz_date")
    cohorts = query(conn, "SELECT * FROM ads_cohort ORDER BY cohort,platform")
    phases = {}
    for platform in ["Android", "iOS"]:
        for phase, indices in {"上线前": (28, 42), "上线后": (42, 56)}.items():
            a, b = (ORIGIN + timedelta(days=n) for n in indices)
            cohort = cohorts.loc[(cohorts.platform == platform) & cohorts.cohort.ge(a) & cohorts.cohort.lt(b)]
            n = int(cohort.players.sum())
            signal = query(conn, f"""SELECT
              COUNT(DISTINCT CASE WHEN e.kind='tutorial' THEN p.player_id END) AS tutorial,
              COUNT(DISTINCT CASE WHEN e.kind='crash' THEN p.player_id END) AS crash
              FROM ods_players p LEFT JOIN dwd_events e ON e.player_id=p.player_id AND e.biz_date=p.cohort
              WHERE p.platform='{platform}' AND p.cohort>='{a}' AND p.cohort<'{b}'""").iloc[0]
            phases[f"{platform} {phase}"] = dict(n=n, d1=float(cohort.d1.sum()/n), d7=float(cohort.d7.sum()/n),
                                                tutorial=float(signal.tutorial/n), crash=float(signal.crash/n))
    weeks = {}
    for name, batch in {"上线前14天": daily.iloc[28:42], "上线后14天": daily.iloc[42:56]}.items():
        gross, refund, active = map(int, [batch.gross_cents.sum(), batch.refund_cents.sum(), batch.dau.sum()])
        weeks[name] = dict(dau=active/len(batch), gross=gross/100, refund=refund/100, net=(gross-refund)/100,
                           arpu=(gross-refund)/(100*active), pay_rate=float(batch.payers.sum()/active),
                           refund_rate=refund/gross)
    return daily, phases, weeks


def table(headers, rows):
    body = "".join("<tr>"+"".join(f"<td>{escape(str(v))}</td>" for v in row)+"</tr>" for row in rows)
    return "<table><thead><tr>"+"".join(f"<th>{h}</th>" for h in headers)+"</tr></thead><tbody>"+body+"</tbody></table>"


def chart(values, title, format_value):
    # Inline CSS bars keep the report fully usable offline.
    high = max(values)
    bars = "".join(f'<i style="height:{v/high*100:.2f}%" title="{ORIGIN+timedelta(days=i)} · {format_value(v)}"></i>'
                   for i, v in enumerate(values))
    return f'<figure><figcaption>{title} · 峰值 {format_value(high)}</figcaption><div class="bars">{bars}</div><small>01-01 → 03-25 · 金色竖线为 02-12 版本上线</small></figure>'


def report(meta, daily, groups, weeks, result):
    def pct(x):
        return f"{x:.1%}"

    cohort_table = table(["平台与阶段","人数","D1 留存","D7 留存","首日教程完成","首日崩溃"],
                         [(key,v["n"],*(pct(v[x]) for x in ("d1","d7","tutorial","crash"))) for key,v in groups.items()])
    kpi_table = table(["日期窗口","日均 DAU","净流水（元）","净 ARPU（元）","付费人日率","退款金额／毛流水"],
                      [(key,f'{v["dau"]:,.1f}',f'{v["net"]:,.2f}',f'{v["arpu"]:.2f}',pct(v["pay_rate"]),
                        pct(v["refund_rate"])) for key,v in weeks.items()])
    quality = table(["原始问题","受影响行数","清洗处理"],
                    [(REASONS[k],v,"隔离至 DWD 拒收表，保留拒收原因") for k,v in meta["rejects"].items()]
                    + [("UTC 与北京时间自然日不同",meta["cross_day"],"按事件 UTC +8 小时归业务日，数字含拒收行"),
                       ("按接收批次相邻倒序",meta["adjacent_inversions"],"保留原始到达顺序，按事件时间归日"),
                       ("延迟至少 3 小时",meta["delayed_clean"],"全量复盘保留，模型按接收时间截断")])
    model_table = table(["模型","AP ↑","ROC AUC ↑","Brier ↓","最高风险 20% 人群实际未回访率"],
                        [(k,*(f"{value:.3f}" for value in scores.values())) for k,scores in result["scores"].items()])
    split_table = table(["样本","注册起日","注册止日","人数","D7 未回访率"],
                        [(name,s["start"],s["end"],s["n"],pct(s["positive"]))
                         for name,s in zip(["训练","调参验证","留出测试"],result["splits"])])
    features = table(["特征","计算","置换后 AP 平均下降","标准化逻辑回归系数"],
                     [(k, label, f'{result["importance"][k]:.4f}', f'{result["logit_coef"][k]:+.3f}')
                      for k,label in zip(FEATURES,["合规会话分钟求和","是否完成教程","是否触发剧情",
                                                  "是否记录崩溃","注册时是否 Android"])])
    android = (groups["Android 上线后"]["d7"]-groups["Android 上线前"]["d7"])*100
    ios = (groups["iOS 上线后"]["d7"]-groups["iOS 上线前"]["d7"])*100
    p, q = weeks.values()
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>内容向 RPG · 版本运营复盘</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;background:#eef3f7;color:#172c3d;font:16px/1.65 "Microsoft YaHei",sans-serif}}main{{max-width:1110px;margin:auto;padding:36px 18px}}header,section{{background:white;border-radius:12px;padding:24px;margin:0 0 16px}}header{{background:#19344c;color:white}}h1,h2{{margin:0 0 12px}}p{{margin:10px 0}}table{{width:100%;border-collapse:collapse;font-size:14px}}td,th{{text-align:left;border-bottom:1px solid #dce5ec;padding:8px}}th{{background:#e9f1f7}}figure{{margin:24px 0}}small{{color:#52677b}}.bars{{display:flex;gap:2px;align-items:end;height:105px;border-bottom:1px solid #52718a;margin:8px 0}}.bars i{{flex:1;background:#347b9c}}.bars i:nth-child(43){{background:#b77900}}.bars i:hover{{background:#19344c}}code{{color:#235575}}
</style><main><header><h1>内容向 RPG · 版本运营复盘</h1><p>2026-01-01 至 03-25 · 北京时间 · 固定种子合成数据 · 02-12 上线</p></header>
<section><h2>Android 上线后留存走弱</h2><p>上线后 14 天日均 DAU 较前 14 天变化 {(q['dau']/p['dau']-1):+.1%}，净 ARPU 变化 {(q['arpu']/p['arpu']-1):+.1%}。同期 Android 新客 D7 留存变化 {android:+.1f} 个百分点，iOS 变化 {ios:+.1f} 个百分点，两组变化差 {android-ios:+.1f} 个百分点。</p>
{kpi_table}{chart(list(daily.dau),'日活跃人数（DAU）',lambda v:f'{v:,}')}{chart([float(x) for x in daily.arpu],'每活跃用户净流水（元）',lambda v:f'{v:.2f}')}</section>
<section><h2>从总盘下钻到首日体验</h2>{cohort_table}<p>上线前为 01-29 至 02-11，上线后为 02-12 至 02-25。按新客人数加权，D1/D7 要求在注册后自然第 1/7 天发生有效会话。Android 的首日崩溃上升、教程完成走弱与 D7 回访下降同时出现。模拟器同时下调 Android 回访与购买概率并提高退款概率，因此平台差异只能验证诊断流程，无法估计崩溃对留存的因果效应。真实运营还需核对版本曝光、渠道结构及周内效应。</p><p>净流水按购买发生日计入毛流水，退款发生日扣减。这是实收流水口径。窗口净 ARPU 用窗口净流水除以活跃人日，付费人日率用购买人日除以活跃人日。</p></section>
<section><h2>原始数据如何进入报表</h2><p><code>ODS 玩家与乱序事件 → DWD 有效事件／拒收行 → DWS 玩家日 → ADS 每日总盘与注册队列 → 本页</code></p><p>ODS 收到 {meta['counts']['ods_events']:,} 条事件。DWD 保留 {meta['counts']['dwd_events']:,} 条，隔离 {meta['counts']['dwd_rejects']:,} 条。事件守恒、净流水和活跃人日通过独立聚合核对。退款必须关联同一玩家、金额与有效原单，且在原单时间之后。</p>{quality}</section>
<section><h2>注册当天能否识别 D7 未回访玩家</h2><p>在注册日结束时打分。只使用注册日内发生且在截止前收到的事件。剔除 {result['late_d0_events']:,} 条全期首日迟到事件。按注册日切分，每组之间留出七天以等候标签成熟。调参在验证集进行，训练和验证合并重训后才评估测试集。</p>{split_table}{model_table}<p>AP 衡量风险排序，随机排序的期望接近测试集未回访率。Brier 衡量概率误差，越小越好。Top20 为固定覆盖预算下的回溯结果。随机森林用 Optuna TPE 搜索 16 轮，验证 AP 为 {result['val_ap']:.3f}。</p>{features}<p>置换 AP 反映特征对测试期排序的贡献，相关特征可能互相替代。逻辑回归正系数表示其余特征固定时未回访风险上升。平台特征可能学习到本次版本冲击，跨版本使用前需要重新验证。模拟结论不应用于真实玩家投放。</p></section></main></html>"""


def run_analysis(conn, meta, output):
    output.mkdir(exist_ok=True)
    daily, groups, weeks = summaries(conn)
    result = model(conn)
    quality = {k: v for k,v in meta.items() if k not in {"server", "datadir", "account"}}
    aggregate = {"quality": quality, "cohorts": groups, "periods": weeks, "model": result}
    (output / "results.json").write_text(json.dumps(aggregate, ensure_ascii=False, indent=2), encoding="utf-8")
    (output / "业务复盘.html").write_text(report(meta, daily, groups, weeks, result), encoding="utf-8")
    print(json.dumps({"periods": weeks, "scores": result["scores"]}, ensure_ascii=False), flush=True)
