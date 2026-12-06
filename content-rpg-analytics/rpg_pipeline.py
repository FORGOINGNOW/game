"""Production entry point for the second-generation RPG warehouse."""
import argparse
from datetime import timedelta
import getpass
import json
import os
import re
from pathlib import Path

import pymysql

from rpg_mock import START, TIMES, simulate
from rpg_schema import DIM, FACT, install
from rpg_quality import validate
from rpg_business import analyze, publish_business


ROOT=Path(__file__).resolve().parent
DB="codex_content_rpg_v2"
HOURS=timedelta(hours=8)
CLOCKS={
    "login_log":("login_time","logout_time"),
    "recharge_order":("pay_time",),
    "gacha_detail":("gacha_time",),
    "resource_flow":("event_time",),
    "quest_battle_log":("start_time","end_time"),
    "onboarding":("event_time",)
}
INDEX={"login_log":(2,3),"recharge_order":(2,),"gacha_detail":(3,),
       "resource_flow":(2,),"quest_battle_log":(4,5),"onboarding":(3,)}


def landing(name, data):
    recorded=[]
    for i,r in enumerate(data):
        row=list(r)
        for pos in INDEX[name]:
            row[pos]-=HOURS
        event=row[TIMES[name]]
        if name=="login_log" and i%211==0:
            row[3]=row[2]-timedelta(seconds=1)
            row[4]=-1
        if name=="quest_battle_log" and row[2]!="ABYSS" and i%31==0:
            row[7]=3
        if name=="login_log" and i%97==0:
            row[6]=event.date()
        delay=timedelta(minutes=(241 if i%33==0 else 5))
        recorded.append((*row,event+delay))
        if i%103==0:
            recorded.insert(len(recorded)-1,(*row,event+delay+timedelta(days=1)))
    if name=="login_log":
        row=list(recorded[0])
        for uid,count in ((999,1),(199999991,201)):
            for i in range(count):
                row[0]=f"risk-login-{uid}-{i}"
                row[1]=uid
                recorded.append(tuple(row))
    if name=="quest_battle_log":
        row=list(recorded[0])
        row[0],row[1],row[6]="risk-speed-clear",199999992,"COMPLETE"
        row[2]="DAILY_DOMAIN"
        row[5]=row[4]+timedelta(seconds=2)
        recorded.append(tuple(row))
    return recorded


def load(cur, table, rows, leading=""):
    if not rows:
        return
    params = ",".join(["%s"]*len(rows[0]))
    for i in range(0,len(rows),2500):
        cur.executemany(f"INSERT INTO {table} VALUES ({leading}{params})",rows[i:i+2500])


def clean(cur):
    cur.execute("""INSERT IGNORE INTO dwd_risk_blacklist
      SELECT uid,'internal' FROM ods_login_log WHERE uid<100000000""")
    cur.execute("""INSERT IGNORE INTO dwd_risk_blacklist
      SELECT uid,'login_frequency' FROM ods_login_log GROUP BY uid,DATE(TIMESTAMPADD(HOUR,8,login_time))
      HAVING COUNT(DISTINCT event_id)>200""")
    cur.execute("""INSERT IGNORE INTO dwd_risk_blacklist
      SELECT uid,'speed_clear' FROM ods_quest_battle_log
      WHERE activity_type IN ('ABYSS','DAILY_DOMAIN') AND result_status='COMPLETE'
        AND TIMESTAMPDIFF(SECOND,start_time,end_time) BETWEEN 0 AND 2""")
    for name,(key,ddl) in FACT.items():
        raw=f"ods_{name}"
        cols=[x.strip().split()[0] for x in re.split(r",(?![^()]*\))",ddl)]
        first=CLOCKS[name][0]
        local=f"TIMESTAMPADD(HOUR,8,r.{first})"
        trunc="(r.logout_time<r.login_time OR r.session_duration>86400 OR TIMESTAMPDIFF(SECOND,r.login_time,r.logout_time)>86400)"
        expr={c:f"TIMESTAMPADD(HOUR,8,r.{c})" for c in CLOCKS[name]}
        expr["dt"]=f"DATE({local})"
        if name=="login_log":
            expr.update(logout_time=f"IF({trunc},TIMESTAMPADD(MINUTE,30,{local}),TIMESTAMPADD(HOUR,8,r.logout_time))",
                        session_duration=f"IF({trunc},1800,TIMESTAMPDIFF(SECOND,r.login_time,r.logout_time))",
                        is_truncated=trunc)
        if name=="quest_battle_log":
            expr["star_earned"]="IF(r.activity_type='ABYSS',r.star_earned,NULL)"
        ranked=f"(SELECT o.*,ROW_NUMBER() OVER(PARTITION BY {key} ORDER BY ingest_time,ingest_id) AS seq FROM {raw} o)"
        cur.execute(f"""INSERT INTO dwd_rejects
          SELECT %s,r.ingest_id,CASE WHEN r.seq>1 THEN 'duplicate'
           WHEN b.uid IS NOT NULL THEN 'risk_account'
           WHEN u.uid IS NULL THEN 'unknown_user'
           ELSE 'pre_registration' END
          FROM {ranked} r LEFT JOIN dwd_risk_blacklist b USING(uid) LEFT JOIN dim_user_info u USING(uid)
          WHERE r.seq>1 OR b.uid IS NOT NULL OR u.uid IS NULL OR {local}<u.register_time""",(name,))
        projection=",".join(expr.get(c,f"r.{c}") for c in cols)
        cur.execute(f"""INSERT INTO dwd_{name} SELECT {projection} FROM {raw} r
          LEFT JOIN dwd_rejects q ON q.source_table=%s AND q.ingest_id=r.ingest_id
          WHERE q.ingest_id IS NULL""",(name,))


