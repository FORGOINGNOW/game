INSERT INTO dwd_rejects
WITH raw AS (
 SELECT e.*, ROW_NUMBER() OVER (PARTITION BY event_id ORDER BY received_utc,ingest_id) AS seq,
 DATE(TIMESTAMPADD(HOUR,8,event_utc)) AS local_day
 FROM ods_events e
), checked AS (
 SELECT r.*, CASE
 WHEN seq > 1 THEN 'duplicate'
 WHEN p.player_id IS NULL THEN 'unknown_player'
 WHEN local_day < p.cohort OR local_day >= '2026-03-26' OR received_utc < event_utc THEN 'bad_time'
 WHEN kind='session' AND (payload IS NULL OR payload NOT BETWEEN 1 AND 240) THEN 'bad_duration'
 WHEN kind IN ('purchase','refund') AND (payload IS NULL OR payload NOT BETWEEN 1 AND 64800 OR order_id IS NULL) THEN 'bad_money'
 WHEN kind NOT IN ('session','tutorial','story','crash','purchase','refund') THEN 'bad_kind'
 END AS reason
 FROM raw r LEFT JOIN ods_players p ON p.player_id=r.player_id
), purchases AS (
 SELECT order_id, COUNT(*) AS n, MAX(player_id) AS owner, MAX(payload) AS amount,
 MAX(event_utc) AS paid_at FROM checked WHERE reason IS NULL AND kind='purchase' GROUP BY order_id
), refunds AS (
 SELECT c.event_id, ROW_NUMBER() OVER (PARTITION BY c.order_id ORDER BY c.event_utc,c.event_id) AS seq
 FROM checked c JOIN purchases p ON c.order_id=p.order_id
 WHERE c.reason IS NULL AND c.kind='refund' AND p.n=1 AND c.player_id=p.owner
 AND c.payload=p.amount AND c.event_utc>=p.paid_at
)
SELECT c.ingest_id, COALESCE(c.reason, CASE
 WHEN c.kind='purchase' AND p.n<>1 THEN 'duplicate_order'
 WHEN c.kind='refund' AND (f.seq IS NULL OR f.seq<>1) THEN 'invalid_refund'
 END) AS rejection
FROM checked c LEFT JOIN purchases p ON c.order_id=p.order_id
LEFT JOIN refunds f ON f.event_id=c.event_id HAVING rejection IS NOT NULL;

INSERT INTO dwd_events
SELECT e.event_id,e.player_id,e.event_utc,e.received_utc,DATE(TIMESTAMPADD(HOUR,8,e.event_utc)),
 e.kind,e.payload,e.order_id
FROM ods_events e LEFT JOIN dwd_rejects q USING(ingest_id) WHERE q.ingest_id IS NULL;

INSERT INTO dws_player_day
SELECT player_id,biz_date,MAX(kind='session'),
 SUM(CASE WHEN kind='purchase' THEN payload ELSE 0 END),
 SUM(CASE WHEN kind='refund' THEN payload ELSE 0 END)
FROM dwd_events GROUP BY player_id,biz_date;

INSERT INTO ads_daily
SELECT biz_date,SUM(active),SUM(gross_cents>0),SUM(gross_cents),SUM(refund_cents),
 SUM(gross_cents-refund_cents),SUM(gross_cents-refund_cents)/NULLIF(100*SUM(active),0),
 SUM(gross_cents>0)/NULLIF(SUM(active),0)
FROM dws_player_day GROUP BY biz_date;

INSERT INTO ads_cohort
SELECT p.cohort,p.platform,COUNT(*),
 IF(TIMESTAMPADD(DAY,1,p.cohort)<'2026-03-26',SUM(COALESCE(d1.active,0)),NULL),
 IF(TIMESTAMPADD(DAY,7,p.cohort)<'2026-03-26',SUM(COALESCE(d7.active,0)),NULL)
FROM ods_players p
LEFT JOIN dws_player_day d1 ON d1.player_id=p.player_id AND d1.biz_date=TIMESTAMPADD(DAY,1,p.cohort)
LEFT JOIN dws_player_day d7 ON d7.player_id=p.player_id AND d7.biz_date=TIMESTAMPADD(DAY,7,p.cohort)
GROUP BY p.cohort,p.platform;
