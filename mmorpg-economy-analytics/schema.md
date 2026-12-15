# 字段字典

业务日期采用北京时间。日快照联合主键包含 dt。无帮派或同盟时，相应外键可为空。下表为设计口径，已模拟的取值范围见项目说明和 simulate.py。

#### (1) `dim_role_info`（游戏角色基础属性维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `role_id` | `BIGINT` | **PK** | 全局唯一角色 ID（`200000001` 起递增） |
| `uid` | `BIGINT` | **FK** | 所属玩家账号唯一 ID（支持一账号多角色） |
| `server_id` | `INT` | **FK** | 所属服务器编号（如 `1001`, `1002`） |
| `class_id` | `INT` | NOT NULL | 门派/职业编号（如 `1`铁衣/坦克, `2`素问/治疗, `3`神相/远程DPS, `4`碎梦/近战DPS） |
| `role_type` | `STRING` | NOT NULL | 职能定位（`TANK`, `HEALER`, `DPS`） |
| `create_time` | `TIMESTAMP` | NOT NULL | 角色创建时间（UTC+8） |
| `create_dt` | `STRING` | NOT NULL | 创建日期分区（`YYYY-MM-DD`） |
| `channel_id` | `STRING` | NOT NULL | 注册渠道（`official_pc`, `appstore`, `taptap`, `bilibili`, `douyin_ad`） |
| `payer_segment` | `STRING` | NOT NULL | 付费分层（`non_payer`, `monthly_card`月卡/战令, `mid_spender`中氪, `whale`神豪大佬） |

#### (2) `dim_server_config`（服务器与合服配置维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `server_id` | `INT` | **PK** | 服务器唯一 ID |
| `server_name` | `STRING` | NOT NULL | 服务器名称 |
| `open_dt` | `STRING` | NOT NULL | 开服日期（`YYYY-MM-DD`） |
| `merged_to_server_id` | `INT` | NULLABLE | 若已合服，指向目标主服 `server_id`（未合服为 `NULL`） |
| `server_status` | `STRING` | NOT NULL | 状态（`NEW`新服, `ACTIVE`活跃服, `MERGED`已合服） |

#### (3) `dim_guild_info`（帮派/公会信息维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `guild_id` | `BIGINT` | **PK** | 帮派全局唯一 ID |
| `server_id` | `INT` | **FK** | 所属服务器 ID |
| `guild_name` | `STRING` | NOT NULL | 帮派名称 |
| `guild_level` | `INT` | NOT NULL | 帮派建筑等级（`1 ~ 10`） |
| `create_dt` | `STRING` | NOT NULL | 创建日期 |
| `is_top_guild` | `TINYINT` | NOT NULL | 是否本服甲组/头部活跃大帮（`1`是 / `0`否） |

#### (1) `dwd_login_log`（角色登录登出明细表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `event_id` | `STRING` | **PK** | 全局唯一事件 UUID |
| `role_id` | `BIGINT` | **FK** | 关联 `dim_role_info.role_id` |
| `server_id` | `INT` | **FK** | 关联 `dim_server_config.server_id` |
| `login_time` | `TIMESTAMP` | NOT NULL | 登录时间戳 |
| `logout_time` | `TIMESTAMP` | NOT NULL | 登出时间戳（必须 $\ge$ `login_time`） |
| `session_duration` | `INT` | NOT NULL | 单次在线时长（秒） |
| `client_ip_hash` | `STRING` | NOT NULL | 脱敏客户端 IP 哈希（用于识别工作室多开同 IP 集群） |
| `dt` | `STRING` | **Partition** | 业务日期（`YYYY-MM-DD`） |

#### (2) `dwd_currency_flow`（绑定与非绑定货币产销账务表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `flow_id` | `STRING` | **PK** | 流水唯一 ID |
| `role_id` | `BIGINT` | **FK** | 关联 `dim_role_info.role_id` |
| `server_id` | `INT` | **FK** | 关联 `dim_server_config.server_id` |
| `event_time` | `TIMESTAMP` | NOT NULL | 变动时间戳 |
| `currency_type` | `STRING` | NOT NULL | 货币类型（`UNBOUND_GOLD`非绑定流通金/铜钱, `BOUND_GOLD`绑定银两, `PREMIUM_GEM`充值元宝/纹玉） |
| `change_type` | `STRING` | NOT NULL | 方向（`IN`产出 / `OUT`消耗） |
| `change_amount` | `BIGINT` | NOT NULL | 变动绝对值（$> 0$） |
| `before_balance` | `BIGINT` | NOT NULL | 变动前余额（$\ge 0$） |
| `after_balance` | `BIGINT` | NOT NULL | 变动后余额（必须严格满足期初 $\pm$ 变动） |
| `reason_code` | `STRING` | NOT NULL | 原因码（`DAILY_QUEST`日常, `RAID_DROP`副本掉落, `GEAR_ENHANCE`装备打造消耗, `AUCTION_TAX`交易税回收, `RECHARGE`充值） |
| `dt` | `STRING` | **Partition** | 流水日期（`YYYY-MM-DD`） |

