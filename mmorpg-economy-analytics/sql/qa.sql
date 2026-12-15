-- @流水连续
SELECT
  role_id
FROM dwd_currency_flow
QUALIFY
  LAG(after_balance) OVER (PARTITION BY role_id, currency_type ORDER BY event_time) <> before_balance
  OR after_balance < 0
  OR after_balance <> before_balance + CASE WHEN change_type = 'IN' THEN 1 ELSE -1 END * change_amount;

-- @同服交易及税
SELECT
  trade_id
FROM dwd_auction_trade_log AS t
JOIN dim_role_info AS b
  ON buyer_role_id = b.role_id
JOIN dim_role_info AS s
  ON seller_role_id = s.role_id
WHERE
  buyer_role_id = seller_role_id
  OR system_tax_gold < 0
  OR system_tax_gold >= total_gold_price
  OR b.server_id <> t.server_id
  OR s.server_id <> t.server_id;

-- @每日余额
WITH f AS (
  SELECT
    role_id,
    dt,
    SUM(after_balance - before_balance) AS x
  FROM dwd_currency_flow
  GROUP BY ALL
)
SELECT
  role_id
FROM dws_role_daily_snapshot
LEFT JOIN f
  USING (role_id, dt)
QUALIFY
  unbound_gold_balance <> SUM(COALESCE(x, 0)) OVER (PARTITION BY role_id ORDER BY dt);

-- @团队阵容及分红
SELECT
  instance_id
FROM dwd_dungeon_raid_log
JOIN dim_role_info
  USING (role_id, server_id)
GROUP BY
  1
HAVING
  COUNT(*) <> 12
  OR COUNT_IF(role_type = 'TANK') <> 2
  OR COUNT_IF(role_type = 'HEALER') <> 2
  OR MIN(is_cleared) <> MAX(is_cleared)
  OR MIN(wipe_count) <> MAX(wipe_count)
  OR (
    MIN(is_cleared) = 0 AND SUM(auction_dividend_gold) <> 0
  );

-- @等级战力
SELECT
  role_id
FROM dws_role_daily_snapshot
QUALIFY
  role_level < 1
  OR combat_power <= 0
  OR role_level < LAG(role_level) OVER (PARTITION BY role_id ORDER BY dt);
