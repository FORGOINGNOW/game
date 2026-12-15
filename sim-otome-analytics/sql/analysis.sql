-- @主推偏好与付费
SELECT
  CASE WHEN fav_character_id = target_char_id THEN '偏好匹配' ELSE '其他' END AS 人群,
  COUNT(*) AS 活跃人日,
  ROUND(AVG(daily_bond_actions), 2) AS 人均互动,
  ROUND(100 * AVG(CAST((
    daily_pay_rmb > 0
  ) AS INT)), 2) AS 付费人日占比
FROM dws_user_daily_snapshot
JOIN dwd_login_log
  USING (uid, dt)
JOIN dim_event_campaign
  ON login_time BETWEEN start_time AND end_time
WHERE
  target_char_id > 0
GROUP BY
  1
ORDER BY
  1;

-- @活动营收
SELECT
  campaign_type AS 活动,
  COUNT(DISTINCT uid) AS 付费人数,
  SUM(pay_amount) AS 有效流水
FROM dwd_commerce_order
JOIN dim_event_campaign
  USING (campaign_id)
WHERE
  order_status = 'SUCCESS'
GROUP BY
  1
ORDER BY
  1;

-- @图鉴进展
SELECT
  campaign_id AS 活动,
  COUNT(*) AS 抽数,
  ROUND(AVG(is_new_collection) * 100, 2) AS 新解锁占比
FROM dwd_gacha_collect_log
GROUP BY
  1
ORDER BY
  1;

-- @互动体验
SELECT
  action_type AS 玩法,
  COUNT(*) AS 次数,
  MEDIAN(duration_sec) AS 中位时长秒,
  ROUND(AVG(is_completed_or_shared) * 100, 2) AS 完成或分享率
FROM dwd_bond_creation_log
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
