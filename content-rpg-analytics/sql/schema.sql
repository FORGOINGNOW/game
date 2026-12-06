CREATE TABLE IF NOT EXISTS ods_players (
 player_id INT PRIMARY KEY, cohort DATE NOT NULL, platform VARCHAR(12) NOT NULL, channel VARCHAR(12) NOT NULL
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS ods_events (
 ingest_id INT AUTO_INCREMENT PRIMARY KEY, event_id INT NOT NULL, player_id INT NULL,
 event_utc DATETIME NOT NULL, received_utc DATETIME NOT NULL, kind VARCHAR(16) NOT NULL,
 payload INT NULL, order_id INT NULL, INDEX (event_id)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS dwd_events (
 event_id INT PRIMARY KEY, player_id INT NOT NULL, event_utc DATETIME NOT NULL,
 received_utc DATETIME NOT NULL, biz_date DATE NOT NULL, kind VARCHAR(16) NOT NULL,
 payload INT NULL, order_id INT NULL, INDEX (player_id,biz_date), INDEX (biz_date,kind)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS dwd_rejects (
 ingest_id INT PRIMARY KEY, reason VARCHAR(32) NOT NULL
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS dws_player_day (
 player_id INT NOT NULL, biz_date DATE NOT NULL, active INT NOT NULL,
 gross_cents INT NOT NULL, refund_cents INT NOT NULL, PRIMARY KEY (player_id,biz_date)
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS ads_daily (
 biz_date DATE PRIMARY KEY, dau INT NOT NULL, payers INT NOT NULL,
 gross_cents BIGINT NOT NULL, refund_cents BIGINT NOT NULL,
 net_cents BIGINT NOT NULL, arpu DECIMAL(14,4) NULL, pay_rate DECIMAL(10,6) NULL
) ENGINE=InnoDB;
CREATE TABLE IF NOT EXISTS ads_cohort (
 cohort DATE NOT NULL, platform VARCHAR(12) NOT NULL, players INT NOT NULL,
 d1 INT NULL, d7 INT NULL, PRIMARY KEY (cohort,platform)
) ENGINE=InnoDB;
