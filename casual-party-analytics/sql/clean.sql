create table dwd_ad_fraud_log as select * from dwd_ad_impression_log qualify countif(ad_type='REWARDED_VIDEO') over(partition by uid,dt)>60 or ad_time-lag(ad_time) over(partition by uid order by ad_time)<interval 15 second;
delete from dwd_ad_impression_log where ad_event_id in (select ad_event_id from dwd_ad_fraud_log);
update dws_user_daily_snapshot set is_ad_bot_suspect=1 where (uid,dt) in (select uid,dt from dwd_ad_fraud_log);
delete from dwd_login_session_log s where session_duration<5 and not exists(select 1 from dwd_stage_play_log p where p.uid=s.uid and p.start_time between s.login_time and s.logout_time);
update dwd_stage_play_log set is_liked=0 where play_id in (select play_id from dwd_stage_play_log where is_liked=1 qualify row_number() over(partition by uid,map_id order by start_time)>1);
