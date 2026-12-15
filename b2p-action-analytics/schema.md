# 字段字典

业务日期采用北京时间。日快照联合主键包含 dt。无帮派或同盟时，相应外键可为空。下表为设计口径，已模拟的取值范围见项目说明和 simulate.py。

#### (1) `dim_player_account`（购买玩家与硬件配置维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `uid` | `BIGINT` | **PK** | 全局唯一玩家 ID（`100000001` 起递增） |
| `purchase_time` | `TIMESTAMP` | NOT NULL | 游戏激活/购买时间戳（UTC+8） |
| `purchase_dt` | `STRING` | NOT NULL | 购买日期分区（`YYYY-MM-DD`） |
| `store_platform` | `STRING` | NOT NULL | 发售平台（`STEAM`, `WEGAME`, `PS5`, `XBOX`, `EPIC`） |
| `edition_type` | `STRING` | NOT NULL | 购买版本（`STANDARD`标准版, `DELUXE`豪华版） |
| `region_code` | `STRING` | NOT NULL | 地区定价区（`CN`, `US`, `EU`, `JP`, `SEA`） |
| `gpu_tier` | `STRING` | NOT NULL | 显卡硬件分级（`HIGH`旗舰4080+, `MID`主流3060/4060, `LOW`入门1660/集显, `CONSOLE`主机固定） |
| `is_refunded` | `TINYINT` | NOT NULL | 是否已退款（`0`有效持有 / `1`已退款） |

#### (2) `dim_boss_chapter_config`（章节与 Boss 关卡配置维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `boss_id` | `INT` | **PK** | Boss 唯一编号（`101`第一章序章Boss ~ `605`最终大Boss） |
| `boss_name` | `STRING` | NOT NULL | Boss 名称 |
| `chapter_num` | `INT` | NOT NULL | 所属章节序号（`1 ~ 6`） |
| `boss_tier` | `STRING` | NOT NULL | 定位分级（`ELITE`精英头目, `CHAPTER_BOSS`关底大王, `HIDDEN_BOSS`隐藏高难Boss, `FINAL_BOSS`结局Boss） |
| `recommended_level` | `INT` | NOT NULL | 官方推荐角色等级（`5 ~ 90`） |
| `expected_attempts` | `INT` | NOT NULL | 策划预期平均挑战次数（如 `2`, `8`, `15`） |

#### (3) `dim_product_sku`（商品 SKU 与促销活动维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `sku_id` | `STRING` | **PK** | 商品 SKU 编码（`BASE_STD`, `BASE_DLX`, `DLX_UPGRADE`, `DLC_EXPANSION_1`） |
| `sku_name` | `STRING` | NOT NULL | 商品名称 |
| `list_price_rmb` | `DECIMAL(10,2)` | NOT NULL | 原价标价（如 `268.00`, `328.00`, `128.00`） |
| `release_dt` | `STRING` | NOT NULL | 上线发售日期（`YYYY-MM-DD`） |

#### (1) `dwd_sales_order_log`（单机销量、折扣与退款流水表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `order_id` | `STRING` | **PK** | 平台订单唯一 ID |
| `uid` | `BIGINT` | **FK** | 关联 `dim_player_account.uid` |
| `sku_id` | `STRING` | **FK** | 关联 `dim_product_sku.sku_id` |
| `order_time` | `TIMESTAMP` | NOT NULL | 下单购买时间戳 |
| `discount_rate` | `DECIMAL(4,2)` | NOT NULL | 折扣率（`1.00`原价, `0.80`八折, `0.50`半价） |
| `gross_amount_rmb` | `DECIMAL(10,2)` | NOT NULL | 玩家实付含税金额（RMB） |
| `net_revenue_rmb` | `DECIMAL(10,2)` | NOT NULL | 扣除平台抽成（通常 `30%`）后的开发者净收入 |
| `order_status` | `STRING` | NOT NULL | 状态（`COMPLETED`正常完成, `REFUNDED`已退款） |
| `refund_time` | `TIMESTAMP` | NULLABLE | 退款时间戳（未退款为 `NULL`） |
| `dt` | `STRING` | **Partition** | 交易日期（`YYYY-MM-DD`） |

