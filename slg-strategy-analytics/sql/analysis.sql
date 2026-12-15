-- @渠道回收
SELECT
  dt AS 日期,
  campaign_id AS 渠道,
  COUNT(*) AS 账号数,
  ROUND(AVG(user_cpi_rmb), 2) AS 人均成本,
  ROUND(AVG(cum_recharge_rmb), 2) AS 累计人均流水,
  ROUND(100 * SUM(cum_recharge_rmb) / SUM(user_cpi_rmb), 2) AS 回收率
FROM dws_user_daily_snapshot
JOIN dim_user_info
  USING (uid)
WHERE
  dt IN ('2026-01-30', '2026-03-31')
  AND is_farm_bot_suspect = 0
  AND user_cpi_rmb > 0
GROUP BY
  1,
  2
ORDER BY
  1,
  2;

-- @同盟与留存
SELECT
  CASE WHEN alliance_id IS NULL THEN '散人' ELSE '头部同盟' END AS 组别,
  COUNT(*) AS 人数,
  ROUND(COUNT(l.uid) * 100 / COUNT(*), 2) AS 三十日留存率
FROM dws_user_daily_snapshot AS s
LEFT JOIN dwd_login_log AS l
  USING (uid, dt)
WHERE
  s.dt = '2026-01-31' AND is_farm_bot_suspect = 0
GROUP BY
  1
ORDER BY
  1;

-- @资源号
SELECT
  server_id AS 区服,
  COUNT(DISTINCT defender_uid) AS 风险账号,
  SUM(plundered_resources) AS 资源转移量
FROM dwd_pvp_battle_log
JOIN dwd_farm_bot_pool
  ON defender_uid = uid
GROUP BY
  1
ORDER BY
  1;

-- @累计价值
SELECT
  dt AS 日期,
  ROUND(AVG(cum_recharge_rmb), 2) AS 人均累计流水
FROM dws_user_daily_snapshot
WHERE
  is_farm_bot_suspect = 0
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
  ANTI JOIN dwd_farm_bot_pool
    USING (uid)
  GROUP BY
    1
), b AS (
  SELECT
    dt,
    SUM(pay_amount) AS rev
  FROM dwd_recharge_order
  ANTI JOIN dwd_farm_bot_pool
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