def run(conn, output):
    with conn.cursor() as cur:
        cur.execute("SELECT GET_LOCK(%s,0)",(DB,))
        if cur.fetchone()[0]!=1:
            raise RuntimeError("RPG refresh is already running")
        try:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS {DB} CHARACTER SET utf8mb4")
            conn.select_db(DB)
            tables=install(cur)
            dims,facts=simulate()
            print("Generated",len(dims["dim_user_info"]),"users",sum(map(len,facts.values())),"facts",flush=True)
            for table in reversed(tables):
                cur.execute(f"DELETE FROM {table}")
            for table in DIM:
                load(cur,table,dims[table])
            for name,rows in facts.items():
                load(cur,"ods_"+name,landing(name,rows),"NULL,")
            print("ODS loaded. Cleaning and building snapshots.",flush=True)
            clean(cur)
            for statement in (ROOT/"sql/rpg_rollups.sql").read_text(encoding="utf8").split(";"):
                if statement.strip():
                    cur.execute(statement)
            print("Rollups complete. Running release checks.",flush=True)
            result=validate(cur)
            business=analyze(cur,result)
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            cur.execute("SELECT RELEASE_LOCK(%s)",(DB,))
    from rpg_report import publish
    publish(result,output)
    publish_business(business,result,output)
    print(json.dumps({"database":DB,"counts":result["counts"],"qa":result["qa"]},ensure_ascii=False),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    action=parser.add_mutually_exclusive_group()
    action.add_argument("--check",action="store_true")
    action.add_argument("--analysis-only",action="store_true",help="Read and validate the warehouse, then refresh business outputs")
    action.add_argument("--verify-only",action="store_true",help="Validate and regenerate summaries from a read-only snapshot")
    parser.add_argument("--output",type=Path,default=ROOT/"summary"/"v2")
    args=parser.parse_args()
    user=os.getenv("RPG_DB_USER") or input("MySQL user: ").strip()
    password=os.getenv("RPG_DB_PASSWORD")
    if password is None:
        password=getpass.getpass("MySQL password: ")
    with pymysql.connect(host=os.getenv("RPG_DB_HOST","127.0.0.1"),
        port=int(os.getenv("RPG_DB_PORT","3306")),user=user,password=password,connect_timeout=5) as conn:
        if args.check:
            with conn.cursor() as cur:
                cur.execute("SELECT VERSION(),@@datadir,CURRENT_USER()")
                print(cur.fetchone())
        elif args.verify_only or args.analysis_only:
            conn.select_db(DB)
            with conn.cursor() as cur:
                cur.execute("START TRANSACTION READ ONLY")
                result=validate(cur)
                business=analyze(cur,result) if args.analysis_only else None
            if business is not None:
                publish_business(business,result,args.output)
            from rpg_report import publish
            publish(result,args.output)
            print(json.dumps({"database":DB,"counts":result["counts"],"qa":result["qa"]},ensure_ascii=False))
        else:
            run(conn,args.output)


if __name__=="__main__":
    main()
