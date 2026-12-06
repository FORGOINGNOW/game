# RPG 数据底座 v2

规范依据为本机 Downloads/rpg.md。默认运行 `python pipeline.py`，使用 `--verify-only` 可在只读事务中校验并重发聚合产物。入口读取既有 RPG_DB_USER、RPG_DB_HOST、RPG_DB_PORT 配置并无回显询问密码。独立 MySQL 库为 `codex_content_rpg_v2`。旧的 84 天分析入口可以加 `--legacy` 执行。

## 数据模型与运行

- `rpg_mock.py` 固定种子生成 84 天原始业务事实。两个 42 天版本，每期拆为两个 21 天半期。首抽走常驻池，限定池另设首三日集中参与。从 1 开始编号时，下半卡池首日是第 22 天，采用规范中的公式。硬保底在 90 抽触发，软保底概率上限为 100%。
- `rpg_schema.py` 创建星型模型。MySQL 使用本地时间 DATETIME(6) 和原生 DATE，DWD 与 DWS 按 dt 作逐日范围分区。MySQL 分区唯一键必须含 dt，发布门另外验证事件主键跨日期全局唯一。维表关联由发布门校验。
- `rpg_pipeline.py` 先保存 UTC ODS 明细、接收时间和脏数据，再用 MySQL 窗口函数按最早接收去重，按 UTC+8 归日，修复会话并隔离内部账户、异常登录频次及异常副本通关。
- `sql/rpg_rollups.sql` 从清洗后的事实计算包含非活跃日的用户快照、角色获取后逐日快照及 ADS。素材账务使用 ref_id 关联订单、兑换批次和单抽。上阵检查用前一日角色快照，初始赠送角色为例外。
- `rpg_quality.py` 在提交数据前校验规范的六项硬门槛。快照对账固定种子抽 1,000 名活跃用户，检查所抽用户全部日期的免费原石余额。另核对首充、付费分层、充值入账、兑换与扣券、十连完整性和上阵资格。只在门槛通过后发布。
- `summary/v2` 输出聚合 JSON 与离线 HTML。统计参考区间与数据完整性分开解释，长周期数值取决于观察成熟度。当前默认样本生成十连与成功订单；单抽、失败与退款状态仅保留字段口径，实付口径只采用 SUCCESS。免费原石奖励按配置的抽卡预算发放，用于校准产销比，不能用于预测真实货币供给。

```powershell
$env:RPG_DB_USER = Read-Host 'MySQL 用户'
& .\.venv\Scripts\python.exe pipeline.py
& .\.venv\Scripts\python.exe -m pytest -q
```

## 经营分析与模型复盘

默认全量管道在质量校验后从同一份仓库快照计算经营分析。已有仓库时，使用 `python pipeline.py --analysis-only` 在只读事务中独立复现。产物为 `summary/v2/RPG经营与模型复盘.html` 与 `rpg_v2_business.json`。

计算包括版本阶段拆解、同池类型抽卡等待时间的右删失分析、首周与双周内容消耗、成熟获客队列和正式的 D7 未回访时间留出验证。模型采用常数基线、标准化逻辑回归和验证集搜索叶节点数的直方图梯度提升树。首日特征按业务日期截断，真实部署还需按入库时间回放。

生成离线 BI 看板时，先完成分析，再运行 python build_rpg_dashboard.py。看板内嵌两份已校验的聚合结果，支持版本切换，输出位于 summary/v2/RPG经营分析看板.html。
