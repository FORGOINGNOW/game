create table dwd_risk_blacklist as select uid from dim_user_info where uid<100000000 union select uid from dwd_login_log group by uid,dt having count(*)>200 union select uid from dwd_quest_battle_log where result_status='COMPLETE' and end_time-start_time<interval 3 second;
alter table dwd_login_log add column is_truncated int default 0;
update dwd_login_log set logout_time=login_time+interval 30 minute,session_duration=1800,is_truncated=1 where logout_time<login_time or session_duration>86400;
update dwd_quest_battle_log set star_earned=null where activity_type<>'ABYSS';
