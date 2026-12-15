-- @卡池开池效应
WITH d AS (
  SELECT
    dt,
    SUM(is_active_today) AS dau
  FROM dws_user_daily_snapshot
  ANTI JOIN dwd_risk_blacklist
    USING (uid)
  GROUP BY
    1
)
SELECT
  CASE
    WHEN (
      CAST(dt AS DATE) - CAST('2026-01-01' AS DATE)
    ) % 21 < 3
    THEN '开池三天'
    ELSE '其他日期'
  END AS 阶段,
  COUNT(*) AS 天数,
  ROUND(AVG(dau)) AS 日活均值,
  ROUND(AVG(n)) AS 日均抽数
FROM d
JOIN (
  SELECT
    dt,
    COUNT(*) AS n
  FROM dwd_gacha_detail
  GROUP BY
    1
)
  USING (dt)
GROUP BY
  1
ORDER BY
  1;

-- @卡池产出
SELECT
  pool_id AS 期次,
  COUNT(*) AS 抽数,
  COUNT_IF(output_rarity = 5) AS 五星数,
  ROUND(100 * AVG(CAST((
    output_item_id = up_item_id
  ) AS INT)), 3) AS 限定出率
FROM dwd_gacha_detail
JOIN dim_gacha_pool
  USING (pool_id)
GROUP BY
  1
ORDER BY
  1;

-- @付费集中度
SELECT
  payer_segment AS 分层,
  COUNT(*) AS 账号数,
  SUM(total_recharge_rmb) AS 流水,
  ROUND(100 * SUM(total_recharge_rmb) / SUM(SUM(total_recharge_rmb)) OVER (), 2) AS 流水占比
FROM dim_user_info
JOIN dws_user_daily_snapshot
  USING (uid)
WHERE
  dt = '2026-03-25'
GROUP BY
  1
ORDER BY
  1;

-- @高难参与
SELECT
  activity_type AS 玩法,
  COUNT(DISTINCT uid) AS 参与人数,
  COUNT(*) AS 挑战次数,
  ROUND(100 * AVG(CAST((
    result_status = 'COMPLETE'
  ) AS INT)), 2) AS 完成率
FROM dwd_quest_battle_log
GROUP BY
  1
ORDER BY
  1;

-- @每日活跃与收入
WITH a AS (
  SELECT
    dt,
    COUNT(DISTINCT uid) AS n
  FROM dwd_login_log
  ANTI JOIN dwd_risk_blacklist
    USING (uid)
  GROUP BY
    1
), b AS (
  SELECT
    dt,
    SUM(pay_amount) AS rev
  FROM dwd_recharge_order
  ANTI JOIN dwd_risk_blacklist
    USING (uid)
  WHERE
    order_status = 'SUCCESS'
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