#### (3) `dwd_auction_trade_log`（服务器拍卖行/摆摊自由交易明细表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `trade_id` | `STRING` | **PK** | 交易唯一 ID |
| `server_id` | `INT` | **FK** | 所属服务器 ID |
| `seller_role_id` | `BIGINT` | **FK** | 卖方角色 ID |
| `buyer_role_id` | `BIGINT` | **FK** | 买方角色 ID（不可等于 `seller_role_id`） |
| `item_category` | `STRING` | NOT NULL | 交易物品大类（`GEAR_MAT`打造材料, `RARE_SKILL`稀有内功/秘籍, `COSMETIC_BOX`可交易外观礼盒, `GOLD_CONSIGN`官方寄售金币） |
| `quantity` | `INT` | NOT NULL | 交易数量（$\ge 1$） |
| `total_gold_price` | `BIGINT` | NOT NULL | 成交非绑定金币总价 |
| `system_tax_gold` | `BIGINT` | NOT NULL | 系统扣除交易手续费（通常为成交价的 `5% ~ 10%`） |
| `trade_time` | `TIMESTAMP` | NOT NULL | 成交时间戳 |
| `dt` | `STRING` | **Partition** | 交易日期（`YYYY-MM-DD`） |

#### (4) `dwd_dungeon_raid_log`（多人副本与团本挑战日志表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `instance_id` | `STRING` | **PK** | 副本实例唯一 ID（同一次团队副本所有队员共享同一 `instance_id`） |
| `role_id` | `BIGINT` | **PK / FK** | 参战角色 ID |
| `server_id` | `INT` | **FK** | 所属服务器 ID |
| `dungeon_id` | `STRING` | NOT NULL | 副本编号（如 `DAILY_6P_01`日常6人本, `RAID_12P_HEROIC`英雄12人团本） |
| `difficulty` | `STRING` | NOT NULL | 难度（`NORMAL`, `HEROIC`, `MYTHIC`） |
| `start_time` | `TIMESTAMP` | NOT NULL | 开打时间 |
| `end_time` | `TIMESTAMP` | NOT NULL | 结束时间 |
| `is_cleared` | `TINYINT` | NOT NULL | 是否成功通关击杀尾王（`1`通关 / `0`灭团散伙） |
| `wipe_count` | `INT` | NOT NULL | 本次副本累计团灭重开次数（`0 ~ 30`） |
| `dps_or_hps` | `BIGINT` | NOT NULL | 角色本场有效秒伤（DPS）或秒疗（HPS） |
| `auction_dividend_gold` | `BIGINT` | NOT NULL | 通关后团本内部装备竞拍人均分红金币（未通关为 `0`） |
| `dt` | `STRING` | **Partition** | 发生日期（`YYYY-MM-DD`） |

#### (5) `dwd_commerce_order`（充值与商业化订单明细表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `order_id` | `STRING` | **PK** | 唯一支付订单号 |
| `uid` | `BIGINT` | **FK** | 关联账号 ID |
| `role_id` | `BIGINT` | **FK** | 关联发货角色 ID |
| `server_id` | `INT` | **FK** | 所属服务器 ID |
| `pay_time` | `TIMESTAMP` | NOT NULL | 支付时间戳 |
| `product_type` | `STRING` | NOT NULL | 商品类型（`monthly_pass`月卡, `battle_pass`战令, `fashion_outfit`直售时装, `gacha_mount`天赏/祥瑞抽奖, `topup_gem`元宝直充） |
| `pay_amount` | `DECIMAL(10,2)` | NOT NULL | 实付金额（RMB） |
| `order_status` | `STRING` | NOT NULL | 订单状态（`SUCCESS`, `REFUNDED`） |
| `dt` | `STRING` | **Partition** | 支付日期（`YYYY-MM-DD`） |

#### (1) `dws_role_daily_snapshot`（角色每日战力、社交与资产状态快照表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `role_id` | `BIGINT` | **PK** | 关联 `dim_role_info.role_id` |
| `server_id` | `INT` | **FK** | 所属服务器 ID |
| `guild_id` | `BIGINT` | **FK** | 当日结束时所属帮派 ID（无帮派为 `NULL`） |
| `role_level` | `INT` | NOT NULL | 当日结束时角色等级（`1 ~ 80`，单调非递减） |
| `combat_power` | `BIGINT` | NOT NULL | 当日结束时综合战力/装等评分（如 `10000 ~ 250000`） |
| `unbound_gold_balance` | `BIGINT` | NOT NULL | 当日结束时非绑定流通金币结余 |
| `bound_gold_balance` | `BIGINT` | NOT NULL | 当日结束时绑定银两结余 |
| `daily_social_actions` | `INT` | NOT NULL | 当日组队副本、帮派传功、好友聊天等社交互动总次数 |
| `is_bot_suspect` | `TINYINT` | NOT NULL | 工作室打金脚本嫌疑标记（`0`正常 / `1`疑似脚本） |
| `dt` | `STRING` | **Partition** | 快照日期（`YYYY-MM-DD`） |