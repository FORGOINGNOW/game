# 字段字典

业务日期采用北京时间。日快照联合主键包含 dt。无帮派或同盟时，相应外键可为空。下表为设计口径，已模拟的取值范围见项目说明和 simulate.py。

#### (1) `dim_user_info`（用户基础与偏好维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `uid` | `BIGINT` | **PK** | 全局唯一用户 ID（`100000001` 起递增） |
| `register_time` | `TIMESTAMP` | NOT NULL | 注册时间戳（UTC+8） |
| `register_dt` | `STRING` | NOT NULL | 注册日期分区（`YYYY-MM-DD`） |
| `channel_id` | `STRING` | NOT NULL | 渠道来源（`appstore`, `taptap`, `bilibili`, `douyin_ad`, `official`） |
| `fav_character_id` | `INT` | NULLABLE | 玩家偏好/本命角色 ID（关联 `dim_collectible_config.character_id` 或 `0`） |
| `first_pay_time` | `TIMESTAMP` | NULLABLE | 历史首次充值时间（未付费为 `NULL`） |
| `payer_segment` | `STRING` | NOT NULL | 付费分层（`non_payer`, `card_pass`月卡战令党, `collector`套装/卡面收集党, `whale`全图鉴重氪） |

#### (2) `dim_collectible_config`（卡面/套装/家具与角色配置维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `item_id` | `INT` | **PK** | 收集物/道具唯一 ID（`1xxx`限定卡面/灵犀, `2xxx`服饰部件/套装, `3xxx`家园家具/摆件, `4xxx`抽卡券/货币） |
| `item_type` | `STRING` | NOT NULL | 类型（`card_memory`卡面/思念, `outfit_piece`服饰部件, `furniture`家园家具, `currency`货币/抽卡券） |
| `character_id` | `INT` | NULLABLE | 关联角色/男主 ID（如 `1`~`5`，非角色专属家具或通用货币为 `0`） |
| `style_tag` | `STRING` | NOT NULL | 风格标签（`ROMANTIC`浪漫/唯美, `ELEGANT`华丽/高定, `COZY`温馨/田园, `COOL`飒爽/现代, `NONE`无） |
| `rarity` | `INT` | NOT NULL | 稀有度星级（`3`, `4`, `5`, `6`） |
| `set_id` | `STRING` | NULLABLE | 所属套装或系列 ID（如 `SET_WEDDING_2026`） |

#### (3) `dim_event_campaign`（版本/生日/节日活动配置维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `campaign_id` | `STRING` | **PK** | 活动/卡池期次 ID（如 `BDAY_CHAR1_2026`, `EVENT_SPRING_2026`） |
| `campaign_type` | `STRING` | NOT NULL | 活动类型（`BIRTHDAY`角色生日, `FESTIVAL_BANNER`节日限定池, `COZY_EVENT`经营/建造活动, `NORMAL_PATCH`常规版本） |
| `target_char_id` | `INT` | NULLABLE | 生日或主推角色 ID（非角色专属活动为 `0`） |
| `start_time` | `TIMESTAMP` | NOT NULL | 活动开启时间 |
| `end_time` | `TIMESTAMP` | NOT NULL | 活动结束时间 |

#### (1) `dwd_login_log`（登录登出明细表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `event_id` | `STRING` | **PK** | 全局唯一事件 UUID |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `login_time` | `TIMESTAMP` | NOT NULL | 登录时间戳 |
| `logout_time` | `TIMESTAMP` | NOT NULL | 登出时间戳（必须 $\ge$ `login_time`） |
| `session_duration` | `INT` | NOT NULL | 单次在线时长（秒） |
| `dt` | `STRING` | **Partition** | 业务日期（`YYYY-MM-DD`） |

