from datetime import timedelta

from rpg_mock import DAYS, START

"""MySQL star schema and typed landing tables for the RPG specification."""
DIM = {
"dim_user_info": "uid BIGINT,register_time DATETIME(6) NOT NULL,register_dt DATE NOT NULL,channel_id VARCHAR(24) NOT NULL,device_tier VARCHAR(8) NOT NULL,first_pay_time DATETIME(6),payer_segment VARCHAR(12) NOT NULL,PRIMARY KEY(uid)",
"dim_item_config": "item_id INT,item_name VARCHAR(60) NOT NULL,category VARCHAR(20) NOT NULL,rarity INT NOT NULL,PRIMARY KEY(item_id)",
"dim_gacha_pool": "pool_id INT,pool_name VARCHAR(60) NOT NULL,pool_type VARCHAR(20) NOT NULL,up_item_id INT NOT NULL,start_time DATETIME(6) NOT NULL,end_time DATETIME(6) NOT NULL,PRIMARY KEY(pool_id)",
"dim_version": "version_id INT,start_dt DATE NOT NULL,end_dt DATE NOT NULL,PRIMARY KEY(version_id)"
}
FACT = {
"login_log": ("event_id", "event_id VARCHAR(32),uid BIGINT,login_time DATETIME(6),logout_time DATETIME(6),session_duration INT,avg_fps FLOAT,dt DATE,is_truncated TINYINT"),
"recharge_order": ("order_id", "order_id VARCHAR(32),uid BIGINT,pay_time DATETIME(6),product_type VARCHAR(20),pay_amount DECIMAL(10,2),order_status VARCHAR(10),dt DATE,pool_id INT"),
"gacha_detail": ("gacha_id", "gacha_id VARCHAR(32),uid BIGINT,pool_id INT,gacha_time DATETIME(6),batch_type INT,cost_item_id INT,pity_count INT,is_guaranteed TINYINT,output_item_id INT,output_rarity INT,dt DATE,batch_id VARCHAR(32),draw_index INT,currency_source VARCHAR(8)"),
"resource_flow": ("flow_id", "flow_id VARCHAR(32),uid BIGINT,event_time DATETIME(6),item_id INT,change_type VARCHAR(3),change_amount BIGINT,before_balance BIGINT,after_balance BIGINT,reason_code VARCHAR(24),dt DATE,ref_id VARCHAR(32)"),
"quest_battle_log": ("log_id", "log_id VARCHAR(32),uid BIGINT,activity_type VARCHAR(20),stage_id VARCHAR(24),start_time DATETIME(6),end_time DATETIME(6),result_status VARCHAR(10),star_earned INT,retry_count INT,lineup_char_ids JSON,dt DATE"),
"onboarding": ("event_id", "event_id VARCHAR(32),uid BIGINT,stage VARCHAR(20),event_time DATETIME(6),dt DATE")
}
DERIVED = {
"dwd_risk_blacklist":"uid BIGINT,reason VARCHAR(30),PRIMARY KEY(uid)",
"dwd_rejects":"source_table VARCHAR(32),ingest_id BIGINT,reason VARCHAR(30),PRIMARY KEY(source_table,ingest_id)",
"dws_user_daily_snapshot":"uid BIGINT,account_level INT NOT NULL,free_gem_balance BIGINT NOT NULL,paid_gem_balance BIGINT NOT NULL,total_recharge_rmb DECIMAL(12,2) NOT NULL,daily_online_sec INT NOT NULL,is_active_today TINYINT NOT NULL,dt DATE,PRIMARY KEY(uid,dt),KEY(dt)",
"dws_user_character_snapshot":"uid BIGINT,character_id INT,obtain_time DATETIME(6) NOT NULL,char_level INT NOT NULL,ascension_phase INT NOT NULL,constellation_lvl INT NOT NULL,dt DATE,PRIMARY KEY(uid,character_id,dt),KEY(dt)",
"ads_daily":"dt DATE PRIMARY KEY,dau INT,gross_rmb DECIMAL(14,2),payers INT,draws INT,free_draws INT,five_stars INT",
"ads_pool":"pool_id INT PRIMARY KEY,orders INT,gross_rmb DECIMAL(14,2),draws INT,launch_revenue_share DECIMAL(10,6),launch_draw_share DECIMAL(10,6)",
"ads_retention":"register_dt DATE PRIMARY KEY,new_users INT,d1 INT,d7 INT,d30 INT"
}


def install(cur):
    tables = DIM | DERIVED
    for name,(key, ddl) in FACT.items():
        columns = ddl.replace(key+" VARCHAR(32)",key+" VARCHAR(32) NOT NULL",1)
        tables["ods_"+name] = "ingest_id BIGINT AUTO_INCREMENT PRIMARY KEY,"+ddl+",ingest_time DATETIME(6) NOT NULL,KEY("+key+")"
        tables["dwd_"+name] = columns+",PRIMARY KEY("+key+",dt),KEY(uid,dt)"
    day_tables={"dwd_"+x for x in FACT} | {"dws_user_daily_snapshot","dws_user_character_snapshot"}
    boundaries=[f"PARTITION p{day:%Y%m%d} VALUES LESS THAN ('{day+timedelta(days=1)}')"
                for day in (START+timedelta(days=i) for i in range(DAYS))]
    partition=" PARTITION BY RANGE COLUMNS(dt) ("+",".join(boundaries+["PARTITION pmax VALUES LESS THAN (MAXVALUE)"])+")"
    for table,ddl in tables.items():
        cur.execute(f"CREATE TABLE IF NOT EXISTS {table} ({ddl}) ENGINE=InnoDB"+(partition if table in day_tables else ""))
        if table in day_tables:
            cur.execute("SELECT COUNT(PARTITION_NAME) FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s",(table,))
            if cur.fetchone()[0]!=DAYS+1:
                cur.execute(f"ALTER TABLE {table}"+partition)
    return tuple(tables)
