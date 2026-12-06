# 内容向 RPG · 经营数据分析

本项目模拟二次元内容向 RPG 的两个 42 天版本，覆盖新手转化、登录、充值、抽卡保底、资源账务、角色养成和高难挑战。使用 MySQL 构建 ODS、DWD、DWS、ADS，并输出经营分析和 D7 未回访模型评估。

## Windows 复现

在本项目目录使用 Python 3.12 和 MySQL 8.0。

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
$env:RPG_DB_USER = Read-Host 'MySQL 用户'
& .\.venv\Scripts\python.exe pipeline.py
& .\.venv\Scripts\python.exe build_rpg_dashboard.py
& .\.venv\Scripts\python.exe -m pytest -q
```

默认连接 127.0.0.1:3306 并提示输入密码。账号需要创建及读写 `codex_content_rpg_v2` 的权限。已有数仓可用 `python pipeline.py --analysis-only` 只读刷新分析，或用 `--verify-only` 刷新验收报告。环境变量见 `.env.example`。

## 交付

- [离线经营看板](summary/v2/RPG经营分析看板.html)
- [经营与模型复盘](summary/v2/RPG经营与模型复盘.html)
- [数据底座验收](summary/v2/RPG数据底座重建.html)
- [数仓与复现说明](rpg_v2.md) · [数据字典](数据字典.md)

仓库包含源码和聚合产物。行级记录存储在 MySQL。
