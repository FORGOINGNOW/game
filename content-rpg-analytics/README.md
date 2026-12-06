# 内容向 RPG 的版本运营分析

按 `rpg.md` 重建的 v2 是默认入口，详见 [RPG 数据底座 v2](rpg_v2.md)。本 README 其余内容对应历史版本，需执行 `python pipeline.py --legacy`。

对应本机分类资料 `code_artifact.md` 第一节中的「二次元与内容向 RPG」。案例为自主设计的虚构手游，使用固定种子 42。2026-02-12 注入 Android 首日崩溃与教程受损、回访下降、购买转化下滑及退款上升。2026-01-01 至 03-25 每天生成 120 名新玩家。

## 本机运行

在 PowerShell 打开项目目录，建议使用 Python 3.11 或更新版本。

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
$env:RPG_DB_USER = Read-Host 'MySQL 用户'
& .\.venv\Scripts\python.exe pipeline.py --check
& .\.venv\Scripts\python.exe pipeline.py --legacy
& .\.venv\Scripts\python.exe -m pytest -q
```

默认连接 127.0.0.1:3306，密码在终端输入且不回显。也可由密钥管理器为进程提供 RPG_DB_PASSWORD。示例变量见 `.env.example`。数据库账号需要对 `codex_content_rpg_lab` 的建库、建表、读写权限。刷新会在事务内替换该项目七张表的合成数据，并用 MySQL 命名锁防止并发写入。数据库事务成功后生成分析产物，若 Python 分析阶段出错，可重新执行整条管道。

`summary/results.json` 保存该次聚合检查、队列、指标及模型试验。浏览器打开 `summary/业务复盘.html` 即可离线阅读。Excel 指标手册为同次运行的口径与参数快照。若需刷新 Excel，用打包了 @oai/artifact-tool 的 Node.js，并设 `RPG_NODE_PACKAGES` 指向其 node_modules，然后运行 `node workbook.mjs`。

## 数据流和验证

`pipeline.py` 生成 ODS 后由 `sql/transform.sql` 清洗、隔离不可用行、聚合至 ADS。`analysis.py` 从 MySQL 读取 ADS 与严格截至首日末的事件，完成版本前后比较和 D7 未回访分类。见 [数据字典](数据字典.md) 和 [业务复盘](summary/业务复盘.html)。

运行时核对 ODS 行守恒、拒收原因、注册人数、日期覆盖、净额与活跃人日，并验证特征接收时间、样本唯一性和训练／验证／测试隔离。test_pipeline.py 中的用例验证随机种子、坏数据覆盖及时间切分边界。版本差分为描述性比较，可用于演练查数和归因排查。

项目 Git 仅纳入代码、文档、配置示例和聚合交付物。行级合成数据保存在本机 MySQL。


## 扩展运营场景

完整管道使用同一批仓库数据自动生成扩展场景。已有数据库时可单独运行 `python scenarios.py`，仅查询仓库并刷新 `summary/scenarios.json` 与 HTML，不重建数据。入口见 [运营场景扩展](summary/运营场景扩展.html)。

SQL 血缘与口径集中在 `sql/scenarios.sql` 和 `scenarios.py`。该扩展包括日级上线巡检、周级玩家构成和回流、版本队列下的渠道及剧情触达、完整月的收入拆解与集中度、订单退款与复购。季度和年度仅提供所需数据和计算口径。
