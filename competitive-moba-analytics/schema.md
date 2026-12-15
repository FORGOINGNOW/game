# 字段字典

业务日期采用北京时间。日快照联合主键包含 dt。无帮派或同盟时，相应外键可为空。下表为设计口径，已模拟的取值范围见项目说明和 simulate.py。

#### (1) `dim_user_info`（用户基础属性维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `uid` | `BIGINT` | **PK** | 全局唯一玩家 ID（`100000001` 起递增） |
| `register_time` | `TIMESTAMP` | NOT NULL | 注册时间戳（UTC+8） |
| `register_dt` | `STRING` | NOT NULL | 注册日期分区（`YYYY-MM-DD`） |
| `channel_id` | `STRING` | NOT NULL | 渠道来源（`official_pc`, `steam`, `appstore`, `wechat`, `qq`） |
| `platform` | `STRING` | NOT NULL | 终端平台（`PC`, `iOS`, `Android`） |
| `first_pay_time` | `TIMESTAMP` | NULLABLE | 历史首次付费时间（未付费为 `NULL`） |
| `payer_segment` | `STRING` | NOT NULL | 付费层级（`non_payer`, `bp_only`战令党, `skin_collector`外观党, `whale`全皮肤重氪） |

#### (2) `dim_season_config`（赛季配置维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `season_id` | `INT` | **PK** | 赛季唯一编号（如 `202601`） |
| `season_name` | `STRING` | NOT NULL | 赛季名称 |
| `start_time` | `TIMESTAMP` | NOT NULL | 赛季开启时间 |
| `end_time` | `TIMESTAMP` | NOT NULL | 赛季结束时间（通常持续 `60 ~ 90` 天） |
| `bp_price_rmb` | `DECIMAL(10,2)` | NOT NULL | 基础战令定价（如 `68.00` 或 `98.00`） |

#### (3) `dim_entity_config`（英雄/武器/皮肤配置维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `entity_id` | `INT` | **PK** | 实体 ID（`1xxx`英雄/角色, `2xxx`主武器, `3xxx`皮肤/涂装, `4xxx`战令/礼包） |
| `entity_name` | `STRING` | NOT NULL | 名称 |
| `entity_type` | `STRING` | NOT NULL | 类型（`hero`, `weapon`, `skin`, `battle_pass`, `bundle`） |
| `role_class` | `STRING` | NULLABLE | 职业/枪械定位（如 `duelist`决斗, `controller`控场, `rifle`步枪, `sniper`狙击） |
| `rarity` | `STRING` | NOT NULL | 品质稀有度（`standard`, `epic`, `legendary`, `mythic`） |
| `price_rmb` | `DECIMAL(10,2)` | NULLABLE | 商业化直售标价（非售卖实体为 `NULL`） |

#### (1) `dwd_login_log`（登录与端侧性能流水表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `event_id` | `STRING` | **PK** | 全局唯一事件 UUID |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `login_time` | `TIMESTAMP` | NOT NULL | 登录时间戳 |
| `logout_time` | `TIMESTAMP` | NOT NULL | 登出时间戳（必须 $\ge$ `login_time`） |
| `session_duration` | `INT` | NOT NULL | 单次在线时长（秒） |
| `avg_ping_ms` | `INT` | NOT NULL | 平均网络延迟毫秒数（`10 ~ 300`） |
| `avg_fps` | `FLOAT` | NOT NULL | 客户端平均帧率（`30.0 ~ 240.0`） |
| `dt` | `STRING` | **Partition** | 业务日期（`YYYY-MM-DD`） |

#### (2) `dwd_match_summary`（对局主表 - 粒度：单局 `match_id`）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `match_id` | `STRING` | **PK** | 单局比赛全局唯一 ID（如 `MAT_20260501_XXXXXX`） |
| `season_id` | `INT` | **FK** | 关联 `dim_season_config.season_id` |
| `game_mode` | `STRING` | NOT NULL | 游戏模式（`ranked`排位赛, `unranked`匹配赛, `arcade`娱乐乱斗） |
| `map_id` | `STRING` | NOT NULL | 地图编号（如 `MAP_01` ~ `MAP_07`） |
| `start_time` | `TIMESTAMP` | NOT NULL | 对局开始时间戳 |
| `end_time` | `TIMESTAMP` | NOT NULL | 对局结束时间戳 |
| `duration_sec` | `INT` | NOT NULL | 对局总时长（秒，等于 `end_time - start_time`，通常 `600 ~ 2700`） |
| `team_a_score` | `INT` | NOT NULL | A队得分/击杀数/推塔数 |
| `team_b_score` | `INT` | NOT NULL | B队得分/击杀数/推塔数 |
| `winner_team` | `STRING` | NOT NULL | 获胜阵营（`TEAM_A`, `TEAM_B`, `DRAW`平局） |
| `is_stomp_match` | `TINYINT` | NOT NULL | 是否单边碾压局（`1`是 / `0`否，如得分差超阈值或提前投降） |
| `dt` | `STRING` | **Partition** | 对局结算日期（`YYYY-MM-DD`） |

