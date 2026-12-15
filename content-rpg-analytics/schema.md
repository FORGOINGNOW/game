# 字段字典

业务日期采用北京时间。日快照联合主键包含 dt。无帮派或同盟时，相应外键可为空。下表为设计口径，已模拟的取值范围见项目说明和 simulate.py。

#### (1) `dim_user_info`（用户基础属性维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `uid` | `BIGINT` | **PK** | 全局唯一用户 ID（如 `100000001` 起递增） |
| `register_time` | `TIMESTAMP` | NOT NULL | 账号注册时间戳（UTC+8） |
| `register_dt` | `STRING` | NOT NULL | 注册日期分区（`YYYY-MM-DD`） |
| `channel_id` | `STRING` | NOT NULL | 渠道来源（`appstore`, `bilibili`, `taptap`, `official_pc`, `douyin_ad`） |
| `device_tier` | `STRING` | NOT NULL | 设备性能分级（`high`, `mid`, `low`） |
| `first_pay_time` | `TIMESTAMP` | NULLABLE | 历史首次充值时间（未付费用户为 `NULL`） |
| `payer_segment` | `STRING` | NOT NULL | 历史累计付费分层（`non_payer`, `minnow`[1-98], `dolphin`[99-999], `whale`[1000+]） |

#### (2) `dim_gacha_pool`（卡池配置维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `pool_id` | `INT` | **PK** | 卡池唯一 ID（如 `20260101`） |
| `pool_name` | `STRING` | NOT NULL | 卡池名称 |
| `pool_type` | `STRING` | NOT NULL | 卡池类型（`limited_char`限定角色, `limited_weapon`限定武器, `standard`常驻） |
| `up_item_id` | `INT` | **FK** | 当期 5 星 UP 角色或武器 ID |
| `start_time` | `TIMESTAMP` | NOT NULL | 卡池开启时间 |
| `end_time` | `TIMESTAMP` | NOT NULL | 卡池结束时间 |

#### (3) `dim_item_config`（道具与角色配置维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `item_id` | `INT` | **PK** | 物品/货币/角色唯一 ID（`1xx`货币, `2xx`抽卡券, `10xx`角色, `20xx`武器） |
| `item_name` | `STRING` | NOT NULL | 名称（如 `101`:免费原石, `102`:付费结晶, `201`:限定纠缠之缘） |
| `category` | `STRING` | NOT NULL | 分类（`currency`, `gacha_ticket`, `character`, `weapon`, `material`） |
| `rarity` | `INT` | NOT NULL | 稀有度星级（`3`, `4`, `5`，基础货币为 `1`） |

#### (1) `dwd_login_log`（登录登出明细表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `event_id` | `STRING` | **PK** | 全局唯一事件 UUID |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `login_time` | `TIMESTAMP` | NOT NULL | 登录时间 |
| `logout_time` | `TIMESTAMP` | NOT NULL | 登出时间（必须 $\ge$ `login_time`） |
| `session_duration` | `INT` | NOT NULL | 单次在线时长（秒），等于 `logout_time - login_time` |
| `avg_fps` | `FLOAT` | NOT NULL | 客户端平均帧率（`15.0 ~ 60.0`） |
| `dt` | `STRING` | **Partition** | 业务日期（`YYYY-MM-DD`） |

#### (2) `dwd_recharge_order`（充值订单事实表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `order_id` | `STRING` | **PK** | 唯一支付订单号（如 `ORD_20260501_XXXX`） |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `pay_time` | `TIMESTAMP` | NOT NULL | 支付成功时间 |
| `product_type` | `STRING` | NOT NULL | 商品类型（`monthly_card`小月卡, `battle_pass`大月卡, `topup_6`~`topup_648`直充档位） |
| `pay_amount` | `DECIMAL(10,2)` | NOT NULL | 实付金额（RMB，标准档位：`6, 30, 68, 98, 128, 198, 328, 648`） |
| `order_status` | `STRING` | NOT NULL | 订单状态（`SUCCESS`, `REFUNDED`, `FAILED`） |
| `dt` | `STRING` | **Partition** | 支付日期（`YYYY-MM-DD`） |

#### (3) `dwd_gacha_detail`（抽卡祈愿明细表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `gacha_id` | `STRING` | **PK** | 抽卡记录唯一 ID（一次十连拆分为 10 条有序记录） |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `pool_id` | `INT` | **FK** | 关联 `dim_gacha_pool.pool_id` |
| `gacha_time` | `TIMESTAMP` | NOT NULL | 抽卡时间戳 |
| `batch_type` | `INT` | NOT NULL | `1`（单抽）或 `10`（十连） |
| `cost_item_id` | `INT` | **FK** | 消耗抽卡道具 ID（关联 `dim_item_config.item_id`） |
| `pity_count` | `INT` | NOT NULL | 当前距离上次出 5 星的保底水位（`1 ~ 90`，出 5 星后下一抽重置为 `1`） |
| `is_guaranteed` | `TINYINT` | NOT NULL | 当期是否处于大保底状态（`0`否 / `1`是，小保底歪常驻后置为 `1`） |
| `output_item_id` | `INT` | **FK** | 抽出的角色或武器 ID（关联 `dim_item_config.item_id`） |
| `output_rarity` | `INT` | NOT NULL | 产出星级（`3`, `4`, `5`） |
| `dt` | `STRING` | **Partition** | 抽卡日期（`YYYY-MM-DD`） |

