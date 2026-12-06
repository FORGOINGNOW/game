"""Operational scenario pack using existing RPG warehouse data."""
import argparse
from datetime import date, timedelta
import getpass
from html import escape
import json
from math import ceil
import os
from pathlib import Path

import pandas as pd
import pymysql

ROOT = Path(__file__).resolve().parent
RELEASE = date(2026, 2, 12)
END = date(2026, 3, 25)
PERIODS = [("上线前", date(2026, 1, 22), date(2026, 2, 4)),
           ("上线后", RELEASE, date(2026, 2, 25))]
TENURE = {"new":"注册当天","d1_7":"注册第 1–7 天","d8_plus":"注册满 8 天"}
CHANNEL = {"organic":"自然","creator":"创作者","paid":"买量"}


def read_sql(conn):
    frames = []
    with conn.cursor() as cur:
        for statement in (ROOT/"sql/scenarios.sql").read_text(encoding="utf8").split(";"):
            if statement.strip():
                cur.execute(statement)
                frames.append(pd.DataFrame(cur.fetchall(), columns=[s[0] for s in cur.description]))
    return frames


def daily_diagnosis(daily):
    baseline_days = [RELEASE-timedelta(days=n*7) for n in range(1,5)]
    baseline = daily[daily.biz_date.isin(baseline_days)]
    current = daily[daily.biz_date.eq(RELEASE)]
    changes = []
    for platform in ("Android","iOS"):
        for tenure,label in TENURE.items():
            b = baseline[baseline.platform.eq(platform)&baseline.tenure.eq(tenure)]
            c = current[current.platform.eq(platform)&current.tenure.eq(tenure)]
            reference = float(b.active.sum())/len(baseline_days)
            actual = int(c.active.sum())
            changes.append([platform,label,reference,actual,actual-reference])
    with_baseline = []
    by_day = daily.groupby("biz_date",sort=True).active.sum()
    for day in sorted(baseline_days+[RELEASE]):
        with_baseline.append([day.isoformat(),int(by_day.loc[day])])
    assert sum(r[3] for r in changes)==int(by_day.loc[RELEASE])
    return {"baseline_days":[str(x) for x in sorted(baseline_days)],"release":str(RELEASE),
            "rows":changes,"daily_series":with_baseline}


def week_status(first_day, cohort, previous):
    if first_day==cohort:
        return "新客"
    if pd.isna(previous):
        return "首次有效活跃晚于注册"
    if (first_day-previous).days>=15:
        return "沉默 14 天后回流"
    return "持续活跃"


def weekly_activity(active, registrations):
    a=active.sort_values(["player_id","biz_date"]).copy()
    a["prev"]=a.groupby("player_id").biz_date.shift()
    a["monday"]=a.biz_date.map(lambda d:d-timedelta(days=d.weekday()))
    a=a.drop_duplicates(["player_id","monday"],keep="first").merge(registrations[["player_id","cohort"]],on="player_id",validate="many_to_one")
    a=a.loc[a.monday.ge(date(2026,1,19))&a.monday.map(lambda t:t+timedelta(days=6)<=END)].copy()
    a["type"]=[week_status(d,c,p) for d,c,p in zip(a.biz_date,a.cohort,a.prev)]
    weeks=[]
    for monday,group in a.groupby("monday",sort=True):
        counts={k:int(v) for k,v in group.type.value_counts().items()}
        weeks.append({"monday":str(monday),"wau":len(group),"status":counts,
                      "reactivated_share":counts.get("沉默 14 天后回流",0)/len(group)})
    assert all(w["wau"]==sum(w["status"].values()) for w in weeks)
    return weeks


def cohorts(registrations):
    by_channel=[]
    by_story=[]
    for name,start,end in PERIODS:
        sample=registrations.loc[registrations.cohort.between(start,end)]
        assert sample.d7.notna().all() and sample.d14.notna().all()
        for (platform,channel),g in sample.groupby(["platform","channel"],sort=True):
            by_channel.append({"period":name,"platform":platform,"channel":channel,"n":len(g),
                               "tutorial":float(g.tutorial.mean()),"story":float(g.story.mean()),
                               "d7":float(g.d7.mean()),"d14":float(g.d14.mean())})
        for (platform,story),g in sample.groupby(["platform","story"],sort=True):
            by_story.append({"period":name,"platform":platform,"story":bool(story),"n":len(g),
                             "tutorial":float(g.tutorial.mean()),"d7":float(g.d7.mean()),
                             "d14":float(g.d14.mean())})
    return {"windows":[[name,str(start),str(end)] for name,start,end in PERIODS],
            "by_channel":by_channel,"by_story":by_story}


