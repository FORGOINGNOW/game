# 字段字典

业务日期采用北京时间。日快照联合主键包含 dt。无帮派或同盟时，相应外键可为空。下表为设计口径，已模拟的取值范围见项目说明和 simulate.py。

#### (1) `dim_user_info`（用户基础与买量归因维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `uid` | `BIGINT` | **PK** | 全局唯一玩家 ID（`100000001` 起递增） |
| `server_id` | `INT` | **FK** | 初始落地服务器 ID（如 `3001`, `3002`） |
| `register_time` | `TIMESTAMP` | NOT NULL | 注册落地时间戳（UTC+8） |
| `register_dt` | `STRING` | NOT NULL | 注册日期分区（`YYYY-MM-DD`） |
| `campaign_id` | `STRING` | NOT NULL | 买量广告计划 ID（如 `CAMP_DOUYIN_01`, `CAMP_WECHAT_02`, `ORGANIC`自然量） |
| `user_cpi_rmb` | `DECIMAL(10,2)` | NOT NULL | 该渠道引入该用户的归因获客成本（自然量为 `0.00`） |
| `first_pay_time` | `TIMESTAMP` | NULLABLE | 历史首次充值时间（未付费为 `NULL`） |
| `payer_segment` | `STRING` | NOT NULL | 付费分层（`non_payer`零氪炮灰, `monthly_card`月卡党, `mid_core`高战主力, `whale`车头大佬） |

#### (2) `dim_server_season`（服务器与赛季剧本配置维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `server_id` | `INT` | **PK** | 服务器/剧本战区唯一 ID |
| `season_num` | `INT` | NOT NULL | 当前赛季编号（`1`S1新手服, `2`S2, `3`PK剧本赛季） |
| `season_start_dt` | `STRING` | NOT NULL | 本赛季开服日期（`YYYY-MM-DD`） |
| `season_end_dt` | `STRING` | NOT NULL | 本赛季结算日期（通常周期为 `60 ~ 90` 天） |
| `kingdom_camp` | `STRING` | NULLABLE | 出生州/初始阵营（如 `SHU`, `WEI`, `WU`, `QUN`） |

#### (3) `dim_alliance_info`（同盟/军团配置维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `alliance_id` | `BIGINT` | **PK** | 同盟全局唯一 ID |
| `server_id` | `INT` | **FK** | 所属服务器/战区 ID |
| `alliance_name` | `STRING` | NOT NULL | 同盟名称 |
| `alliance_rank` | `INT` | NOT NULL | 本服综合战力排名（`1`, `2`, `3`...） |
| `member_cap` | `INT` | NOT NULL | 同盟人数上限（如 `150`, `200`, `300`） |
| `create_dt` | `STRING` | NOT NULL | 建盟日期 |

#### (1) `dwd_login_log`（登录与端侧设备流水表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `event_id` | `STRING` | **PK** | 全局唯一事件 UUID |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `server_id` | `INT` | **FK** | 关联 `dim_server_season.server_id` |
| `login_time` | `TIMESTAMP` | NOT NULL | 登录时间戳 |
| `logout_time` | `TIMESTAMP` | NOT NULL | 登出时间戳（必须 $\ge$ `login_time`） |
| `session_duration` | `INT` | NOT NULL | 单次在线时长（秒） |
| `device_fingerprint` | `STRING` | NOT NULL | 设备硬件指纹哈希（用于识别多开资源小号） |
| `dt` | `STRING` | **Partition** | 业务日期（`YYYY-MM-DD`） |

#### (2) `dwd_recharge_order`（充值订单事实表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `order_id` | `STRING` | **PK** | 唯一支付订单号 |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `server_id` | `INT` | **FK** | 关联 `dim_server_season.server_id` |
| `pay_time` | `TIMESTAMP` | NOT NULL | 支付成功时间戳 |
| `days_since_reg` | `INT` | NOT NULL | 支付距离注册的天数（`0`表示首日，`DATEDIFF(pay_dt, register_dt)`，用于快速计算 `LTV_N`） |
| `product_type` | `STRING` | NOT NULL | 商品类型（`monthly_card`大小月卡, `gacha_pack`抽卡玉璧直充, `speedup_bundle`加速资源礼包, `season_pass`战令） |
| `pay_amount` | `DECIMAL(10,2)` | NOT NULL | 实付金额（RMB，标准档位：`6, 30, 68, 98, 128, 198, 328, 648`） |
| `order_status` | `STRING` | NOT NULL | 订单状态（`SUCCESS`, `REFUNDED`） |
| `dt` | `STRING` | **Partition** | 支付日期（`YYYY-MM-DD`） |

