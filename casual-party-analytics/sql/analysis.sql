-- @首次挑战表现
SELECT
  CASE WHEN is_monetization_gate = 1 THEN '每十关' ELSE '其余关卡' END AS 分组,
  COUNT(*) AS 尝试次数,
  ROUND(AVG(is_cleared) * 100, 2) AS 通过率,
  ROUND(AVG(used_ad_revive) * 100, 2) AS 复活率
FROM dwd_stage_play_log
JOIN dim_stage_map_config
  USING (map_id)
WHERE
  NOT level_seq IS NULL AND attempt_num = 1
GROUP BY
  1
ORDER BY
  1;

-- @广告疲劳
SELECT
  CASE WHEN daily_interstitial_count > 12 THEN '超过十二次' ELSE '至多十二次' END AS 当日插屏,
  COUNT(*) AS 活跃人日,
  ROUND(100 * AVG(CAST((
    exit_trigger = 'AFTER_AD'
  ) AS INT)), 2) AS 广告后退出率
FROM dws_user_daily_snapshot
JOIN dwd_login_session_log
  USING (uid, dt)
WHERE
  has_no_ad_privilege = 0
GROUP BY
  1
ORDER BY
  1;

-- @分来源前三日收入
SELECT
  source_type AS 来源,
  COUNT(DISTINCT uid) AS 人数,
  ROUND(SUM(daily_iaa_rev_rmb), 2) AS 广告,
  ROUND(SUM(daily_iap_rev_rmb), 2) AS 内购,
  ROUND(SUM(daily_total_rev_rmb) / COUNT(DISTINCT uid), 3) AS 人均收入
FROM dws_user_daily_snapshot
JOIN dim_user_info
  USING (uid)
WHERE
  CAST(dt AS DATE) - CAST(register_dt AS DATE) < 3
GROUP BY
  1
ORDER BY
  1;

-- @地图生态
SELECT
  map_source AS 来源,
  COUNT(DISTINCT uid) AS 参与人数,
  COUNT(*) AS 人次,
  SUM(is_liked) AS 有效点赞
FROM dwd_stage_play_log
JOIN dim_stage_map_config
  USING (map_id)
GROUP BY
  1
ORDER BY
  1;

-- @每日活跃与收入
WITH a AS (
  SELECT
    dt,
    COUNT(DISTINCT uid) AS n
  FROM dwd_login_session_log
  ANTI JOIN dwd_ad_fraud_log
    USING (uid, dt)
  GROUP BY
    1
), b AS (
  SELECT
    dt,
    SUM(daily_total_rev_rmb) AS rev
  FROM dws_user_daily_snapshot
  WHERE
    is_ad_bot_suspect = 0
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
