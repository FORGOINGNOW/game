# 字段字典

业务日期采用北京时间。日快照联合主键包含 dt。无帮派或同盟时，相应外键可为空。下表为设计口径，已模拟的取值范围见项目说明和 simulate.py。

#### (1) `dim_user_info`（用户基础属性维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `uid` | `BIGINT` | **PK** | 全局唯一玩家 ID（`100000001` 起递增） |
| `register_time` | `TIMESTAMP` | NOT NULL | 注册时间戳（UTC+8） |
| `register_dt` | `STRING` | NOT NULL | 注册日期分区（`YYYY-MM-DD`） |
| `channel_id` | `STRING` | NOT NULL | 渠道来源（`official_pc`, `wegame`, `appstore`, `bilibili`, `douyin_ad`） |
| `platform` | `STRING` | NOT NULL | 终端平台（`PC`, `iOS`, `Android`） |
| `first_pay_time` | `TIMESTAMP` | NULLABLE | 历史首次充值时间（未付费为 `NULL`） |
| `payer_segment` | `STRING` | NOT NULL | 付费分层（`non_payer`, `safebox_sub`安全箱党, `skin_buyer`外观党, `whale`全刀皮重氪） |

#### (2) `dim_map_config`（地图与战备门槛配置维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `map_id` | `STRING` | **PK** | 地图难度编号（如 `FARM_NORMAL`, `FARM_LOCKDOWN`, `ARMORY_FORBIDDEN`） |
| `map_name` | `STRING` | NOT NULL | 地图名称（如 农场-普通、农场-封锁区、前线要塞-绝密） |
| `difficulty_tier` | `INT` | NOT NULL | 难度等级（`1`普通, `2`封锁/机密, `3`绝密） |
| `min_gear_value` | `BIGINT` | NOT NULL | 战备带入价值最低门槛（如 `0`, `30000`, `120000`） |
| `entry_fee` | `BIGINT` | NOT NULL | 门票入场费（如 `0`, `12000`, `40000`） |
| `max_players` | `INT` | NOT NULL | 单局最大特遣队员（PMC）人数（如 `12`, `16`, `18`） |

#### (3) `dim_item_config`（装备与战利品配置维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `item_id` | `INT` | **PK** | 物品唯一 ID（`1xxx`武器, `2xxx`护甲头盔, `3xxx`子弹, `4xxx`战利品收藏品） |
| `item_name` | `STRING` | NOT NULL | 物品名称 |
| `category` | `STRING` | NOT NULL | 类别（`weapon`, `armor`, `ammo`, `loot_collectible`, `medical`） |
| `rarity_color` | `STRING` | NOT NULL | 品质颜色（`white`, `green`, `blue`, `purple`, `gold`, `red`大金） |
| `base_value` | `BIGINT` | NOT NULL | 系统基准指导价（单位：基础游戏币） |
| `slot_size` | `INT` | NOT NULL | 占用背包/安全箱格子数（`1`, `2`, `4`, `6`, `9`） |

#### (1) `dwd_login_log`（登录与端侧性能流水表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `event_id` | `STRING` | **PK** | 全局唯一事件 UUID |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `login_time` | `TIMESTAMP` | NOT NULL | 登录时间戳 |
| `logout_time` | `TIMESTAMP` | NOT NULL | 登出时间戳（必须 $\ge$ `login_time`） |
| `session_duration` | `INT` | NOT NULL | 单次在线时长（秒） |
| `avg_ping_ms` | `INT` | NOT NULL | 平均网络延迟毫秒数（`10 ~ 250`） |
| `avg_fps` | `FLOAT` | NOT NULL | 客户端平均帧率（`30.0 ~ 240.0`） |
| `dt` | `STRING` | **Partition** | 业务日期（`YYYY-MM-DD`） |

#### (2) `dwd_raid_summary`（战局主表 - 粒度：单局 `raid_id`）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `raid_id` | `STRING` | **PK** | 单局战局全局唯一 ID（如 `RAID_20260501_XXXXXX`） |
| `map_id` | `STRING` | **FK** | 关联 `dim_map_config.map_id` |
| `start_time` | `TIMESTAMP` | NOT NULL | 战局开启时间戳 |
| `end_time` | `TIMESTAMP` | NOT NULL | 战局关闭时间戳 |
| `duration_sec` | `INT` | NOT NULL | 战局总持续时长（秒，通常 `1200 ~ 2400`） |
| `total_pmc_count` | `INT` | NOT NULL | 本局实际匹配进入的真人玩家总数 |
| `total_loot_spawn_value` | `BIGINT` | NOT NULL | 本局地图刷新的战利品理论总价值 |
| `dt` | `STRING` | **Partition** | 战局开启日期（`YYYY-MM-DD`） |

