# 字段字典

业务日期采用北京时间。日快照联合主键包含 dt。无帮派或同盟时，相应外键可为空。下表为设计口径，已模拟的取值范围见项目说明和 simulate.py。

#### (1) `dim_user_info`（用户基础与裂变归因维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `uid` | `BIGINT` | **PK** | 全局唯一玩家 ID（`100000001` 起递增） |
| `register_time` | `TIMESTAMP` | NOT NULL | 注册时间戳（UTC+8） |
| `register_dt` | `STRING` | NOT NULL | 注册日期分区（`YYYY-MM-DD`） |
| `source_type` | `STRING` | NOT NULL | 获客来源类型（`AD_PAID`买量广告, `SOCIAL_SHARE`好友分享裂变, `ORGANIC`自然流量） |
| `inviter_uid` | `BIGINT` | NULLABLE | 邀请人 `uid`（仅 `SOCIAL_SHARE` 时非空，关联 `dim_user_info.uid`） |
| `platform` | `STRING` | NOT NULL | 终端环境（`WECHAT_MINI`微信小程序, `DOUYIN_MINI`抖音小游戏, `IOS_APP`, `ANDROID_APP`） |
| `ad_ecpm_tier` | `STRING` | NOT NULL | 广告价值分层（`HIGH`一线城市高价值设备, `MID`常规设备, `LOW`低商业价值设备） |
| `payer_segment` | `STRING` | NOT NULL | 综合变现分层（`ad_only`纯看广告用户, `minnow_iap`小额内购+广告, `whale_cosmetic`盲盒外观重氪） |

#### (2) `dim_stage_map_config`（关卡与 UGC 地图配置维表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `map_id` | `STRING` | **PK** | 关卡或地图唯一 ID（如 `LVL_0001` ~ `LVL_1000`，或 `UGC_900001`） |
| `map_source` | `STRING` | NOT NULL | 地图来源（`OFFICIAL_LEVEL`官方闯关, `OFFICIAL_PARTY`官方派对竞技, `UGC_CREATOR`玩家自制乐园图） |
| `level_seq` | `INT` | NULLABLE | 关卡序号（官方闯关必填 `1 ~ 1000`，派对/UGC 为 `NULL`） |
| `is_monetization_gate` | `TINYINT` | NOT NULL | 是否设计为商业化卡点关（`1`是 / `0`否，如每逢 5 或 10 的倍数关） |
| `creator_uid` | `BIGINT` | NULLABLE | UGC 地图作者 `uid`（官方图为 `NULL`） |
| `publish_dt` | `STRING` | NOT NULL | 上线发布日期（`YYYY-MM-DD`） |

#### (1) `dwd_login_session_log`（登录与短时会话明细表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `session_id` | `STRING` | **PK** | 会话唯一 ID |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `login_time` | `TIMESTAMP` | NOT NULL | 登录时间戳 |
| `logout_time` | `TIMESTAMP` | NOT NULL | 登出时间戳（必须 $\ge$ `login_time`） |
| `session_duration` | `INT` | NOT NULL | 单次在线时长（秒，休闲小游戏通常为 `180 ~ 1800` 秒） |
| `exit_trigger` | `STRING` | NOT NULL | 退出触发场景（`NORMAL_CLOSE`正常退出, `AFTER_AD`看完广告退出, `AFTER_FAIL`闯关失败退出） |
| `dt` | `STRING` | **Partition** | 业务日期（`YYYY-MM-DD`） |

#### (2) `dwd_stage_play_log`（关卡挑战与派对游玩明细表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `play_id` | `STRING` | **PK** | 单次游玩记录唯一 ID |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `map_id` | `STRING` | **FK** | 关联 `dim_stage_map_config.map_id` |
| `attempt_num` | `INT` | NOT NULL | 玩家针对该关卡的第几次累计尝试（`1`表示首通尝试） |
| `party_size` | `INT` | NOT NULL | 组队人数（`1`单人游玩, `2`, `4`四人派对开黑） |
| `start_time` | `TIMESTAMP` | NOT NULL | 开始时间戳 |
| `duration_sec` | `INT` | NOT NULL | 单局耗时（秒，通常 `30 ~ 300` 秒） |
| `is_cleared` | `TINYINT` | NOT NULL | 是否过关/夺冠（`1`成功 / `0`失败淘汰） |
| `used_ad_revive` | `TINYINT` | NOT NULL | 本局是否通过观看激励视频复活/加步数（`1`是 / `0`否） |
| `used_iap_item` | `TINYINT` | NOT NULL | 本局是否消耗付费道具（`1`是 / `0`否） |
| `is_liked` | `TINYINT` | NOT NULL | 局后是否对地图点赞/收藏（主要用于 UGC 推荐排序，`1`是 / `0`否） |
| `dt` | `STRING` | **Partition** | 游玩日期（`YYYY-MM-DD`） |

