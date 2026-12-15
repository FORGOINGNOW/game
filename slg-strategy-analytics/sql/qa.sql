-- @每日累计付费
WITH t AS (
  SELECT
    uid,
    dt,
    SUM(pay_amount) AS x
  FROM dwd_recharge_order
  WHERE
    order_status = 'SUCCESS'
  GROUP BY ALL
)
SELECT
  uid
FROM dws_user_daily_snapshot
LEFT JOIN t
  USING (uid, dt)
QUALIFY
  cum_recharge_rmb <> SUM(COALESCE(x, 0)) OVER (PARTITION BY uid ORDER BY dt);

-- @日龄
SELECT
  uid
FROM dwd_recharge_order
JOIN dim_user_info
  USING (uid)
WHERE
  days_since_reg <> CAST(dt AS DATE) - CAST(register_dt AS DATE)
  OR days_since_reg < 0;

-- @同服掠夺
SELECT
  battle_id
FROM dwd_pvp_battle_log AS t
JOIN dim_user_info AS b
  ON attacker_uid = b.uid
JOIN dim_user_info AS s
  ON defender_uid = s.uid
WHERE
  attacker_uid = defender_uid
  OR t.server_id <> b.server_id
  OR t.server_id <> s.server_id
  OR (
    is_winner = 0 AND plundered_resources <> 0
  );

-- @同盟容量
SELECT
  alliance_id
FROM dws_user_daily_snapshot
JOIN dim_alliance_info
  USING (alliance_id)
GROUP BY
  alliance_id,
  dt
HAVING
  COUNT(*) > MAX(member_cap);

-- @成长单调
SELECT
  uid
FROM dws_user_daily_snapshot
WINDOW w AS (PARTITION BY uid ORDER BY dt)
QUALIFY
  main_hall_level < LAG(main_hall_level) OVER w
  OR cum_recharge_rmb < LAG(cum_recharge_rmb) OVER w;
