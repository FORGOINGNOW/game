"""Fail-closed warehouse release checks and KPI extraction."""
from rpg_schema import FACT


def rows(cur, sql):
    cur.execute(sql)
    names=[c[0] for c in cur.description]
    return [{k:(str(v) if hasattr(v,"isoformat") else float(v) if hasattr(v,"as_tuple") else v)
             for k,v in zip(names,row)} for row in cur.fetchall()]


def scalar(cur,sql):
    cur.execute(sql)
    return cur.fetchone()[0]


def validate(cur):
    checks={}
    counts={t:scalar(cur,f"SELECT COUNT(*) FROM {t}") for t in
            ["dim_user_info","dim_item_config","dim_gacha_pool","dws_user_daily_snapshot",
             "dws_user_character_snapshot","dwd_rejects","dwd_risk_blacklist","ads_daily","ads_pool","ads_retention"]}
    duplicates=orphans=timing=0
    clock=("login_time","pay_time","gacha_time","event_time","start_time","event_time")
    for (name,(key,_)),event in zip(FACT.items(),clock):
        table=f"dwd_{name}"
        counts[table]=scalar(cur,f"SELECT COUNT(*) FROM {table}")
        n=counts[table]
        raw=scalar(cur,f"SELECT COUNT(*) FROM ods_{name}")
        rejected=scalar(cur,f"SELECT COUNT(*) FROM dwd_rejects WHERE source_table='{name}'")
        if n+rejected!=raw:
            raise RuntimeError(f"ODS reconciliation failed for {name}")
        counts["ods_"+name]=raw
        duplicates+=n-scalar(cur,f"SELECT COUNT(DISTINCT {key}) FROM {table}")
        orphans+=scalar(cur,f"SELECT COUNT(*) FROM {table} f LEFT JOIN dim_user_info u USING(uid) WHERE u.uid IS NULL")
        timing+=scalar(cur,f"SELECT COUNT(*) FROM {table} f JOIN dim_user_info u USING(uid) WHERE f.{event}<u.register_time OR f.dt<>DATE(f.{event})")
    checks["primary_key_violations"]=duplicates
    checks["foreign_key_violations"]=orphans+scalar(cur,"""
       SELECT (SELECT COUNT(*) FROM dwd_gacha_detail g LEFT JOIN dim_gacha_pool p USING(pool_id)
          LEFT JOIN dim_item_config i ON i.item_id=g.output_item_id
          LEFT JOIN dim_item_config c ON c.item_id=g.cost_item_id
          WHERE p.pool_id IS NULL OR i.item_id IS NULL OR c.item_id IS NULL)
       +(SELECT COUNT(*) FROM dwd_resource_flow f LEFT JOIN dim_item_config i USING(item_id) WHERE i.item_id IS NULL)
       +(SELECT COUNT(*) FROM dim_gacha_pool p LEFT JOIN dim_item_config i ON i.item_id=p.up_item_id WHERE i.item_id IS NULL)
       +(SELECT COUNT(*) FROM dwd_recharge_order o LEFT JOIN dim_gacha_pool p USING(pool_id) WHERE p.pool_id IS NULL)""")
    checks["ledger_chain_violations"]=scalar(cur,"""
       SELECT COUNT(*) FROM (
         SELECT f.*,LAG(after_balance,1,0) OVER(PARTITION BY uid,item_id ORDER BY event_time,flow_id) AS prior
         FROM dwd_resource_flow f
       ) z WHERE before_balance<>prior OR after_balance<0 OR before_balance<0 OR change_amount<=0
          OR after_balance<>before_balance+IF(change_type='IN',change_amount,-change_amount)""")
    checks["snapshot_balance_violations"]=scalar(cur,"""
       WITH eligible AS (SELECT DISTINCT uid FROM dws_user_daily_snapshot WHERE is_active_today=1),
       sample AS (SELECT uid FROM eligible ORDER BY SHA2(CONCAT('942:',uid),256) LIMIT 1000),
       ranked AS (SELECT f.uid,f.dt,f.after_balance,ROW_NUMBER() OVER
          (PARTITION BY f.uid,f.dt ORDER BY f.event_time DESC,f.flow_id DESC) AS seq
          FROM dwd_resource_flow f JOIN sample USING(uid) WHERE f.item_id=101),
       daily_last AS (SELECT uid,dt,after_balance FROM ranked WHERE seq=1),
       observed AS (SELECT s.*,MAX(f.dt) OVER(PARTITION BY s.uid ORDER BY s.dt) AS last_flow_day
          FROM dws_user_daily_snapshot s JOIN sample USING(uid)
          LEFT JOIN daily_last f ON f.uid=s.uid AND f.dt=s.dt)
       SELECT COUNT(*) FROM observed o LEFT JOIN daily_last d ON d.uid=o.uid AND d.dt=o.last_flow_day
       WHERE o.free_gem_balance<>COALESCE(d.after_balance,0)""")
    checks["pity_violations"]=scalar(cur,"""
       WITH seq AS (
        SELECT g.*,p.up_item_id,
         LAG(g.pity_count) OVER w AS previous_pity,LAG(g.output_rarity) OVER w AS previous_rarity,
         LAG(g.output_item_id=p.up_item_id) OVER w AS previous_featured,
         LAG(g.is_guaranteed) OVER w AS previous_guarantee
        FROM dwd_gacha_detail g JOIN dim_gacha_pool p USING(pool_id)
        WINDOW w AS (PARTITION BY uid,pool_type ORDER BY gacha_time,gacha_id)
       )
       SELECT COUNT(*) FROM seq WHERE pity_count NOT BETWEEN 1 AND 90 OR (pity_count=90 AND output_rarity<>5)
        OR pity_count<>IF(previous_rarity IS NULL OR previous_rarity=5,1,previous_pity+1)
        OR is_guaranteed<>IF(previous_rarity=5,1-previous_featured,COALESCE(previous_guarantee,0))
        OR (is_guaranteed=1 AND output_rarity=5 AND output_item_id<>up_item_id)""")
    checks["timing_violations"]=timing+scalar(cur,"""
       SELECT (SELECT COUNT(*) FROM dwd_login_log WHERE logout_time<login_time OR session_duration<>TIMESTAMPDIFF(SECOND,login_time,logout_time))
        +(SELECT COUNT(*) FROM dwd_quest_battle_log WHERE end_time<start_time)
        +(SELECT COUNT(*) FROM dwd_gacha_detail g JOIN dim_gacha_pool p USING(pool_id) WHERE gacha_time<start_time OR gacha_time>=end_time)""")
    checks["first_pay_violations"]=scalar(cur,"""
        SELECT COUNT(*) FROM dim_user_info u LEFT JOIN
        (SELECT uid,MIN(pay_time) AS first_pay,SUM(pay_amount) AS total FROM dwd_recharge_order WHERE order_status='SUCCESS' GROUP BY uid) o USING(uid)
        WHERE NOT(u.first_pay_time <=> o.first_pay) OR u.payer_segment<>CASE
        WHEN total IS NULL THEN 'non_payer' WHEN total<99 THEN 'minnow' WHEN total<1000 THEN 'dolphin' ELSE 'whale' END""")
    checks["recharge_reconciliation_violations"]=scalar(cur,"""
       SELECT COUNT(*) FROM (
        SELECT o.order_id FROM dwd_recharge_order o LEFT JOIN dwd_resource_flow f
        ON f.ref_id=o.order_id AND f.reason_code='RECHARGE' AND f.item_id=102 AND f.change_type='IN'
           AND f.uid=o.uid AND f.event_time>=o.pay_time
        WHERE o.order_status='SUCCESS' GROUP BY o.order_id,o.pay_amount
        HAVING COUNT(f.flow_id)<>1 OR SUM(f.change_amount)<>10*o.pay_amount
       ) z""")
    checks["draw_reconciliation_violations"]=scalar(cur,"""
       WITH spends AS (SELECT ref_id,COUNT(*) AS n FROM dwd_resource_flow
         WHERE item_id=201 AND change_type='OUT' AND reason_code='GACHA_DRAW' GROUP BY ref_id),
       batches AS (SELECT ref_id,SUM(item_id=201 AND change_type='IN' AND change_amount=10) AS tickets,
         SUM(item_id IN (101,102) AND change_type='OUT' AND change_amount=1600) AS gems
         FROM dwd_resource_flow WHERE reason_code='GACHA_EXCHANGE' GROUP BY ref_id)
       SELECT (SELECT COUNT(*) FROM dwd_gacha_detail g LEFT JOIN spends s ON g.gacha_id=s.ref_id WHERE COALESCE(s.n,0)<>1)
       +(SELECT COUNT(*) FROM (SELECT batch_id FROM dwd_gacha_detail g LEFT JOIN batches b ON g.batch_id=b.ref_id
         GROUP BY batch_id,b.tickets,b.gems HAVING COUNT(*)<>10 OR COUNT(DISTINCT draw_index)<>10 OR COALESCE(b.tickets,0)<>1 OR COALESCE(b.gems,0)<>1) q)""")
    checks["lineup_violations"]=scalar(cur,"""
       SELECT COUNT(*) FROM dwd_quest_battle_log q
       JOIN JSON_TABLE(q.lineup_char_ids,'$[*]' COLUMNS(cid INT PATH '$')) j
       LEFT JOIN dws_user_character_snapshot s ON s.uid=q.uid AND s.character_id=j.cid AND s.dt=q.dt-INTERVAL 1 DAY
       WHERE j.cid<>1001 AND s.uid IS NULL""")
    if any(checks.values()) or counts["dim_user_info"]<1000 or not all(counts["dwd_"+t] for t in FACT):
        raise RuntimeError(f"Warehouse release checks failed: {checks}")
    return {"counts":counts,"qa":checks,
            "risk":rows(cur,"SELECT reason,COUNT(*) AS accounts FROM dwd_risk_blacklist GROUP BY reason"),
            "repairs":scalar(cur,"SELECT COUNT(*) FROM dwd_login_log WHERE is_truncated=1"),
            "segments":rows(cur,"SELECT payer_segment,COUNT(*) AS users FROM dim_user_info GROUP BY payer_segment"),
            "funnel":rows(cur,"SELECT stage,COUNT(DISTINCT uid) AS users FROM dwd_onboarding GROUP BY stage"),
            "daily":rows(cur,"SELECT * FROM ads_daily ORDER BY dt"),
            "pools":rows(cur,"SELECT a.*,p.pool_name,p.pool_type FROM ads_pool a JOIN dim_gacha_pool p USING(pool_id) ORDER BY pool_id"),
            "retention":rows(cur,"SELECT * FROM ads_retention ORDER BY register_dt"),
            "economy":rows(cur,"""SELECT v.version_id,SUM(IF(change_type='IN',change_amount,0)) AS produced,
             SUM(IF(change_type='OUT',change_amount,0)) AS spent FROM dwd_resource_flow JOIN dim_version v ON dt BETWEEN start_dt AND end_dt
             WHERE item_id=101 GROUP BY v.version_id"""),
            "abyss":rows(cur,"""SELECT stage_id,COUNT(*) AS attempts,COUNT(DISTINCT uid) AS players,
             COUNT(DISTINCT IF(star_earned=3,uid,NULL)) AS full_star_users,
             SUM(CASE WHEN MOD(DATEDIFF(dt,'2026-01-01'),14)>=12 THEN 1 ELSE 0 END) AS last_48h,
             AVG(retry_count) AS mean_retries FROM dwd_quest_battle_log WHERE activity_type='ABYSS' GROUP BY stage_id"""),
            "abyss_characters":rows(cur,"""SELECT stage_id,j.cid AS character_id,COUNT(*) AS appearances
             FROM dwd_quest_battle_log q JOIN JSON_TABLE(q.lineup_char_ids,'$[*]' COLUMNS(cid INT PATH '$')) j
             WHERE activity_type='ABYSS' GROUP BY stage_id,j.cid ORDER BY stage_id,appearances DESC"""),
            "content":rows(cur,"""SELECT stage_id,COUNT(DISTINCT uid) AS players,AVG(DATEDIFF(dt,u.register_dt)) AS mean_account_age
             FROM dwd_quest_battle_log q JOIN dim_user_info u USING(uid) WHERE activity_type IN ('MAIN_QUEST','SIDE_QUEST')
             GROUP BY stage_id"""),
            "version_pur":rows(cur,"""WITH act AS (
              SELECT v.version_id,COUNT(DISTINCT uid) AS active_users
              FROM dim_version v JOIN dws_user_daily_snapshot s ON s.dt BETWEEN v.start_dt AND v.end_dt
              WHERE s.is_active_today=1 GROUP BY v.version_id
            ), pay AS (
              SELECT v.version_id,COUNT(DISTINCT uid) AS payers
              FROM dim_version v JOIN dwd_recharge_order o ON o.dt BETWEEN v.start_dt AND v.end_dt
              WHERE o.order_status='SUCCESS' GROUP BY v.version_id
            )
            SELECT version_id,active_users,COALESCE(payers,0) AS payers,
              COALESCE(payers,0)/active_users AS pur FROM act LEFT JOIN pay USING(version_id) ORDER BY version_id"""),
            "monthly_arppu":rows(cur,"""SELECT DATE_FORMAT(dt,'%Y-%m') AS calendar_month,
              COUNT(DISTINCT uid) AS payers,SUM(pay_amount) AS gross_rmb,
              SUM(pay_amount)/COUNT(DISTINCT uid) AS arppu
              FROM dwd_recharge_order WHERE order_status='SUCCESS' AND dt<'2026-03-01' GROUP BY 1"""),
            "growth":rows(cur,"""WITH firsts AS (SELECT g.uid,g.output_item_id AS cid,MIN(g.dt) AS obtained
             FROM dwd_gacha_detail g JOIN dim_gacha_pool p USING(pool_id) WHERE p.pool_type='limited_char' AND g.output_item_id=p.up_item_id
             GROUP BY g.uid,g.output_item_id)
             SELECT cid,COUNT(*) AS eligible,SUM(s.char_level>=70) AS upgraded FROM firsts f JOIN dws_user_character_snapshot s
             ON s.uid=f.uid AND s.character_id=f.cid AND s.dt=f.obtained+INTERVAL 7 DAY GROUP BY cid""")}