#### (4) `dwd_resource_flow`（核心资源产销账务表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `flow_id` | `STRING` | **PK** | 流水唯一 ID |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `event_time` | `TIMESTAMP` | NOT NULL | 变动时间戳 |
| `item_id` | `INT` | **FK** | 货币或体力 ID（`101`免费原石, `102`付费结晶, `103`金币, `104`体力） |
| `change_type` | `STRING` | NOT NULL | 方向（`IN`产出 / `OUT`消耗） |
| `change_amount` | `BIGINT` | NOT NULL | 变动绝对值（必须 $> 0$） |
| `before_balance` | `BIGINT` | NOT NULL | 变动前余额（必须 $\ge 0$） |
| `after_balance` | `BIGINT` | NOT NULL | 变动后余额（必须满足：`IN`时 `before + change`，`OUT`时 `before - change`） |
| `reason_code` | `STRING` | NOT NULL | 业务原因码（`DAILY_QUEST`, `MAIN_STORY`, `EVENT_REWARD`, `GACHA_EXCHANGE`, `RECHARGE_CONVERT`, `DOMAIN_COST`） |
| `dt` | `STRING` | **Partition** | 流水日期（`YYYY-MM-DD`） |

#### (5) `dwd_quest_battle_log`（剧情任务与高难战斗日志表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `log_id` | `STRING` | **PK** | 行为唯一 ID |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `activity_type` | `STRING` | NOT NULL | 类型（`MAIN_QUEST`主线, `SIDE_QUEST`支线, `ABYSS`深渊高难, `DAILY_DOMAIN`日常副本） |
| `stage_id` | `STRING` | NOT NULL | 任务节点 ID 或关卡层数 ID（如 `ABYSS_12_3`） |
| `start_time` | `TIMESTAMP` | NOT NULL | 开始时间 |
| `end_time` | `TIMESTAMP` | NOT NULL | 结束时间 |
| `result_status` | `STRING` | NOT NULL | 状态（`COMPLETE`, `FAIL`, `ABORT`中途退出） |
| `star_earned` | `INT` | NULLABLE | 获得星级（深渊关卡为 `0~3`，非关卡任务为 `NULL`） |
| `retry_count` | `INT` | NOT NULL | 当次挑战重开次数（`0 ~ 50`） |
| `lineup_char_ids` | `STRING` | NULLABLE | 参战角色 ID 列表（JSON数组格式，如 `"[1001,1005,1012,1018]"`） |
| `dt` | `STRING` | **Partition** | 发生日期（`YYYY-MM-DD`） |

#### (1) `dws_user_daily_snapshot`（用户每日资产与状态快照表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `uid` | `BIGINT` | **PK** | 关联 `dim_user_info.uid` |
| `account_level` | `INT` | NOT NULL | 当日结束时账号等级（`1 ~ 60`，单调非递减） |
| `free_gem_balance` | `BIGINT` | NOT NULL | 当日结束时免费原石结余（必须与 `dwd_resource_flow` 末笔余额一致） |
| `paid_gem_balance` | `BIGINT` | NOT NULL | 当日结束时付费结晶结余 |
| `total_recharge_rmb` | `DECIMAL(12,2)` | NOT NULL | 截至当日历史累计充值总额 |
| `daily_online_sec` | `INT` | NOT NULL | 当日累计在线时长（秒） |
| `is_active_today` | `TINYINT` | NOT NULL | 当日是否登录活跃（`1`是 / `0`否） |
| `dt` | `STRING` | **Partition** | 快照日期（`YYYY-MM-DD`） |

#### (2) `dws_user_character_snapshot`（用户角色养成进度快照表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `uid` | `BIGINT` | **PK** | 关联 `dim_user_info.uid` |
| `character_id` | `INT` | **PK / FK** | 关联 `dim_item_config.item_id` |
| `obtain_time` | `TIMESTAMP` | NOT NULL | 首次获得该角色的时间 |
| `char_level` | `INT` | NOT NULL | 当前角色等级（`1 ~ 90`） |
| `ascension_phase` | `INT` | NOT NULL | 突破阶段（`0 ~ 6`） |
| `constellation_lvl` | `INT` | NOT NULL | 命座/星魂等级（`0 ~ 6`，根据 `dwd_gacha_detail` 累计抽出次数计算：`min(6, count - 1)`） |
| `dt` | `STRING` | **Partition** | 快照日期（`YYYY-MM-DD`） |