#### (3) `dwd_match_player_detail`（对局玩家表现明细表 - 粒度：`match_id + uid`）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `match_id` | `STRING` | **PK / FK** | 关联 `dwd_match_summary.match_id` |
| `uid` | `BIGINT` | **PK / FK** | 关联 `dim_user_info.uid` |
| `team_id` | `STRING` | NOT NULL | 所属阵营（`TEAM_A` 或 `TEAM_B`） |
| `party_id` | `STRING` | NULLABLE | 组队车队 ID（同局同队且相同 `party_id` 视为开黑组排，单排为 `NULL`） |
| `party_size` | `INT` | NOT NULL | 开黑人数（`1`单排, `2`, `3`, `5`五排） |
| `queue_wait_sec` | `INT` | NOT NULL | 赛前匹配等待时长（秒，`2 ~ 300`） |
| `pre_match_mmr` | `INT` | NOT NULL | 赛前隐性匹配分（`500 ~ 3500`） |
| `mmr_delta` | `INT` | NOT NULL | 本局隐性分变化量（胜方通常 `+15 ~ +30`，负方 `-15 ~ -30`） |
| `hero_or_weapon_id` | `INT` | **FK** | 主要使用英雄或主武器 ID（关联 `dim_entity_config.entity_id`） |
| `equipped_skin_id` | `INT` | **FK** | 局内佩戴皮肤 ID（默认原皮为 `0`） |
| `kills` | `INT` | NOT NULL | 击杀数（$\ge 0$） |
| `deaths` | `INT` | NOT NULL | 阵亡数（$\ge 0$） |
| `assists` | `INT` | NOT NULL | 助攻数（$\ge 0$） |
| `damage_dealt` | `BIGINT` | NOT NULL | 局内总输出伤害量（$\ge 0$） |
| `headshot_rate` | `FLOAT` | NULLABLE | 爆头率（射击类必填 `0.0 ~ 1.0`，MOBA 为 `NULL`） |
| `is_win` | `TINYINT` | NOT NULL | 个人胜负结果（`1`胜 / `0`负，必须与 `dwd_match_summary.winner_team` 严格一致） |
| `is_afk_or_ban` | `TINYINT` | NOT NULL | 是否发生挂机断线或外挂封禁标记（`0`正常 / `1`异常） |
| `dt` | `STRING` | **Partition** | 对局结算日期（`YYYY-MM-DD`） |

#### (4) `dwd_ban_pick_log`（排位赛禁用与选择明细表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `bp_id` | `STRING` | **PK** | 记录唯一 ID |
| `match_id` | `STRING` | **FK** | 关联 `dwd_match_summary.match_id`（仅 `ranked` 模式生成） |
| `uid` | `BIGINT` | **FK** | 操作玩家 `uid` |
| `action_type` | `STRING` | NOT NULL | 动作类型（`BAN`禁用 / `PICK`选用） |
| `entity_id` | `INT` | **FK** | 被禁或被选的英雄/地图 ID（关联 `dim_entity_config.entity_id`） |
| `dt` | `STRING` | **Partition** | 日期分区（`YYYY-MM-DD`） |

#### (5) `dwd_commerce_order`（外观与战令商业化订单表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `order_id` | `STRING` | **PK** | 唯一支付订单号 |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `season_id` | `INT` | **FK** | 关联 `dim_season_config.season_id` |
| `pay_time` | `TIMESTAMP` | NOT NULL | 支付时间戳 |
| `entity_id` | `INT` | **FK** | 购买的皮肤、捆绑包或战令 ID（关联 `dim_entity_config.entity_id`） |
| `pay_amount` | `DECIMAL(10,2)` | NOT NULL | 实付金额（RMB） |
| `order_status` | `STRING` | NOT NULL | 订单状态（`SUCCESS`, `REFUNDED`） |
| `dt` | `STRING` | **Partition** | 支付日期（`YYYY-MM-DD`） |

#### (1) `dws_user_daily_snapshot`（用户每日竞技与资产状态快照表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `uid` | `BIGINT` | **PK** | 关联 `dim_user_info.uid` |
| `season_id` | `INT` | **FK** | 当前所属赛季 ID |
| `current_mmr` | `INT` | NOT NULL | 当日结束时最新隐性匹配分 |
| `rank_tier` | `STRING` | NOT NULL | 段位名称（`Bronze`, `Silver`, `Gold`, `Platinum`, `Diamond`, `Master`, `Radiant/Challenger`） |
| `bp_level` | `INT` | NOT NULL | 当期赛季通行证等级（`1 ~ 100`） |
| `has_paid_bp` | `TINYINT` | NOT NULL | 当期是否已解锁付费战令（`1`是 / `0`否） |
| `daily_matches` | `INT` | NOT NULL | 当日参与总对局数 |
| `daily_wins` | `INT` | NOT NULL | 当日获胜总场次 |
| `current_streak` | `INT` | NOT NULL | 截至当日末局的连胜/连败状态（正数表示连胜如 `+3`，负数表示连败如 `-4`） |
| `total_recharge_rmb` | `DECIMAL(12,2)` | NOT NULL | 历史累计消费总额 |
| `dt` | `STRING` | **Partition** | 快照日期（`YYYY-MM-DD`） |