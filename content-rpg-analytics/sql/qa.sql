-- @逐笔余额
SELECT
  uid
FROM dwd_resource_flow
QUALIFY
  before_balance <> LAG(after_balance, 1, 0) OVER (PARTITION BY uid, item_id ORDER BY event_time)
  OR after_balance < 0
  OR after_balance - before_balance <> CASE WHEN change_type = 'IN' THEN 1 ELSE -1 END * change_amount;

-- @每日对账
WITH t AS (
  SELECT
    uid,
    dt,
    SUM(CASE WHEN item_id = 101 THEN after_balance - before_balance ELSE 0 END) AS g,
    SUM(CASE WHEN item_id = 102 THEN after_balance - before_balance ELSE 0 END) AS p
  FROM dwd_resource_flow
  GROUP BY ALL
)
SELECT
  uid
FROM dws_user_daily_snapshot
LEFT JOIN t
  USING (uid, dt)
WINDOW w AS (PARTITION BY uid ORDER BY dt)
QUALIFY
  free_gem_balance <> SUM(g) OVER w OR paid_gem_balance <> SUM(p) OVER w;

-- @保底状态
SELECT
  uid
FROM dwd_gacha_detail
JOIN dim_gacha_pool
  USING (pool_id)
WINDOW w AS (PARTITION BY uid ORDER BY gacha_time)
QUALIFY
  NOT pity_count BETWEEN 1 AND 90
  OR (
    pity_count = 90 AND output_rarity <> 5
  )
  OR (
    is_guaranteed = 1 AND output_rarity = 5 AND output_item_id <> up_item_id
  )
  OR pity_count <> LAG(CASE WHEN output_rarity = 5 THEN 1 ELSE pity_count + 1 END, 1, 1) OVER w;

-- @注册时序
SELECT
  uid
FROM dwd_login_log
JOIN dim_user_info
  USING (uid)
WHERE
  login_time < register_time OR logout_time < login_time
UNION ALL
SELECT
  uid
FROM dwd_recharge_order
JOIN dim_user_info
  USING (uid)
WHERE
  pay_time < register_time;

-- @首充一致
SELECT
  uid
FROM dim_user_info
LEFT JOIN (
  SELECT
    uid,
    MIN(pay_time) AS t
  FROM dwd_recharge_order
  WHERE
    order_status = 'SUCCESS'
  GROUP BY
    1
)
  USING (uid)
WHERE
  first_pay_time IS DISTINCT FROM t;
