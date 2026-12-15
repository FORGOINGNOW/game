-- @阵营人数
SELECT
  match_id
FROM dwd_match_summary
LEFT JOIN dwd_match_player_detail
  USING (match_id)
GROUP BY
  1
HAVING
  COUNT(uid) <> 10
  OR COUNT_IF(team_id = 'TEAM_A') <> 5
  OR COUNT_IF(team_id = 'TEAM_B') <> 5;

-- @胜方及击杀守恒
SELECT
  match_id
FROM dwd_match_player_detail
JOIN dwd_match_summary
  USING (match_id)
GROUP BY
  1
HAVING
  BOOL_OR(
    CAST(is_win <> CAST((
      team_id = winner_team
    ) AS INT)
    OR (
      mmr_delta > 0
    ) <> (
      is_win = 1
    ) AS BOOLEAN)
  )
  OR SUM(kills) <> SUM(deaths)
  OR SUM(kills) FILTER(WHERE
    team_id = 'TEAM_A') <> MAX(team_a_score)
  OR SUM(kills) FILTER(WHERE
    team_id = 'TEAM_B') <> MAX(team_b_score);

-- @对局时序
SELECT
  uid
FROM dwd_match_player_detail
JOIN dwd_match_summary
  USING (match_id, dt)
LEFT JOIN dwd_login_log
  USING (uid, dt)
QUALIFY
  LAG(end_time) OVER (PARTITION BY uid ORDER BY start_time) >= start_time
  OR login_time IS NULL
  OR start_time < login_time
  OR end_time > logout_time;

-- @积分变动
SELECT
  uid
FROM dws_user_daily_snapshot
LEFT JOIN (
  SELECT
    uid,
    dt,
    SUM(mmr_delta) AS delta
  FROM dwd_match_player_detail
  GROUP BY ALL
)
  USING (uid, dt)
QUALIFY
  current_mmr <> LAG(current_mmr) OVER (PARTITION BY uid ORDER BY dt) + COALESCE(delta, 0);

-- @数值边界
SELECT
  uid
FROM dwd_match_player_detail
JOIN dwd_match_summary
  USING (match_id)
WHERE
  LEAST(kills, deaths, assists) < 0
  OR duration_sec <= 0
  OR NOT headshot_rate BETWEEN 0 AND 1;
