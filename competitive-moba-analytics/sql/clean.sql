delete from dwd_match_player_detail where match_id in (select match_id from dwd_match_summary where duration_sec<180);
delete from dwd_ban_pick_log where match_id in (select match_id from dwd_match_summary where duration_sec<180);
delete from dwd_match_summary where duration_sec<180;
update dwd_login_log set avg_ping_ms=if(avg_ping_ms<0,null,avg_ping_ms),avg_fps=if(avg_fps>360,null,avg_fps);
create table dwd_anticheat_suspects as select uid from dwd_login_log group by uid,dt having sum(session_duration)>64800 union select uid from (select uid,min(headshot_rate) over w h,count(headshot_rate) over w n from dwd_match_player_detail join dwd_match_summary using(match_id) window w as(partition by uid order by start_time rows 2 preceding)) where h>.65 and n=3;
