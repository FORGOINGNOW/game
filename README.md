# 八类游戏经营分析

每类从一个经营问题切入，附模拟代码、字段字典、清洗与校验 SQL、分析结果和适用边界。可直接打开下方项目阅读，或下载仓库后双击 [index.html](index.html) 查看交互看板。看板无需联网。

**全部为合成数据。** 每类默认 1,200 个账号，随机种子 20261215。各类的观察窗口、经济单位和活跃定义不同，不适合直接横向排名。

| 序号 | 项目 | 天数 | 标准表总行数 | MySQL 库 |
|---|---|---:|---:|---|
| 01 | [竞技对战](competitive-moba-analytics/) | 120 | 435,387 | codex_competitive_v3 |
| 02 | [搜打撤经济](extraction-shooter-analytics/) | 60 | 158,968 | codex_extraction_v3 |
| 03 | [MMORPG 经济](mmorpg-economy-analytics/) | 42 | 225,198 | codex_mmorpg_v3 |
| 04 | [二次元与内容 RPG](content-rpg-analytics/) | 84 | 738,435 | codex_content_v3 |
| 05 | [SLG 策略](slg-strategy-analytics/) | 90 | 262,638 | codex_slg_v3 |
| 06 | [休闲与派对](casual-party-analytics/) | 32 | 472,182 | codex_casual_v3 |
| 07 | [模拟经营与女性向](sim-otome-analytics/) | 56 | 227,022 | codex_sim_v3 |
| 08 | [买断制单机与动作](b2p-action-analytics/) | 100 | 150,315 | codex_b2p_v3 |

## 本地复现

使用 Python 3.12，在根目录执行。默认全量运行，也可使用项目目录的首段代号，如 python engine.py competitive。首次从仓库下载后，每个目录已有本轮聚合结果。也可进入任意分类目录执行 python pipeline.py 单独重建该类及更新看板。

~~~powershell
python -m pip install -r requirements.txt
python engine.py
python engine.py --verify
python test_warehouse.py
python reports.py
~~~

将数据写入本机 MySQL 8 时，使用拥有对应项目库权限的用户。默认连接 127.0.0.1 和端口 3306，可设置 GAME_DB_USER 与 GAME_DB_PORT。脚本从 GAME_DB_PASSWORD 或无回显提示读取密码。发布会替换目标库中同名项目表，请使用专库。

~~~powershell
python publish_mysql.py
python verify_mysql.py
~~~

## 数据路径

1. 每个 simulate.py 按业务时间推进，独立生成原始记录和日末状态。schema.md 驱动标准表结构。时间统一为北京时间，日期使用 YYYY-MM-DD。
2. DuckDB 在 local/ 构建可重跑的本地中间库。原始表以 ods_ 开头，包含接收序号。每张事实表注入一条重传，按联合主键保留最早序号，再运行各项目的清洗 SQL。快照与事实分别生成以便核对。
3. 标准表覆盖 DIM、DWD、DWS。全量检查表非空、必填、主键、外键及业务断言。失败时保留上一次通过的数据库。test_warehouse.py 还会对每类注入一个业务错误，确认拦截后回滚，并重算所有指标比对 JSON。
4. 每个 sql/analysis.sql 对应 ads_01 至 ads_05。SQL 使用 DuckDB 方言。MySQL 保存原始、标准、隔离和指标实体表，可直接查表。采用日期索引，未启用物理分区。写入前验证数据，分批装载后核对行数，再用多表重命名切换。
5. Git 仅跟踪源码、字段字典和聚合交付。数据库、行级事件、登录凭据和本地规范原件均不纳入仓库。

## 指标边界

每日活跃按有有效会话的账号去重。买断项目的收入为按下单日归属的开发者净收入，休闲项目包含广告和内购，其余按成功订单流水计算。日活均值按有活跃的日期计算。金额使用人民币元，游戏内货币单独标注。每个项目的 README 记录具体假设和未实现范围。风险规则用于模拟数据清洗，部分规则在默认样本中没有阳性记录。未对真实产品的分布做校准。
