-- @低配设备首两小时崩溃与退款
WITH x AS (
  SELECT
    uid,
    is_refunded,
    COUNT_IF(exit_reason = 'CLIENT_CRASH') AS crashes
  FROM dwd_play_session_telemetry
  JOIN dim_player_account
    USING (uid)
  WHERE
    gpu_tier = 'LOW' AND end_time <= purchase_time + INTERVAL '2' HOUR
  GROUP BY ALL
)
SELECT
  CASE WHEN crashes >= 2 THEN '至少两次' ELSE '不足两次' END AS 崩溃次数,
  COUNT(*) AS 账号数,
  SUM(is_refunded) AS 退款人数,
  ROUND(AVG(is_refunded) * 100, 2) AS 退款率
FROM x
GROUP BY
  1
ORDER BY
  1;

-- @一周目挑战
SELECT
  boss_name AS 章节,
  COUNT(DISTINCT uid) AS 尝试人数,
  SUM(is_victory) AS 通关人数,
  ROUND(100 * AVG(is_victory) FILTER(WHERE
    attempt_seq = 1), 2) AS 首战胜率
FROM dwd_boss_encounter_log
JOIN dim_boss_chapter_config
  USING (boss_id)
ANTI JOIN dwd_singleplayer_cheaters
  USING (uid)
WHERE
  ng_cycle = 1
GROUP BY
  1
ORDER BY
  1;

-- @销售净收入
SELECT
  sku_name AS 产品,
  discount_rate AS 价格系数,
  COUNT(*) AS 订单数,
  COUNT_IF(order_status = 'REFUNDED') AS 退款数,
  SUM(net_revenue_rmb) AS 净收入
FROM dwd_sales_order_log
JOIN dim_product_sku
  USING (sku_id)
GROUP BY
  1,
  2
ORDER BY
  1,
  2;

-- @持有者进度
SELECT
  gpu_tier AS 设备,
  COUNT(*) AS 持有者,
  MEDIAN(cum_playtime_hours) AS 中位小时,
  ROUND(AVG(is_main_story_cleared) * 100, 2) AS 通关率,
  ROUND(AVG(CAST((
    highest_ng_cycle > 1
  ) AS INT)) * 100, 2) AS 二周目占比
FROM dws_player_progress_snapshot
JOIN dim_player_account
  USING (uid)
WHERE
  dt = '2026-04-10' AND is_active_owner = 1
GROUP BY
  1
ORDER BY
  1;

-- @每日活跃与收入
WITH a AS (
  SELECT
    dt,
    COUNT(DISTINCT uid) AS n
  FROM dwd_play_session_telemetry
  ANTI JOIN dwd_singleplayer_cheaters
    USING (uid)
  GROUP BY
    1
), b AS (
  SELECT
    dt,
    SUM(net_revenue_rmb) AS rev
  FROM dwd_sales_order_log
  GROUP BY
    1
)
SELECT
  dt AS 日期,
  n AS 活跃账号,
  COALESCE(rev, 0) AS 收入元,
  ROUND(COALESCE(rev, 0) / n, 3) AS 活跃人均元
FROM a
LEFT JOIN b
  USING (dt)
ORDER BY
  1;
