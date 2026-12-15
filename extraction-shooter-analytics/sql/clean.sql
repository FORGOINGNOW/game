create table dwd_rmt_risk_log as select t.* from dwd_market_trade_log t join dim_item_config using(item_id) where unit_price>10*base_value;
delete from dwd_market_trade_log where trade_id in (select trade_id from dwd_rmt_risk_log);
delete from dwd_raid_player_detail where survival_time_sec<30 and search_containers_cnt=0 and bring_out_value=bring_in_value;