#### (3) `dwd_raid_player_detail`（战局玩家搜打撤明细表 - 粒度：`raid_id + uid`）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `raid_id` | `STRING` | **PK / FK** | 关联 `dwd_raid_summary.raid_id` |
| `uid` | `BIGINT` | **PK / FK** | 关联 `dim_user_info.uid` |
| `squad_id` | `STRING` | NULLABLE | 小队 ID（同局相同 `squad_id` 为组队开黑，单排为 `NULL`） |
| `player_role` | `STRING` | NOT NULL | 入场身份（`PMC`特遣队员 / `SCAV`伪装潜入零成本摸金） |
| `safebox_slots` | `INT` | NOT NULL | 本局携带安全箱格子数（`0`, `2`, `4`, `6`, `9`） |
| `bring_in_value` | `BIGINT` | NOT NULL | 战前带入装备总价值（`SCAV` 模式固定为 `0`） |
| `ammo_cost_value` | `BIGINT` | NOT NULL | 局内射击消耗子弹及消耗品总价值 |
| `search_containers_cnt` | `INT` | NOT NULL | 局内搜索容器次数（保险箱、电脑、衣服、武器箱） |
| `pmc_kills` | `INT` | NOT NULL | 击杀真人特遣队员数量（$\ge 0$） |
| `ai_kills` | `INT` | NOT NULL | 击杀 AI 游荡者/Boss 数量（$\ge 0$） |
| `survival_time_sec` | `INT` | NOT NULL | 个人在局内存活时长（秒，必须 $\le$ `dwd_raid_summary.duration_sec`） |
| `extract_status` | `STRING` | NOT NULL | 结算状态（`EXTRACTED`成功撤离, `KIA`阵亡, `MIA`超时迷失） |
| `extract_point_id` | `STRING` | NULLABLE | 撤离点 ID（仅 `EXTRACTED` 时非空） |
| `bring_out_value` | `BIGINT` | NOT NULL | 带出总价值（成功撤离=背包+身上装备+安全箱；阵亡=仅安全箱内物资价值） |
| `net_profit` | `BIGINT` | NOT NULL | 单局净盈亏（`bring_out_value - bring_in_value - ammo_cost_value - entry_fee`） |
| `is_cheat_flagged` | `TINYINT` | NOT NULL | 反作弊异常标记（`0`正常 / `1`疑似外挂） |
| `dt` | `STRING` | **Partition** | 结算日期（`YYYY-MM-DD`） |

#### (4) `dwd_market_trade_log`（局外交易行与商人买卖流水表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `trade_id` | `STRING` | **PK** | 交易流水唯一 ID |
| `seller_uid` | `BIGINT` | **FK** | 卖方 `uid`（系统商人售卖为 `0`） |
| `buyer_uid` | `BIGINT` | **FK** | 买方 `uid`（卖给系统商人为 `0`） |
| `item_id` | `INT` | **FK** | 交易物品 ID（关联 `dim_item_config.item_id`） |
| `quantity` | `INT` | NOT NULL | 交易数量（$\ge 1$） |
| `unit_price` | `BIGINT` | NOT NULL | 成交单价（基础游戏币） |
| `tax_fee` | `BIGINT` | NOT NULL | 交易行系统回收税费（货币回收关键 sink） |
| `trade_time` | `TIMESTAMP` | NOT NULL | 成交时间戳 |
| `dt` | `STRING` | **Partition** | 成交日期（`YYYY-MM-DD`） |

#### (5) `dwd_commerce_order`（商业化充值订单表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `order_id` | `STRING` | **PK** | 唯一支付订单号 |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `pay_time` | `TIMESTAMP` | NOT NULL | 支付时间戳 |
| `product_type` | `STRING` | NOT NULL | 商品类型（`safebox_30d`安全箱月卡, `battle_pass`赛季手册, `melee_gacha`刀皮抽奖, `stash_expand`仓库扩容） |
| `pay_amount` | `DECIMAL(10,2)` | NOT NULL | 实付金额（RMB） |
| `order_status` | `STRING` | NOT NULL | 订单状态（`SUCCESS`, `REFUNDED`） |
| `dt` | `STRING` | **Partition** | 支付日期（`YYYY-MM-DD`） |

#### (1) `dws_user_daily_snapshot`（用户每日仓库资产与搜打撤状态快照表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `uid` | `BIGINT` | **PK** | 关联 `dim_user_info.uid` |
| `cash_balance` | `BIGINT` | NOT NULL | 当日结束时现金货币余额（柯恩币/哈夫币） |
| `stash_total_value` | `BIGINT` | NOT NULL | 当日结束时仓库物资估值 + 现金总资产 |
| `active_safebox_slots` | `INT` | NOT NULL | 当日生效的安全箱格子数（`2`免费, `4`, `6`, `9`付费） |
| `daily_raids` | `INT` | NOT NULL | 当日参与总战局数 |
| `daily_extracts` | `INT` | NOT NULL | 当日成功撤离局数 |
| `extract_fail_streak` | `INT` | NOT NULL | 截至当日末局的连续撤离失败局数（撤离成功则重置为 `0`） |
| `is_bankrupt_flag` | `TINYINT` | NOT NULL | 当日是否处于破产警戒状态（`stash_total_value < 50000` 置为 `1`） |
| `dt` | `STRING` | **Partition** | 快照日期（`YYYY-MM-DD`） |