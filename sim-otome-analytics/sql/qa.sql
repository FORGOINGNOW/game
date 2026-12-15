-- @有效付费
WITH t AS (
  SELECT
    uid,
    dt,
    SUM(pay_amount) AS x
  FROM dwd_commerce_order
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
  cum_pay_rmb <> SUM(COALESCE(x, 0)) OVER (PARTITION BY uid ORDER BY dt);

-- @图鉴与羁绊
SELECT
  uid
FROM dws_user_daily_snapshot
WINDOW w AS (PARTITION BY uid ORDER BY dt)
QUALIFY
  collected_items_cnt < LAG(collected_items_cnt) OVER w
  OR max_bond_level < LAG(max_bond_level) OVER w;

-- @首次唯一
SELECT
  uid
FROM dwd_gacha_collect_log
QUALIFY
  is_new_collection <> CAST((
    ROW_NUMBER() OVER (PARTITION BY uid, obtained_item_id ORDER BY draw_time) = 1
  ) AS INT);

-- @活动保底
SELECT
  uid
FROM dwd_gacha_collect_log
WHERE
  NOT pity_progress BETWEEN 1 AND 70
  OR (
    pity_progress = 70 AND obtained_rarity <> 5
  );

-- @时间金额
SELECT
  uid
FROM dwd_login_log
WHERE
  logout_time < login_time
UNION ALL
SELECT
  uid
FROM dwd_bond_creation_log
WHERE
  duration_sec < 0
UNION ALL
SELECT
  uid
FROM dwd_commerce_order
WHERE
  pay_amount <= 0 AND order_status = 'SUCCESS';
