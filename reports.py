from engine import ROOT, json

profiles = {
    "competitive": (
        "竞技对战",
        "连败之后，多少人次日还会参赛？",
        "四连败及以上组的次日参赛率为 {1[2]}%，其他组为 {0[2]}%。",
        "分母为有有效对局、能观察到次日的玩家日。次日参赛要求至少一场有效对局。",
        "模拟中连败后次日活跃概率乘以 0.65。可随机测试赛后休息提醒，同时观察等待时间和次日参赛。",
        "仅模拟双赛季 5v5 排位，每日最多一局。未覆盖其他竞技子类、举报处置与匹配取消。",
    ),
    "extraction": (
        "搜打撤经济",
        "平均收益能代表典型体验吗？",
        "区域 1 的平均净收益为 {0[3]:,.0f}，中位数为 {0[4]:,.0f}。区域 3 的中位数为 {2[4]:,.0f}。",
        "仅统计 PMC 人次，收益单位为游戏币。净收益扣除带入、消耗及门票。",
        "收益采用右偏分布。先按区域和初始资产分层跟踪低收益玩家的次日回访，再评估补偿方案。",
        "每日最多一局，物资按价值结算。未建逐件库存、复杂异常行为或完整付费商品体系。",
    ),
    "mmorpg": (
        "MMORPG 经济",
        "哪个服务器的材料涨价更快？",
        "首末两周相比，1001 服材料中位价上涨 {0[3]}%，1002 服上涨 {1[3]}%。",
        "首周和末周各取七天。排除单价超过同服同日同品类中位数八倍的订单。",
        "模拟给两个区服设置了不同的价格增长速度。扩展到多种材料后，使用固定篮子区分单品涨价与整体通胀。",
        "样本为两个区服、单一材料、一账号一角色。未模拟跨服合并和资料片回流。",
    ),
    "content": (
        "二次元与内容 RPG",
        "开池前三天，活跃和抽数怎样变化？",
        "每期开池前三天日均活跃 {1[2]:,.0f} 人，日均 {1[3]:,.0f} 抽。其他日期分别为 {0[2]:,.0f} 人和 {0[3]:,.0f} 抽。",
        "两版共四期，每期 21 天。每天先汇总再按阶段取均值，四期开池日一共 12 天。",
        "开池权重已写入模拟。对比各池之前，需拆开继承保底、活动赠送和付费兑换。",
        "限定角色池共享保底，初始角色固定上阵。未模拟武器池、完整装备养成与复杂阵容。",
    ),
    "slg": (
        "SLG 策略",
        "买量渠道在第 90 天回本了吗？",
        "第 90 天，抖音与微信样本的累计回收率分别为 {2[5]}% 和 {3[5]}%。",
        "注册日记作第 1 天。剔除资源号，用各渠道成功充值总额除以对应用户获客成本总额。自然量不纳入。",
        "成本和付费能力由模拟生成。放量前应按注册周复算，并评估头部付费玩家对回收率的影响。",
        "覆盖单赛季双服、固定同盟和资源号。未模拟跨季合服、疆域扩张或训练远期 LTV 模型。",
    ),
    "casual": (
        "休闲与派对",
        "每十关一次的难度变化有多大？",
        "卡点关首试通过率为 {1[2]}%，其他关为 {0[2]}%。卡点关的复活使用率为 {1[3]}%。",
        "分母为官方关卡首次尝试。复活使用按全部首次尝试计，未计入原尝试的通关结果。",
        "难度按关卡序号衰减，每十关设额外难度。可用相邻关配对评估卡点，监控广告退出及次日回访。",
        "单一获客批次含次日邀请用户。未模拟真实投放成本、盲盒库存和完整创作者分成。",
    ),
    "sim": (
        "模拟经营与女性向",
        "主推角色符合偏好时，互动和付费如何变化？",
        "偏好匹配组每活跃日互动 {0[2]:g} 次，付费人日占比 {0[3]}%。其他组分别为 {1[2]:g} 次和 {1[3]}%。",
        "仅纳入有明确主推角色的活动。按用户当日登录去重，付费以当日有成功订单为准。",
        "偏好来自预设，匹配时互动频次放大三倍。可对同一用户跨活动配对，另看新解锁与分享的关系。",
        "四期活动，按活动重置 70 抽保底。未覆盖完整家园生产链、社区二创归因和情绪预测。",
    ),
    "b2p": (
        "买断制单机与动作",
        "低配设备首两小时崩溃与退款有何关联？",
        "崩溃至少两次的 {1[1]} 名玩家中有 {1[2]} 人退款，退款率 {1[3]}%。对照组退款率为 {0[3]}%。",
        "仅取低配设备，按购买后两小时内结束的会话计崩溃次数。净收入按扣除退款和平台分成后的订单金额计。",
        "模拟预设了崩溃与退款的关联。可按驱动版本分组测试兼容性补丁，以崩溃率和退款率共同验收。",
        "仅覆盖一个平台、六章和两周目。未模拟愿望单、完整成就体系和多平台定价。",
    ),
}