def monetization(ledger, refunds):
    months=[]
    previous_payers=None
    for month,g in ledger.groupby("month",sort=True):
        pay=g.loc[g.gross.gt(0)].sort_values(["gross","player_id"],ascending=[False,True])
        assert set(pay.player_id).issubset(set(g.loc[g.active.eq(1),"player_id"]))
        payers=set(pay.player_id)
        mau=int(g.active.sum())
        gross=int(g.gross.sum())
        refund=int(g.refunds.sum())
        take=ceil(len(pay)*.10)
        orders=refunds.loc[refunds.month.eq(month)].iloc[0]
        months.append({"month":month,"mau":mau,"payers":len(payers),"conversion":len(payers)/mau,
                       "gross":gross/100,"cash_refund":refund/100,"net":(gross-refund)/100,
                       "gross_arppu":gross/(100*len(payers)),"net_arpu":(gross-refund)/(100*mau),
                       "top_10_share":int(pay.head(take).gross.sum())/gross,"orders":int(orders.orders),
                       "refund_7d":int(orders.refunded)/int(orders.orders),
                       "payer_repeat":None if previous_payers is None else len(payers&previous_payers)/len(previous_payers)})
        previous_payers=payers
    for m in months:
        assert abs(m["conversion"]*m["gross_arppu"]-m["cash_refund"]/m["mau"]-m["net_arpu"])<1e-9
    return months


def grid(headers,rows):
    def row(values,tag):
        return "<tr>"+"".join(f"<{tag}>{escape(str(x))}</{tag}>" for x in values)+"</tr>"
    return "<div class='table'><table><thead>"+row(headers,"th")+"</thead><tbody>"+"".join(row(x,"td") for x in rows)+"</tbody></table></div>"