#### (2) `dwd_gacha_collect_log`（抽卡与收集获取明细表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `draw_id` | `STRING` | **PK** | 单次抽取唯一 ID |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `campaign_id` | `STRING` | **FK** | 关联 `dim_event_campaign.campaign_id` |
| `draw_time` | `TIMESTAMP` | NOT NULL | 抽取时间戳 |
| `cost_currency_type` | `STRING` | NOT NULL | 消耗资源类型（`FREE_GEM`免费攒取, `PAID_GEM`付费转化, `TICKET`活动抽卡券） |
| `pity_progress` | `INT` | NOT NULL | 当前距离高星保底的累计抽数（$\ge 1$） |
| `obtained_item_id` | `INT` | **FK** | 获得的收集物/部件 ID（关联 `dim_collectible_config.item_id`） |
| `obtained_rarity` | `INT` | NOT NULL | 获得物品星级（`3 ~ 6`） |
| `is_new_collection` | `TINYINT` | NOT NULL | 是否为图鉴首次解锁（`1`新获得 / `0`已拥有重复转化） |
| `dt` | `STRING` | **Partition** | 抽取日期（`YYYY-MM-DD`） |

#### (3) `dwd_bond_creation_log`（情感互动、剧情阅读与换装/建造创作日志表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `action_id` | `STRING` | **PK** | 行为唯一 ID |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `action_type` | `STRING` | NOT NULL | 行为类型（`STORY_DATE`约会/主线剧情, `COMPANION_TOUCH`日常陪伴/语音互动, `DRESS_UP`换装搭配, `HOME_BUILD`家园建造/经营, `PHOTO_SHARE`拍照/晒图分享） |
| `character_id` | `INT` | NULLABLE | 关联角色 ID（非角色互动类行为为 `0`） |
| `content_id` | `STRING` | NOT NULL | 剧情章节 ID、搭配方案 ID 或家园区域 ID |
| `action_time` | `TIMESTAMP` | NOT NULL | 发生时间戳 |
| `duration_sec` | `INT` | NOT NULL | 本次互动/创作/阅读持续时长（秒，$\ge 0$） |
| `is_completed_or_shared` | `TINYINT` | NOT NULL | 剧情是否完整看完 / 拍照或搭配是否成功分享（`1`是 / `0`否） |
| `dt` | `STRING` | **Partition** | 发生日期（`YYYY-MM-DD`） |

#### (4) `dwd_commerce_order`（充值与商业化订单事实表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `order_id` | `STRING` | **PK** | 唯一支付订单号 |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `campaign_id` | `STRING` | **FK** | 关联 `dim_event_campaign.campaign_id` |
| `pay_time` | `TIMESTAMP` | NOT NULL | 支付成功时间戳 |
| `product_type` | `STRING` | NOT NULL | 商品类型（`monthly_card`小月卡, `battle_pass`星盘/战令, `outfit_bundle`高定套装直购, `gacha_pack`抽卡礼包, `topup_gem`直充） |
| `pay_amount` | `DECIMAL(10,2)` | NOT NULL | 实付金额（RMB） |
| `order_status` | `STRING` | NOT NULL | 订单状态（`SUCCESS`, `REFUNDED`） |
| `dt` | `STRING` | **Partition** | 支付日期（`YYYY-MM-DD`） |

#### (1) `dws_user_daily_snapshot`（用户每日羁绊、收集与消费状态快照表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `uid` | `BIGINT` | **PK** | 关联 `dim_user_info.uid` |
| `fav_character_id` | `INT` | NULLABLE | 截至当日推导或设定的主推角色 ID |
| `max_bond_level` | `INT` | NOT NULL | 截至当日最高角色羁绊等级（`1 ~ 100`，单调非递减） |
| `collected_items_cnt` | `INT` | NOT NULL | 截至当日累计解锁图鉴/服饰/家具总数（单调非递减） |
| `daily_bond_actions` | `INT` | NOT NULL | 当日情感互动/剧情行为次数 |
| `daily_creation_actions` | `INT` | NOT NULL | 当日换装/家园建造/拍照分享次数 |
| `daily_pay_rmb` | `DECIMAL(10,2)` | NOT NULL | 当日成功充值金额 |
| `cum_pay_rmb` | `DECIMAL(12,2)` | NOT NULL | 截至当日历史累计充值总额 |
| `dt` | `STRING` | **Partition** | 快照日期（`YYYY-MM-DD`） |