def render():
    bundle = []
    links = []
    for idx, (key, profile) in enumerate(profiles.items(), 1):
        p = next(ROOT.glob(key + "*-analytics"))
        data = json.loads((p / "summary/results.json").read_text(encoding="utf8"))
        title, question, template, definition, advice, limit = profile
        metrics = data["metrics"]
        finding = template.format(*next(iter(metrics.values()))[1])
        daily = list(metrics.values())[-1][1]
        total = sum(data["counts"].values())
        db = "codex_" + key + "_v3"
        links.append(
            f"| {idx:02} | [{title}]({p.name}/) | {len(daily)} | {total:,} | {db} |"
        )
        bundle.append(
            dict(
                data,
                title=title,
                question=question,
                finding=finding,
                definition=definition,
                advice=advice,
                limit=limit,
                key=key,
                db=db,
            )
        )
        doc = f"""# {title} · {question}

{finding}

{definition}

{advice}

> 固定种子 {data['seed']}，合成样本 {data['n']:,} 个，{daily[0][0]} 至 {daily[-1][0]}。结果仅描述本次模拟，不能据此推断真实产品的因果效应。

## 覆盖范围

{limit}

## 复现与查数

在仓库根目录执行以下命令。环境和数据策略见[总说明](../README.md)。[模拟逻辑](simulate.py) · [字段字典](schema.md) · [清洗](sql/clean.sql) · [校验](sql/qa.sql) · [指标 SQL](sql/analysis.sql) · [完整聚合](summary/results.json)

~~~powershell
python engine.py {key}
python engine.py {key} --verify
python publish_mysql.py {key}
python reports.py
~~~

本地 MySQL 库为 {db}。以下各表按 SQL 文件顺序编号。率、涨幅和占比以百分数展示，现实货币单位为人民币元。

"""
        for j, (name, (cols, rows)) in enumerate(metrics.items(), 1):
            doc += f"### {name} · ads_{j:02}\n\n"
            if len(rows) > 12:
                doc += "以下展示前 5 行和末 5 行。\n\n"
            doc += "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
            for row in rows if len(rows) <= 12 else rows[:5] + rows[-5:]:
                doc += "| " + " | ".join(map(str, row)) + " |\n"
            doc += "\n"
        doc += (
            "## 质量检查\n\n每张标准表检查非空表、必要字段和联合主键，另做跨表引用与业务检查。\n\n| 检查 | 违规数 |\n|---|---:|\n"
            + "".join(f"| {k} | {v} |\n" for k, v in data["checks"].items())
        )
        (p / "README.md").write_text(doc, encoding="utf8")
    (ROOT / "index.html").write_text(
        (ROOT / "viewer.html.in")
        .read_text(encoding="utf8")
        .replace("DATA_HERE", json.dumps(bundle, ensure_ascii=False)),
        encoding="utf8",
    )
    (ROOT / "README.md").write_text(
        (ROOT / "guide.md.in")
        .read_text(encoding="utf8")
        .replace("PROJECTS", "\n".join(links)),
        encoding="utf8",
    )


if __name__ == "__main__":
    render()