def html_report(r):
    pct=lambda v:f"{v:.1%}"
    day=r["daily"]
    daily=grid(["平台","玩家阶段","同星期基线 DAU","上线日 DAU","差额"],
               [[p,l,f"{b:.1f}",c,f"{d:+.1f}"] for p,l,b,c,d in day["rows"]])
    comparable=grid(["日期（周四）","DAU"],day["daily_series"])
    weekly=r["weeks"]
    weekly_table=grid(["周起日","WAU","新客","持续活跃","沉默 14 天后回流","晚于注册首次有效活跃"],
                      [[w["monday"],w["wau"],*(w["status"].get(k,0) for k in
                       ("新客","持续活跃","沉默 14 天后回流","首次有效活跃晚于注册"))] for w in weekly])
    high=max(w["wau"] for w in weekly)
    bars="".join(f'<i title="{w["monday"]}／{w["wau"]:,} 人" style="height:{100*w["wau"]/high:.1f}%"></i>' for w in weekly)
    c=r["cohorts"]
    channel=grid(["队列","平台","来源","新客数","教程完成","剧情触达","D7","D14"],
                 [(g["period"],g["platform"],CHANNEL[g["channel"]],g["n"],
                   *(pct(g[k]) for k in ("tutorial","story","d7","d14"))) for g in c["by_channel"]])
    story=grid(["队列","平台","首日触发剧情","新客数","教程完成","D7","D14"],
               [(g["period"],g["platform"],"是" if g["story"] else "否",g["n"],
                 *(pct(g[k]) for k in ("tutorial","d7","d14"))) for g in c["by_story"]])
    m=r["months"]
    money=grid(["自然月","MAU","付费人数","付费率","毛 ARPPU（元）","净 ARPU（元）","净流水（元）","头部 10% 付费贡献"],
               [(g["month"],f'{g["mau"]:,}',f'{g["payers"]:,}',pct(g["conversion"]),f'{g["gross_arppu"]:.2f}',
                 f'{g["net_arpu"]:.2f}',f'{g["net"]:,.2f}',pct(g["top_10_share"])) for g in m])
    refund=grid(["购买月","订单数","7 天内订单退款率","当月实际退款额（元）","上月付费者本月复购率"],
                [(g["month"],g["orders"],pct(g["refund_7d"]),f'{g["cash_refund"]:,.2f}',
                  "无完整前月" if g["payer_repeat"] is None else pct(g["payer_repeat"])) for g in m])
    large=min(day["rows"],key=lambda row:row[4])
    baseline=sum(x[2] for x in day["rows"])
    total=sum(x[3] for x in day["rows"])
    recent=day["daily_series"][-2][1]
    month_a,month_b=m
    low=[x for x in c["by_story"] if x["platform"]=="Android" and x["period"]=="上线后"]
    l0,l1=sorted(low,key=lambda g:g["story"])
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>内容向 RPG｜运营分析场景</title><style>
body{{font:16px/1.65 "Microsoft YaHei",sans-serif;background:#edf3f7;color:#193044;margin:0}}main{{max-width:1100px;margin:auto;padding:34px 16px}}header,section{{padding:23px;background:white;border-radius:11px;margin-bottom:16px}}header{{background:#19344c;color:white}}a{{color:inherit}}h1,h2,h3{{margin:0 0 10px}}.table{{overflow-x:auto;margin:12px 0}}table{{width:100%;border-collapse:collapse;font-size:14px}}th,td{{text-align:left;border-bottom:1px solid #dce5ec;padding:8px}}th{{background:#e9f1f7}}.bars{{height:110px;display:flex;align-items:end;gap:5px;border-bottom:1px solid #52718a}}.bars i{{flex:1;background:#347b9c}}small{{color:#455e74}}
</style><main><header><h1>内容向 RPG｜运营分析场景</h1><p>北京时间 · 2026-01-01 至 03-25 · 同一批模拟数据 · <a href="业务复盘.html">原版本复盘与模型</a></p></header>
<section><h2>日级｜上线巡检与异常排查</h2><p>上线日 02-12 和此前四个周四比较，控制星期结构差异，基线仍可能受产品成长趋势影响。总 DAU 为 {total:,}，四周均值为 {baseline:,.1f}，上周同日为 {recent:,}。两个基准给出的方向不同。分组最大负贡献来自 {large[0]}「{large[1]}」，比同星期基线少 {-large[4]:.1f} 人。先核对当日数据是否接收完整，再由客户端排查该平台；市场团队用注册当天组判断是否存在新客规模变化。这里用最终回补数据回看，实时告警需另设迟到数据水位。</p>{comparable}{daily}</section>
<section><h2>周级｜活跃盘的来源与回流</h2><p>按周一至周日统计去重 WAU，每位玩家按周内首次有效活跃归入一个状态。连续 14 个自然日没有有效会话后再活跃才算回流；只展示有至少 14 天回看历史的完整周。回流人数也会随有足够历史的玩家池扩大而增长。评估活动召回增量需要触达记录、符合条件的沉默人群分母及实验对照。</p>
<div class="bars" role="img" aria-label="逐周活跃玩家，峰值 {high} 人">{bars}</div><small>01-19 周至 03-16 周，每柱为去重 WAU</small>{weekly_table}</section>
<section><h2>版本周期｜获客质量与首日内容体验</h2><p>按平台和来源给出新客数、教程与剧情触达、D7 与 D14，能区分来源结构变化和同一来源留存变化。由于 D14 会跨版本，完全避开上线日的指标需要单独选更早的上线前队列。</p><p>上线前注册窗口 01-22 至 02-04，D7 在 02-12 前成熟。上线后窗口 02-12 至 02-25。两窗口的 D14 均已成熟，部分上线前玩家的 D14 已进入新版本。获客成本、归因规则和新客收入缺少可用数据，无法比较渠道 ROI。</p>{channel}
<h3>剧情触达分组</h3><p>上线后 Android 有首日剧情事件的新客，D7 为 {pct(l1["d7"])}；无剧情事件组为 {pct(l0["d7"])}。组间差异可能反映玩家参与意愿。教程和剧情仅按当日是否发生统计，现有生成器未维护顺序，也没有章节、任务、版本曝光和内容耗尽记录。要判断卡点或内容消费速度，需要补相应埋点。</p>{story}</section>
<section><h2>月级｜收入拆解、付费集中与退款</h2><p>净 ARPU = 当月付费率 × 毛 ARPPU − 实际退款金额 ÷ MAU。月活按玩家去重。头部贡献按当月购买额排序取前 10% 付费者。3 月数据只到 25 日，以下仅比较 1 月、2 月完整自然月。两月版本暴露和玩家年龄结构不同。净流水由 {month_a["net"]:,.0f} 元升至 {month_b["net"]:,.0f} 元，净 ARPU 由 {month_a["net_arpu"]:.2f} 元降至 {month_b["net_arpu"]:.2f} 元，月付费率由 {pct(month_a["conversion"])} 降至 {pct(month_b["conversion"])}。这组数据的收入增长伴随着活跃盘扩张，人均效率走弱。</p>{money}<p>财务看退款发生月，商品运营看购买队列的固定 7 天退款率。月复购比较上月付费玩家下月是否再次购买。现有订单缺少 SKU、卡池、退款原因和实付折扣，无法定位具体商品或区分体验问题与价格问题。</p>{refund}</section>
<section><h2>季度与年度｜内容产能和长线价值</h2><p>季度应比较多版本的内容消耗周期、版本回流和成熟队列 D30／D90 价值，用于排版本节奏。年度应看大版本节点、节假日、季节性、付费群迁移和渠道 LTV/CAC，用于内容预算与投放规划。本案例没有完整季度或年度，也没有版本曝光、成本和活动排期数据，因此仅交付分析口径。年度同比至少需要上年同期；D90 需要队列满 90 天。</p></section>
</main></html>"""


def run_scenarios(conn, output=ROOT/"summary"):
    daily,active,registrations,ledger,refunds=read_sql(conn)
    assert registrations.player_id.is_unique
    with conn.cursor() as cur:
        cur.execute("SELECT biz_date,dau FROM ads_daily ORDER BY biz_date")
        assert dict(cur.fetchall()) == daily.groupby("biz_date").active.sum().map(int).to_dict()
        cur.execute("SELECT DATE_FORMAT(biz_date,'%Y-%m'),SUM(gross_cents),SUM(refund_cents) FROM ads_daily WHERE biz_date<'2026-03-01' GROUP BY 1")
        expected = {month:(int(gross),int(refund)) for month,gross,refund in cur.fetchall()}
        actual = {month:(int(group.gross.sum()),int(group.refunds.sum())) for month,group in ledger.groupby("month")}
        assert actual == expected
    r={"daily":daily_diagnosis(daily),"weeks":weekly_activity(active,registrations),
       "cohorts":cohorts(registrations),"months":monetization(ledger,refunds)}
    (output/"scenarios.json").write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding="utf8")
    (output/"运营场景扩展.html").write_text(html_report(r),encoding="utf8")
    original=output/"业务复盘.html"
    if original.exists():
        html=original.read_text(encoding="utf8")
        if 'href="运营场景扩展.html"' not in html:
            link='<p><a style="color:white" href="运营场景扩展.html">查看日、周、版本与月度运营场景</a></p>'
            original.write_text(html.replace("</header>",link+"</header>",1),encoding="utf8")
    print("RPG scenarios exported:",len(r["weeks"]),"weeks;",len(r["cohorts"]["by_channel"]),"channel slices;",len(r["months"]),"months")
    return r


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user",default=os.getenv("RPG_DB_USER"))
    args=parser.parse_args()
    user=args.user or input("MySQL user: ").strip()
    password=os.getenv("RPG_DB_PASSWORD")
    if password is None:
        password=getpass.getpass("MySQL password: ")
    with pymysql.connect(host=os.getenv("RPG_DB_HOST","127.0.0.1"),
                         port=int(os.getenv("RPG_DB_PORT","3306")),user=user,
                         password=password,database="codex_content_rpg_lab") as conn:
        with conn.cursor() as cur:
            cur.execute("START TRANSACTION READ ONLY")
        run_scenarios(conn)


if __name__=="__main__":
    main()
