"""Render validated warehouse aggregates without exporting player-level data."""
from html import escape
import json


def table(keys, records):
    def row(values,tag):
        return "<tr>"+"".join(f"<{tag}>{escape(str(x))}</{tag}>" for x in values)+"</tr>"
    return "<div class='scroll'><table><thead>"+row(keys,"th")+"</thead><tbody>"+"".join(row(record,"td") for record in records)+"</tbody></table></div>"


def publish(result,output):
    output.mkdir(parents=True,exist_ok=True)
    (output/"rpg_v2_results.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    pct=lambda ratio:"—" if ratio is None else f"{ratio:.1%}"
    count=result["counts"]
    funnel={x["stage"]:x["users"] for x in result["funnel"]}
    days=result["daily"]
    n=max(x["dau"] for x in days)
    bars="".join(f'<i title="{x["dt"]} · {x["dau"]:,} DAU" style="height:{x["dau"]/n*100:.1f}%"></i>' for x in days)
    retention=[]
    for day in (1,7,30):
        eligible=[r for r in result["retention"] if r[f"d{day}"] is not None]
        population=sum(r["new_users"] for r in eligible)
        retention.append([f"D{day}",population,pct(sum(r[f"d{day}"] for r in eligible)/population)])
    pools=table(["卡池","成功流水（元）","抽数","前 72h 流水占比","前 72h 抽数占比"],
        [(r["pool_name"],f'{r["gross_rmb"]:,.0f}',r["draws"],pct(r["launch_revenue_share"]),pct(r["launch_draw_share"])) for r in result["pools"]])
    share=sum(d["free_draws"] for d in days)/sum(d["draws"] for d in days)
    five=sum(d["draws"] for d in days)/sum(d["five_stars"] for d in days)
    growth=table(["角色","成熟获取玩家","7 日≥70级"],
        [(r["cid"],r["eligible"],pct(r["upgraded"]/r["eligible"])) for r in result["growth"]])
    abyss=table(["关卡期","参与人数","满星率","末 48h 挑战占比","平均重开"],
        [(r["stage_id"],r["players"],pct(r["full_star_users"]/r["players"]),pct(r["last_48h"]/r["attempts"]),f'{r["mean_retries"]:.1f}') for r in result["abyss"]])
    economy=table(["版本","产出","消耗","产销比"],[(r["version_id"],r["produced"],r["spent"],
        f'{r["produced"]/r["spent"]:.3f}') for r in result["economy"]])
    stages=["INSTALL","CREATE","PROLOGUE","UNLOCK","FIRST_TEN","D1_RETURN"]
    onboarding=table(["阶段","人数","累计转化"],[(k,funnel.get(k,0),pct(funnel.get(k,0)/funnel["INSTALL"])) for k in stages])
    facts=table(["业务明细","ODS 到达行","DWD 清洗后"],[(k[4:],v,count["dwd_"+k[4:]]) for k,v in count.items() if k.startswith("ods_")])
    checks=table(["核验","违规行"],result["qa"].items())
    content=table(["版本内容节点","完成人数","平均注册后天数"],[(r["stage_id"],r["players"],f'{r["mean_account_age"]:.1f}') for r in result["content"]])
    chars=table(["高难期","角色","上阵次数"],[(r["stage_id"],r["character_id"],r["appearances"]) for r in result["abyss_characters"]])
    versions=table(["版本","成功充值流水（元）","平均 DAU","首日 DAU"],[
        (i+1,f'{sum(d["gross_rmb"] for d in block):,.0f}',f'{sum(d["dau"] for d in block)/len(block):.1f}',block[0]["dau"])
        for i,block in enumerate((days[:42],days[42:]))])
    reference=sum(d["dau"] for d in days[28:42])/14
    calibration=[
        ("第二版本首日 DAU 倍数",f'{days[42]["dau"]/reference:.2f}×',"1.6–2.2×；以此前 14 日均值为基准"),
        ("累计抽数／五星数",f"{five:.1f}","约 62.5；含未出金的右截尾抽数"),
        *[(f'{r["pool_name"]}前72小时',f'{pct(r["launch_revenue_share"])} 流水／{pct(r["launch_draw_share"])} 抽数',"限定池各占 60%–75%")
          for r in result["pools"] if r["pool_type"]!="standard"],
        *[(r["payer_segment"],pct(r["users"]/count["dim_user_info"]),
           {"non_payer":"78%–85%","minnow":"10%–15%","dolphin":"3%–5%","whale":"0.5%–1.5%"}[r["payer_segment"]])
          for r in result["segments"]],
    ]
    benchmarks=table(["指标","本轮模拟","规范参考"],calibration)
    commerce=table(["版本","活跃去重人数","付费去重人数","版本付费渗透率"],
        [(m["version_id"],m["active_users"],m["payers"],pct(m["pur"])) for m in result.get("version_pur",[])])
    monthly=table(["完整自然月","付费去重人数","成功流水（元）","毛 ARPPU（元）"],
        [(m["calendar_month"],m["payers"],f'{m["gross_rmb"]:,.2f}',f'{m["arppu"]:.2f}') for m in result.get("monthly_arppu",[])])
    html=f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>内容向 RPG · 数据底座重建</title><style>
body{{margin:0;font:16px/1.6 "Microsoft YaHei",sans-serif;color:#20384d;background:#edf2f7}}main{{max-width:1120px;margin:auto;padding:28px 16px}}header,section{{background:white;border-radius:12px;padding:24px;margin-bottom:16px}}header{{background:#20384d;color:white}}h1,h2,h3{{margin:0 0 10px}}table{{border-collapse:collapse;width:100%;font-size:14px}}td,th{{padding:7px 10px;text-align:left;border-bottom:1px solid #dce6ed}}th{{background:#e6eff5}}.scroll{{overflow:auto;margin:10px 0}}.bars{{height:110px;display:flex;gap:2px;align-items:end}}.bars i{{background:#437e9f;flex:1}}.bars i:nth-child(21n+1){{background:#bc7c26}}code{{color:#245d7c}}
</style><main><header><h1>内容向 RPG · 数据底座重建</h1><p>2026-01-01 至 03-25 · 北京时间 · 2 个 42 天模拟版本</p></header>
<section><h2>版本活跃与商业化</h2><div class="bars" aria-label="84 天日活趋势" role="img">{bars}</div>
<p>柱高为 DAU，金色为卡池半期起日。充值流水使用成功订单金额，包括对应到卡池的直接充值。常驻为配置池，不参加限定卡池脉冲比较。</p>{versions}{pools}{commerce}{monthly}
<p>免费货币抽卡占 {pct(share)}，全体抽数除以五星数为 {five:.1f}。后者包含结束时尚未出五星的保底进度。</p></section>
<section><h2>新手转化和留存</h2>{onboarding}{table(["留存","成熟注册人数","回访率"],retention)}
<p>漏斗按安装用户累计转化，次日回流以已成熟注册队列计算。D1/D7/D30 使用相应自然日有效登录。版本活动、主线、探索和深渊在同一业务时间轴上。</p>{content}</section>
<section><h2>养成、经济与高难</h2>{growth}{economy}{abyss}
<details><summary>展开角色上阵次数</summary>{chars}</details>
<p>角色突破排除未满七天的获取队列。软保底从第 74 抽开始，90 抽硬保底，大小保底按用户与卡池类型延续。账务用金额和流水键核对充值、换券与扣券。</p></section>
<section><h2>模拟分布校准</h2><p>参考区间用于评估模拟逼真度。数据一致性由独立的发布门检查。限定武器池样本量较小，开池占比对少数订单更敏感。</p>{benchmarks}</section><section><h2>数据流及发布校验</h2><p>模拟器 → ODS 到达原始记录 → DWD 去重、北京时间归日、风险隔离与异常会话修复 → DWS 用户日和角色日快照 → ADS 日、卡池、注册队列。</p>
<p>修复 {result["repairs"]} 条会话，隔离 {count["dwd_risk_blacklist"]} 个风险账户。财务与游戏行为联检后才输出此页。</p>{facts}{checks}</section></main></html>"""
    (output/"RPG数据底座重建.html").write_text(html,encoding="utf8")
