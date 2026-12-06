INSERT INTO dws_user_daily_snapshot
WITH RECURSIVE calendar(dt) AS (
 SELECT MIN(start_dt) FROM dim_version UNION ALL SELECT dt+INTERVAL 1 DAY FROM calendar WHERE dt<(SELECT MAX(end_dt) FROM dim_version)
), login_day AS (
 SELECT uid,dt,SUM(session_duration) AS seconds FROM dwd_login_log GROUP BY uid,dt
), cash AS (
 SELECT uid,dt,SUM(pay_amount) AS amount FROM dwd_recharge_order WHERE order_status='SUCCESS' GROUP BY uid,dt
), asset AS (
 SELECT uid,dt,SUM(IF(item_id=101,IF(change_type='IN',change_amount,-change_amount),0)) AS free,
 SUM(IF(item_id=102,IF(change_type='IN',change_amount,-change_amount),0)) AS paid
 FROM dwd_resource_flow WHERE item_id IN (101,102) GROUP BY uid,dt
)
SELECT u.uid,LEAST(60,1+SUM(l.uid IS NOT NULL) OVER (PARTITION BY u.uid ORDER BY c.dt)),
 SUM(COALESCE(a.free,0)) OVER (PARTITION BY u.uid ORDER BY c.dt),
 SUM(COALESCE(a.paid,0)) OVER (PARTITION BY u.uid ORDER BY c.dt),
 SUM(COALESCE(m.amount,0)) OVER (PARTITION BY u.uid ORDER BY c.dt),
 COALESCE(l.seconds,0),l.uid IS NOT NULL,c.dt
FROM dim_user_info u JOIN calendar c ON c.dt>=u.register_dt
LEFT JOIN login_day l ON l.uid=u.uid AND l.dt=c.dt
LEFT JOIN cash m ON m.uid=u.uid AND m.dt=c.dt
LEFT JOIN asset a ON a.uid=u.uid AND a.dt=c.dt;

INSERT INTO dws_user_character_snapshot
WITH acquires AS (
 SELECT uid,output_item_id AS cid,dt,MIN(gacha_time) AS acquired,COUNT(*) AS n
 FROM dwd_gacha_detail g JOIN dim_item_config i ON i.item_id=g.output_item_id
 WHERE i.category='character' GROUP BY uid,output_item_id,dt
 UNION ALL SELECT uid,1001,register_dt,register_time,1 FROM dim_user_info
), firsts AS (
 SELECT uid,cid,MIN(acquired) AS acquired FROM acquires GROUP BY uid,cid
), upgraded AS (
 SELECT uid,CAST(SUBSTRING(stage_id,8) AS UNSIGNED) AS cid,MIN(dt) AS upgrade_dt
 FROM dwd_quest_battle_log WHERE stage_id LIKE 'ASCEND_%' AND result_status='COMPLETE'
 GROUP BY uid,cid
)
SELECT f.uid,f.cid,f.acquired,IF(q.upgrade_dt<=s.dt,70,1),IF(q.upgrade_dt<=s.dt,5,0),
 LEAST(6,SUM(COALESCE(a.n,0)) OVER(PARTITION BY f.uid,f.cid ORDER BY s.dt)-1),s.dt
FROM firsts f JOIN dws_user_daily_snapshot s ON s.uid=f.uid AND s.dt>=DATE(f.acquired)
LEFT JOIN acquires a ON a.uid=f.uid AND a.cid=f.cid AND a.dt=s.dt
LEFT JOIN upgraded q ON q.uid=f.uid AND q.cid=f.cid;

INSERT INTO ads_daily
WITH active AS (SELECT dt,SUM(is_active_today) AS dau FROM dws_user_daily_snapshot GROUP BY dt),
cash AS (SELECT dt,SUM(pay_amount) AS revenue,COUNT(DISTINCT uid) AS payers FROM dwd_recharge_order WHERE order_status='SUCCESS' GROUP BY dt),
draws AS (SELECT dt,COUNT(*) AS draws,SUM(currency_source='free') AS free,SUM(output_rarity=5) AS five FROM dwd_gacha_detail GROUP BY dt)
SELECT active.dt,dau,COALESCE(revenue,0),COALESCE(payers,0),COALESCE(draws,0),COALESCE(free,0),COALESCE(five,0)
FROM active LEFT JOIN cash USING(dt) LEFT JOIN draws USING(dt);

INSERT INTO ads_pool
WITH revenue AS (
 SELECT o.pool_id,COUNT(*) AS orders,SUM(pay_amount) AS amount,SUM(IF(pay_time<p.start_time+INTERVAL 72 HOUR,pay_amount,0)) AS first_amount
 FROM dwd_recharge_order o JOIN dim_gacha_pool p USING(pool_id) WHERE order_status='SUCCESS' GROUP BY o.pool_id
), draws AS (
 SELECT g.pool_id,COUNT(*) AS n,SUM(gacha_time<p.start_time+INTERVAL 72 HOUR) AS first_n
 FROM dwd_gacha_detail g JOIN dim_gacha_pool p USING(pool_id) GROUP BY g.pool_id
)
SELECT p.pool_id,COALESCE(r.orders,0),COALESCE(r.amount,0),COALESCE(d.n,0),
 r.first_amount/NULLIF(r.amount,0),d.first_n/NULLIF(d.n,0)
FROM dim_gacha_pool p LEFT JOIN revenue r USING(pool_id) LEFT JOIN draws d USING(pool_id);

INSERT INTO ads_retention
SELECT u.register_dt,COUNT(*),
 IF(u.register_dt+INTERVAL 1 DAY<=(SELECT MAX(end_dt) FROM dim_version),SUM(COALESCE(d1.is_active_today,0)),NULL),
 IF(u.register_dt+INTERVAL 7 DAY<=(SELECT MAX(end_dt) FROM dim_version),SUM(COALESCE(d7.is_active_today,0)),NULL),
 IF(u.register_dt+INTERVAL 30 DAY<=(SELECT MAX(end_dt) FROM dim_version),SUM(COALESCE(d30.is_active_today,0)),NULL)
FROM dim_user_info u
LEFT JOIN dws_user_daily_snapshot d1 ON d1.uid=u.uid AND d1.dt=u.register_dt+INTERVAL 1 DAY
LEFT JOIN dws_user_daily_snapshot d7 ON d7.uid=u.uid AND d7.dt=u.register_dt+INTERVAL 7 DAY
LEFT JOIN dws_user_daily_snapshot d30 ON d30.uid=u.uid AND d30.dt=u.register_dt+INTERVAL 30 DAY
GROUP BY u.register_dt;
