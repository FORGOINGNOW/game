-- @材料价格变化
SELECT
  server_id AS 区服,
  MEDIAN(total_gold_price) FILTER(WHERE
    dt < '2026-01-08') AS 首周中位价,
  MEDIAN(total_gold_price) FILTER(WHERE
    dt >= '2026-02-05') AS 末周中位价,
  ROUND(
    100 * (
      MEDIAN(total_gold_price) FILTER(WHERE
        dt >= '2026-02-05') / MEDIAN(total_gold_price) FILTER(WHERE
        dt < '2026-01-08') - 1
    ),
    2
  ) AS 涨幅
FROM dwd_auction_trade_log
ANTI JOIN dwd_rmt_risk_log
  USING (trade_id)
GROUP BY
  1
ORDER BY
  1;

-- @帮派与第三十日留存
SELECT
  CASE WHEN guild_id IS NULL THEN '独行' ELSE '入会' END AS 群体,
  COUNT(*) AS 角色数,
  ROUND(100 * COUNT(l.role_id) / COUNT(*), 2) AS 留存率
FROM dws_role_daily_snapshot AS s
ANTI JOIN dwd_studio_bot_pool
  USING (role_id)
LEFT JOIN dwd_login_log AS l
  USING (role_id, dt)
WHERE
  s.dt = '2026-01-31'
GROUP BY
  1
ORDER BY
  1;

-- @团本推进
SELECT
  WEEK(CAST(dt AS DATE)) AS 周次,
  COUNT(DISTINCT instance_id) AS 团数,
  ROUND(AVG(is_cleared) * 100, 2) AS 通关率
FROM dwd_dungeon_raid_log
GROUP BY
  1
ORDER BY
  1;

-- @账号付费
SELECT
  server_id AS 区服,
  COUNT(DISTINCT uid) AS 账号数,
  ROUND(
    100 * COUNT(DISTINCT uid) FILTER(WHERE
      payer_segment <> 'non_payer') / COUNT(DISTINCT uid),
    2
  ) AS 付费率
FROM dim_role_info
ANTI JOIN dwd_studio_bot_pool
  USING (role_id)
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
  JOIN dim_role_info
    USING (role_id, server_id)
  ANTI JOIN dwd_studio_bot_pool
    USING (role_id)
  GROUP BY
    1
), b AS (
  SELECT
    dt,
    SUM(pay_amount) AS rev
  FROM dwd_commerce_order
  ANTI JOIN dwd_studio_bot_pool
    USING (role_id)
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
