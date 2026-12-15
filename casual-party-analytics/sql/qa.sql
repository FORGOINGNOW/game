-- @免广告特权
SELECT
  uid
FROM dws_user_daily_snapshot
JOIN dwd_ad_impression_log
  USING (uid, dt)
WHERE
  has_no_ad_privilege = 1
  AND (
    ad_type = 'INTERSTITIAL' OR est_revenue_rmb <> 0
  );

-- @收入对账
WITH a AS (
  SELECT
    uid,
    dt,
    SUM(est_revenue_rmb) AS x
  FROM dwd_ad_impression_log
  WHERE
    is_completed = 1
  GROUP BY ALL
), b AS (
  SELECT
    uid,
    dt,
    SUM(pay_amount) AS y
  FROM dwd_iap_order
  WHERE
    order_status = 'SUCCESS'
  GROUP BY ALL
)
SELECT
  uid
FROM dws_user_daily_snapshot
LEFT JOIN a
  USING (uid, dt)
LEFT JOIN b
  USING (uid, dt)
WHERE
  daily_total_rev_rmb <> COALESCE(x, 0) + COALESCE(y, 0);

-- @按序通关
SELECT
  uid
FROM dwd_stage_play_log
JOIN dim_stage_map_config
  USING (map_id)
WHERE
  is_cleared = 1 AND NOT level_seq IS NULL
QUALIFY
  level_seq <> ROW_NUMBER() OVER (PARTITION BY uid ORDER BY start_time)
UNION ALL
SELECT
  uid
FROM dws_user_daily_snapshot
QUALIFY
  max_level_reached < LAG(max_level_reached) OVER (PARTITION BY uid ORDER BY dt);

-- @邀请次序
SELECT
  x.uid
FROM dim_user_info AS x
JOIN dim_user_info AS y
  ON x.inviter_uid = y.uid
WHERE
  x.register_time <= y.register_time;

-- @时长与收入
SELECT
  uid
FROM dwd_login_session_log
WHERE
  session_duration <= 0
UNION ALL
SELECT
  uid
FROM dwd_stage_play_log
WHERE
  duration_sec <= 0
UNION ALL
SELECT
  uid
FROM dwd_ad_impression_log
WHERE
  est_revenue_rmb < 0;