#### (3) `dwd_ad_impression_log`（IAA 广告展示与收益明细表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `ad_event_id` | `STRING` | **PK** | 广告展示唯一流水 ID |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `ad_time` | `TIMESTAMP` | NOT NULL | 广告触发时间戳 |
| `ad_type` | `STRING` | NOT NULL | 广告形式（`REWARDED_VIDEO`激励视频, `INTERSTITIAL`插屏广告, `BANNER`横幅广告） |
| `ad_placement` | `STRING` | NOT NULL | 广告位场景（`FAIL_REVIVE`失败复活, `DOUBLE_REWARD`双倍奖励, `FREE_STAMINA`领体力, `STAGE_END_POP`结算插屏） |
| `is_completed` | `TINYINT` | NOT NULL | 是否完整观看并成功发放奖励（`1`完播 / `0`中途关闭） |
| `est_revenue_rmb` | `DECIMAL(10,4)` | NOT NULL | 单次展示预估广告变现收入（RMB，如 `0.0250 ~ 0.1800` 元） |
| `dt` | `STRING` | **Partition** | 展示日期（`YYYY-MM-DD`） |

#### (4) `dwd_iap_order`（内购充值订单事实表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `order_id` | `STRING` | **PK** | 唯一支付订单号 |
| `uid` | `BIGINT` | **FK** | 关联 `dim_user_info.uid` |
| `pay_time` | `TIMESTAMP` | NOT NULL | 支付成功时间戳 |
| `product_type` | `STRING` | NOT NULL | 商品类型（`no_ad_card`免广告特权卡, `blind_box`潮流盲盒抽奖, `skin_direct`联动外观直购, `starter_pack`1元/6元新手礼包） |
| `pay_amount` | `DECIMAL(10,2)` | NOT NULL | 实付金额（RMB，小额档位占比高：`1, 6, 12, 30, 68, 128`） |
| `order_status` | `STRING` | NOT NULL | 订单状态（`SUCCESS`, `REFUNDED`） |
| `dt` | `STRING` | **Partition** | 支付日期（`YYYY-MM-DD`） |

#### (5) `dwd_social_share_log`（社交分享与裂变回流日志表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `share_id` | `STRING` | **PK** | 分享事件唯一 ID |
| `sender_uid` | `BIGINT` | **FK** | 发起分享的玩家 `uid` |
| `share_channel` | `STRING` | NOT NULL | 分享渠道（`WECHAT_CHAT`, `WECHAT_MOMENTS`, `DOUYIN_VIDEO`, `PARTY_INVITE`） |
| `share_scene` | `STRING` | NOT NULL | 分享场景（`HELP_REVIVE`求助好友复活, `TEAM_UP`邀请开黑, `UGC_RECOMMEND`分享地图） |
| `share_time` | `TIMESTAMP` | NOT NULL | 分享时间戳 |
| `converted_new_uids` | `INT` | NOT NULL | 该次分享成功拉新的注册用户数（$\ge 0$） |
| `dt` | `STRING` | **Partition** | 分享日期（`YYYY-MM-DD`） |

#### (1) `dws_user_daily_snapshot`（用户每日混合变现与进度快照表）
| 字段名 | 数据类型 | 主键/外键 | 约束与取值说明 |
| :--- | :--- | :--- | :--- |
| `uid` | `BIGINT` | **PK** | 关联 `dim_user_info.uid` |
| `max_level_reached` | `INT` | NOT NULL | 截至当日通关的最高官方关卡序号（单调非递减） |
| `has_no_ad_privilege` | `TINYINT` | NOT NULL | 当日是否持有免广告特权卡（`1`是 / `0`否） |
| `daily_rv_count` | `INT` | NOT NULL | 当日激励视频完播总次数 |
| `daily_interstitial_count` | `INT` | NOT NULL | 当日插屏广告展示总次数 |
| `daily_iaa_rev_rmb` | `DECIMAL(10,4)` | NOT NULL | 当日广告变现累计收益 |
| `daily_iap_rev_rmb` | `DECIMAL(10,2)` | NOT NULL | 当日内购充值累计金额 |
| `daily_total_rev_rmb` | `DECIMAL(10,4)` | NOT NULL | 当日混合变现总收入（`daily_iaa_rev_rmb + daily_iap_rev_rmb`） |
| `is_ad_bot_suspect` | `TINYINT` | NOT NULL | 刷广告机/连点器脚本嫌疑标记（`0`正常 / `1`异常） |
| `dt` | `STRING` | **Partition** | 快照日期（`YYYY-MM-DD`） |