#### (2) `dwd_play_session_telemetry`（游玩会话与端侧性能遥测表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `session_id` | `STRING` | **PK** | 单次启动游戏会话唯一 ID |
| `uid` | `BIGINT` | **FK** | 关联 `dim_player_account.uid` |
| `start_time` | `TIMESTAMP` | NOT NULL | 启动时间戳 |
| `end_time` | `TIMESTAMP` | NOT NULL | 退出/崩溃时间戳（必须 $\ge$ `start_time`） |
| `play_duration_sec` | `INT` | NOT NULL | 本次游玩时长（秒） |
| `avg_fps` | `FLOAT` | NOT NULL | 本次会话平均帧率（`15.0 ~ 144.0`） |
| `low_1pct_fps` | `FLOAT` | NOT NULL | 1% 最低帧率（衡量卡顿掉帧核心指标，必须 $\le$ `avg_fps`） |
| `exit_reason` | `STRING` | NOT NULL | 退出原因（`NORMAL_QUIT`正常退出, `CLIENT_CRASH`客户端崩溃闪退, `ALT_F4_RAGE`战败强退） |
| `dt` | `STRING` | **Partition** | 会话日期（`YYYY-MM-DD`） |

#### (3) `dwd_boss_encounter_log`（Boss 战挑战与动作战斗明细表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `encounter_id` | `STRING` | **PK** | 单次进雾门/触发 Boss 战唯一 ID |
| `uid` | `BIGINT` | **FK** | 关联 `dim_player_account.uid` |
| `ng_cycle` | `INT` | NOT NULL | 当前周目数（`1`一周目, `2`二周目 NG+, `3`三周目...） |
| `boss_id` | `INT` | **FK** | 关联 `dim_boss_chapter_config.boss_id` |
| `attempt_seq` | `INT` | NOT NULL | 玩家在该周目下挑战该 Boss 的累计第几次尝试（`1, 2, 3...`） |
| `start_time` | `TIMESTAMP` | NOT NULL | 开战时间戳 |
| `fight_duration_sec` | `INT` | NOT NULL | 单次战斗持续时长（秒，`5 ~ 900`） |
| `player_level` | `INT` | NOT NULL | 开战时角色等级（`1 ~ 150`） |
| `weapon_build_type` | `STRING` | NOT NULL | 使用武器/流派类型（`HEAVY_SMASH`重击流, `FAST_COMBO`连击流, `MAGIC_SPELL`法术流, `PARRY_COUNTER`弹反流） |
| `is_victory` | `TINYINT` | NOT NULL | 是否击败 Boss（`1`击杀成功 / `0`玩家阵亡或逃离） |
| `healing_flasks_used` | `INT` | NOT NULL | 战斗中消耗回血瓶/葫芦次数（`0 ~ 10`） |
| `dt` | `STRING` | **Partition** | 战斗日期（`YYYY-MM-DD`） |

#### (4) `dwd_achievement_unlock_log`（成就与收集里程碑解锁日志表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `unlock_id` | `STRING` | **PK** | 解锁记录唯一 ID |
| `uid` | `BIGINT` | **FK** | 关联 `dim_player_account.uid` |
| `achievement_id` | `STRING` | NOT NULL | 成就编码（如 `ACH_FIRST_DEATH`, `ACH_CH1_CLEAR`, `ACH_MAIN_END`, `ACH_PLATINUM`） |
| `unlock_time` | `TIMESTAMP` | NOT NULL | 解锁时间戳 |
| `cum_playtime_hours` | `DECIMAL(8,2)` | NOT NULL | 解锁该成就时的账号累计游玩小时数（单调非递减） |
| `dt` | `STRING` | **Partition** | 解锁日期（`YYYY-MM-DD`） |

#### (1) `dws_player_progress_snapshot`（玩家每日单机进度、时长与通关状态汇总表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `uid` | `BIGINT` | **PK** | 关联 `dim_player_account.uid` |
| `is_active_owner` | `TINYINT` | NOT NULL | 截至当日是否为未退款有效玩家（`1`有效 / `0`已退款） |
| `cum_playtime_hours` | `DECIMAL(8,2)` | NOT NULL | 截至当日历史累计总游玩小时数（单调非递减） |
| `max_chapter_reached` | `INT` | NOT NULL | 截至当日推进到的最高章节号（`1 ~ 6`，单调非递减） |
| `highest_ng_cycle` | `INT` | NOT NULL | 截至当日开启的最高周目数（`1`起，单调非递减） |
| `is_main_story_cleared` | `TINYINT` | NOT NULL | 是否已击败最终 Boss 通关主线（`1`已通关 / `0`未通关） |
| `achievements_unlocked` | `INT` | NOT NULL | 截至当日累计解锁成就总数（`0 ~ 50`，单调非递减） |
| `total_deaths_count` | `INT` | NOT NULL | 截至当日累计阵亡总次数（单调非递减） |
| `dt` | `STRING` | **Partition** | 快照日期（`YYYY-MM-DD`） |