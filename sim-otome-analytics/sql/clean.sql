update dwd_bond_creation_log set duration_sec=900 where duration_sec>7200;
update dwd_bond_creation_log set character_id=0 where character_id is null or character_id<0;
update dim_collectible_config set character_id=0 where character_id is null or character_id<0;
