-- @入场门槛
SELECT
  uid
FROM dwd_raid_player_detail
JOIN dwd_raid_summary
  USING (raid_id)
JOIN dim_map_config
  USING (map_id)
WHERE
  (
    player_role = 'PMC' AND bring_in_value < min_gear_value
  )
  OR (
    player_role = 'SCAV' AND bring_in_value + entry_fee <> 0
  );

-- @失败带出
SELECT
  uid
FROM dwd_raid_player_detail
WHERE
  extract_status <> 'EXTRACTED' AND safebox_slots = 0 AND bring_out_value <> 0;

-- @局内守恒
SELECT
  raid_id
FROM dwd_raid_player_detail
GROUP BY
  1
HAVING
  SUM(pmc_kills) > COUNT_IF(player_role = 'PMC' AND extract_status = 'KIA');

-- @时间
SELECT
  uid
FROM dwd_raid_player_detail
JOIN dwd_raid_summary
  USING (raid_id)
WHERE
  NOT survival_time_sec BETWEEN 0 AND duration_sec;

-- @结算
SELECT
  uid
FROM dwd_raid_player_detail
JOIN dwd_raid_summary
  USING (raid_id)
JOIN dim_map_config
  USING (map_id)
WHERE
  net_profit <> bring_out_value - bring_in_value - ammo_cost_value - entry_fee;
