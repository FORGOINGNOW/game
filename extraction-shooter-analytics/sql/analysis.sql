-- @区域收益与尾部损失
SELECT
  map_name AS 区域,
  COUNT(*) AS 参与人次,
  ROUND(100 * AVG(CAST((
    extract_status = 'EXTRACTED'
  ) AS INT)), 2) AS 撤离率,
  ROUND(AVG(net_profit)) AS 平均净收益,
  MEDIAN(net_profit) AS 中位净收益,
  QUANTILE_DISC(net_profit, 0.1) AS 收益P10
FROM dwd_raid_player_detail
JOIN dwd_raid_summary
  USING (raid_id)
JOIN dim_map_config
  USING (map_id)
WHERE
  player_role = 'PMC'
GROUP BY
  1
ORDER BY
  1;

-- @失败后次日回访
WITH t AS (
  SELECT
    *,
    LEAD(daily_raids) OVER (PARTITION BY uid ORDER BY dt) AS n
  FROM dws_user_daily_snapshot
)
SELECT
  CASE WHEN extract_fail_streak >= 4 THEN '连续失败四次以上' ELSE '其他' END AS 分组,
  COUNT(*) AS 玩家日,
  ROUND(AVG(n) * 100, 2) AS 次日回访率
FROM t
WHERE
  daily_raids > 0 AND NOT n IS NULL
GROUP BY
  1
ORDER BY
  1;

-- @安全箱缓冲
SELECT
  safebox_slots AS 格数,
  COUNT(*) AS 失败人次,
  ROUND(AVG(bring_out_value)) AS 平均保留价值
FROM dwd_raid_player_detail
WHERE
  extract_status = 'KIA' AND player_role = 'PMC'
GROUP BY
  1
ORDER BY
  1;

-- @市场异常
SELECT
  '正常' AS 类别,
  COUNT(*) AS 笔数,
  MEDIAN(unit_price) AS 单价中位数,
  SUM(tax_fee) AS 回收税
FROM dwd_market_trade_log
UNION ALL
SELECT
  '隔离',
  COUNT(*),
  MEDIAN(unit_price),
  SUM(tax_fee)
FROM dwd_rmt_risk_log;

-- @每日活跃与收入
WITH a AS (
  SELECT
    dt,
    COUNT(DISTINCT uid) AS n
  FROM dwd_login_log
  GROUP BY
    1
), b AS (
  SELECT
    dt,
    SUM(pay_amount) AS rev
  FROM dwd_commerce_order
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
