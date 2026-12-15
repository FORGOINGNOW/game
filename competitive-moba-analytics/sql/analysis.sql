-- @连败后的次日参赛
WITH t AS (
  SELECT
    *,
    LEAD(daily_matches) OVER (PARTITION BY uid ORDER BY dt) AS n
  FROM dws_user_daily_snapshot
  ANTI JOIN dwd_anticheat_suspects
    USING (uid)
)
SELECT
  CASE WHEN current_streak <= -4 THEN '连败至少四局' ELSE '其他' END AS 分组,
  COUNT(*) AS 玩家日,
  ROUND(100 * AVG(n), 2) AS 次日参赛率
FROM t
WHERE
  daily_matches > 0 AND NOT n IS NULL
GROUP BY
  1
ORDER BY
  1;

-- @英雄分段
SELECT
  hero_or_weapon_id AS 英雄,
  CASE WHEN pre_match_mmr >= 1800 THEN '高分' ELSE '普通' END AS 分段,
  COUNT(*) AS 场次,
  ROUND(AVG(is_win) * 100, 2) AS 胜率
FROM dwd_match_player_detail
ANTI JOIN dwd_anticheat_suspects
  USING (uid)
GROUP BY ALL
ORDER BY
  1,
  2;

-- @排队和碾压
SELECT
  season_id AS 赛季,
  party_size AS 队伍人数,
  MEDIAN(queue_wait_sec) AS 等待中位秒,
  QUANTILE_DISC(queue_wait_sec, 0.9) AS 等待P90秒,
  ROUND(AVG(is_stomp_match) * 100, 2) AS 碾压占比
FROM dwd_match_player_detail
JOIN dwd_match_summary
  USING (match_id)
GROUP BY ALL
ORDER BY
  1,
  2;

-- @战令与外观
SELECT
  season_id AS 赛季,
  entity_name AS 商品,
  COUNT(DISTINCT uid) AS 买家,
  SUM(pay_amount) AS 金额
FROM dwd_commerce_order
JOIN dim_entity_config
  USING (entity_id)
WHERE
  order_status = 'SUCCESS'
GROUP BY ALL
ORDER BY
  1,
  2;

-- @每日活跃与收入
WITH a AS (
  SELECT
    dt,
    COUNT(DISTINCT uid) AS n
  FROM dwd_login_log
  ANTI JOIN dwd_anticheat_suspects
    USING (uid)
  GROUP BY
    1
), b AS (
  SELECT
    dt,
    SUM(pay_amount) AS rev
  FROM dwd_commerce_order
  ANTI JOIN dwd_anticheat_suspects
    USING (uid)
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