#### (3) `dwd_pvp_battle_log`（沙盘PVP交战与攻城战斗流水表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `battle_id` | `STRING` | **PK** | 战斗报告唯一 ID |
| `server_id` | `INT` | **FK** | 所属服务器/战区 ID |
| `attacker_uid` | `BIGINT` | **FK** | 进攻方玩家 `uid` |
| `defender_uid` | `BIGINT` | **FK** | 防守方玩家 `uid`（攻打 NPC 城池或野地时为 `0`） |
| `battle_type` | `STRING` | NOT NULL | 战斗类型（`FIELD_PVP`野外遭遇战, `SIEGE_CITY`同盟攻城战, `CITY_RAID`攻打玩家主城掠夺） |
| `battle_time` | `TIMESTAMP` | NOT NULL | 交战时间戳 |
| `attacker_troops_lost` | `INT` | NOT NULL | 进攻方损失兵力数（$\ge 0$） |
| `defender_troops_lost` | `INT` | NOT NULL | 防守方损失兵力数（$\ge 0$） |
| `merit_gained` | `INT` | NOT NULL | 进攻方获得战功/武勋值（$\ge 0$） |
| `plundered_resources` | `BIGINT` | NOT NULL | 攻城掠夺获得的粮草/铁矿/石料总资源量（非掠夺战为 `0`） |
| `is_winner` | `TINYINT` | NOT NULL | 进攻方是否获胜（`1`胜 / `0`败） |
| `dt` | `STRING` | **Partition** | 交战日期（`YYYY-MM-DD`） |

#### (4) `dwd_gacha_speedup_log`（武将招募与建筑科技加速消耗流水表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `action_id` | `STRING` | **PK** | 操作记录唯一 ID |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `server_id` | `INT` | **FK** | 所属服务器 ID |
| `action_time` | `TIMESTAMP` | NOT NULL | 操作时间戳 |
| `action_type` | `STRING` | NOT NULL | 类型（`HERO_GACHA`武将招募, `BUILD_SPEEDUP`建筑加速, `TECH_SPEEDUP`科技加速, `HEAL_SPEEDUP`伤兵治疗加速） |
| `gem_spent` | `INT` | NOT NULL | 消耗核心硬通货（金铢/宝石）数量（$\ge 0$） |
| `speedup_minutes` | `INT` | NOT NULL | 消耗加速道具等效分钟数（非加速操作为 `0`） |
| `ssr_obtained_cnt` | `INT` | NOT NULL | 本次招募获得五星名将数量（非抽卡操作为 `0`） |
| `dt` | `STRING` | **Partition** | 操作日期（`YYYY-MM-DD`） |

#### (1) `dws_user_daily_snapshot`（用户每日势力值、同盟与长线 LTV 快照表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `uid` | `BIGINT` | **PK** | 关联 `dim_user_info.uid` |
| `server_id` | `INT` | **FK** | 所属服务器 ID |
| `alliance_id` | `BIGINT` | **FK** | 当日结束时所属同盟 ID（未入盟为 `NULL`） |
| `main_hall_level` | `INT` | NOT NULL | 主城/市政厅等级（`1 ~ 25`，单调非递减） |
| `total_power` | `BIGINT` | NOT NULL | 当日结束时账号综合势力值/总战力（如 `500 ~ 50,000,000`） |
| `gem_balance` | `BIGINT` | NOT NULL | 当日结束时金铢/宝石结余 |
| `cum_recharge_rmb` | `DECIMAL(12,2)` | NOT NULL | 截至当日该用户历史累计充值总额（用于直接计算任意日龄 `LTV_N`） |
| `daily_merit_gained` | `INT` | NOT NULL | 当日获得总战功/武勋（衡量 PVP 活跃度核心指标） |
| `is_farm_bot_suspect` | `TINYINT` | NOT NULL | 资源小号嫌疑标记（`0`正常 / `1`疑似资源小号） |
| `dt` | `STRING` | **Partition** | 快照日期（`YYYY-MM-DD`） |