-- @购买退款时序
WITH events AS (
  SELECT
    uid,
    start_time AS t,
    end_time AS e
  FROM dwd_play_session_telemetry
  UNION ALL
  SELECT
    uid,
    start_time,
    start_time + fight_duration_sec * INTERVAL '1' SECOND
  FROM dwd_boss_encounter_log
  UNION ALL
  SELECT
    uid,
    unlock_time,
    unlock_time
  FROM dwd_achievement_unlock_log
)
SELECT
  uid
FROM events
JOIN dim_player_account
  USING (uid)
JOIN dwd_sales_order_log
  USING (uid)
WHERE
  sku_id = 'BASE_STD' AND (
    t < purchase_time OR e > refund_time
  );

-- @挑战顺序
SELECT
  uid
FROM dwd_boss_encounter_log
QUALIFY
  attempt_seq <> ROW_NUMBER() OVER (PARTITION BY uid, ng_cycle, boss_id ORDER BY start_time, attempt_seq);

-- @帧率边界
SELECT
  uid
FROM dwd_play_session_telemetry
WHERE
  low_1pct_fps <= 0 OR low_1pct_fps > avg_fps OR avg_fps > 360;

-- @进度单调
SELECT
  uid
FROM dws_player_progress_snapshot
WINDOW w AS (PARTITION BY uid ORDER BY dt)
QUALIFY
  cum_playtime_hours < LAG(cum_playtime_hours) OVER w
  OR max_chapter_reached < LAG(max_chapter_reached) OVER w
  OR achievements_unlocked < LAG(achievements_unlocked) OVER w
  OR total_deaths_count < LAG(total_deaths_count) OVER w;

-- @售价及净收入
SELECT
  order_id
FROM dwd_sales_order_log
JOIN dim_product_sku
  USING (sku_id)
WHERE
  NOT net_revenue_rmb BETWEEN 0 AND gross_amount_rmb
  OR gross_amount_rmb <> ROUND(list_price_rmb * discount_rate, 2);
