-- daily by platform and calendar-day age, using warehouse session validity
SELECT d.biz_date,p.platform,
 CASE WHEN d.biz_date=p.cohort THEN 'new'
      WHEN DATEDIFF(d.biz_date,p.cohort)<=7 THEN 'd1_7' ELSE 'd8_plus' END AS tenure,
 SUM(d.active) AS active,SUM(d.gross_cents) AS gross,SUM(d.refund_cents) AS refunds
FROM dws_player_day d JOIN ods_players p USING(player_id)
GROUP BY d.biz_date,p.platform,tenure;

-- player activity days (weekly distinct counts and observable reactivation)
SELECT player_id,biz_date FROM dws_player_day WHERE active=1;

-- registrations, day-zero touchpoints and exact return maturity
WITH d0 AS (
 SELECT e.player_id,MAX(e.kind='tutorial') AS tutorial,MAX(e.kind='story') AS story,
 MAX(e.kind='crash') AS crash
 FROM dwd_events e JOIN ods_players p USING(player_id) WHERE e.biz_date=p.cohort GROUP BY e.player_id
)
SELECT p.player_id,p.cohort,p.platform,p.channel,COALESCE(d0.tutorial,0) AS tutorial,
 COALESCE(d0.story,0) AS story,COALESCE(d0.crash,0) AS crash,
 IF(TIMESTAMPADD(DAY,7,p.cohort)<'2026-03-26',COALESCE(d7.active,0),NULL) AS d7,
 IF(TIMESTAMPADD(DAY,14,p.cohort)<'2026-03-26',COALESCE(d14.active,0),NULL) AS d14
FROM ods_players p LEFT JOIN d0 USING(player_id)
LEFT JOIN dws_player_day d7 ON d7.player_id=p.player_id AND d7.biz_date=TIMESTAMPADD(DAY,7,p.cohort)
LEFT JOIN dws_player_day d14 ON d14.player_id=p.player_id AND d14.biz_date=TIMESTAMPADD(DAY,14,p.cohort);

-- monthly installed base and payer ledger, cash refunds remain on refund occurrence day
SELECT DATE_FORMAT(biz_date,'%Y-%m') AS month,player_id,MAX(active) AS active,
 SUM(gross_cents) AS gross,SUM(refund_cents) AS refunds
FROM dws_player_day WHERE biz_date<'2026-03-01'
GROUP BY month,player_id;

-- order-cohort refunds at a fixed seven-day follow-up, independent of cash recognition
SELECT DATE_FORMAT(p.biz_date,'%Y-%m') AS month,COUNT(*) AS orders,
 SUM(IF(r.event_id IS NOT NULL,1,0)) AS refunded
FROM dwd_events p LEFT JOIN dwd_events r ON r.order_id=p.order_id AND r.kind='refund'
 AND r.event_utc BETWEEN p.event_utc AND TIMESTAMPADD(DAY,7,p.event_utc)
WHERE p.kind='purchase' AND p.biz_date<'2026-03-01'
GROUP BY month;

