"""Native DuckDB alternative for assessment pillars 1 and 2. Run locally.
Outputs schema-checked data and exact prior-window features. Does not overwrite measured fallback outputs.
"""
import argparse,tempfile,zipfile,shutil,time,json
from pathlib import Path
import duckdb
from prepare import ROOT,COLS,FEATURES

def main():
    p=argparse.ArgumentParser();p.add_argument('--input',required=True);args=p.parse_args(); out=ROOT/'data/duckdb';out.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        source=Path(args.input)
        if zipfile.is_zipfile(source):
            with zipfile.ZipFile(source) as z:
                members=[x for x in z.namelist() if x.lower().endswith('.csv')]; assert len(members)==1
                source=Path(tmp)/'source.csv'
                with z.open(members[0]) as a,source.open('wb') as b: shutil.copyfileobj(a,b)
        con=duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute('SET threads=4'); start=time.perf_counter()
        fields=', '.join('"'+x+'"' for x in COLS)
        con.execute(f'CREATE TEMP TABLE raw AS SELECT {fields} FROM read_csv(?, header=true, all_varchar=true, strict_mode=true)',[str(source)])
        con.execute('''CREATE TEMP TABLE typed AS SELECT trans_num, cc_num, try_strptime(trans_date_trans_time,'%Y-%m-%d %H:%M:%S') AS timestamp,
            coalesce(nullif(trim(merchant),''),'Unknown') merchant, coalesce(nullif(trim(category),''),'Unknown') category,
            coalesce(nullif(trim(city),''),'Unknown') city, coalesce(nullif(trim(state),''),'Unknown') state,
            try_cast(amt AS DOUBLE) amt, try_cast(lat AS DOUBLE) lat, try_cast("long" AS DOUBLE) "long", try_cast(merch_lat AS DOUBLE) merch_lat,
            try_cast(merch_long AS DOUBLE) merch_long, try_cast(is_fraud AS DOUBLE) is_fraud FROM raw''')
        valid="timestamp IS NOT NULL AND is_fraud IN (0,1) AND isfinite(amt) AND amt>=0 AND length(trim(trans_num))>0 AND length(trim(cc_num))>0 AND lat BETWEEN -90 AND 90 AND merch_lat BETWEEN -90 AND 90 AND \"long\" BETWEEN -180 AND 180 AND merch_long BETWEEN -180 AND 180"
        con.execute(f"CREATE TEMP TABLE valid AS SELECT *, row_number() OVER(PARTITION BY trans_num ORDER BY timestamp,cc_num,merchant,amt) AS rn FROM typed WHERE coalesce(({valid}),false)")
        con.execute(f"CREATE TEMP TABLE rejected AS SELECT trans_num,'invalid required value' reason FROM typed WHERE NOT coalesce(({valid}),false) UNION ALL SELECT trans_num,'duplicate transaction ID' FROM valid WHERE rn>1")
        con.execute('''CREATE TEMP TABLE cleaned AS SELECT trans_num, substr(sha256(cc_num),1,16) card_id, timestamp, merchant, category, city, state, amt,lat,"long",merch_lat,merch_long,cast(is_fraud AS TINYINT) is_fraud FROM valid WHERE rn=1''')
        audit={'engine':'duckdb','raw_rows':con.execute('SELECT count(*) FROM raw').fetchone()[0],'clean_rows':con.execute('SELECT count(*) FROM cleaned').fetchone()[0],'rejected_rows':con.execute('SELECT count(*) FROM rejected').fetchone()[0],'clean_seconds':time.perf_counter()-start}
        for table,name,fmt in [('cleaned','cleaned.parquet','PARQUET'),('rejected','rejected.csv','CSV')]: con.execute(f"COPY {table} TO '{(out/name).as_posix()}' (FORMAT {fmt})")
        start=time.perf_counter()
        # Timestamp granularity is seconds. End at one microsecond before the event: exclude all ties.
        windows={'5min':'5 MINUTES','1h':'1 HOUR','24h':'24 HOURS','7d':'7 DAYS','30d':'30 DAYS'}
        defs=', '.join(f"w{k} AS (PARTITION BY card_id ORDER BY timestamp RANGE BETWEEN INTERVAL '{v}' PRECEDING AND INTERVAL '1 MICROSECOND' PRECEDING)" for k,v in windows.items())
        counts=', '.join(f'count(*) OVER w{k} AS count_{k}' for k in windows)
        con.execute(f'''CREATE TEMP TABLE hist AS SELECT *, {counts}, coalesce(sum(amt) OVER w24h,0) sum_24h, coalesce(avg(amt) OVER w7d,0) mean_7d, coalesce(avg(amt) OVER w30d,0) mean_30d, coalesce(stddev_pop(amt) OVER w30d,0) std_30d,
        max(timestamp) OVER (PARTITION BY card_id ORDER BY timestamp RANGE BETWEEN UNBOUNDED PRECEDING AND INTERVAL '1 MICROSECOND' PRECEDING) prev_ts,
        count(*) OVER (PARTITION BY card_id,merchant ORDER BY timestamp RANGE BETWEEN UNBOUNDED PRECEDING AND INTERVAL '1 MICROSECOND' PRECEDING) previous_merchant_count,
        count(*) OVER (PARTITION BY card_id,category ORDER BY timestamp RANGE BETWEEN UNBOUNDED PRECEDING AND INTERVAL '1 MICROSECOND' PRECEDING) previous_category_count
        FROM cleaned WINDOW {defs}''')
        con.execute('''CREATE TEMP TABLE enriched AS SELECT *, hour(timestamp) AS hour, (dayofweek(timestamp)+6)%7 weekday, cast((dayofweek(timestamp)+6)%7>=5 AS INTEGER) is_weekend,
        6371*2*asin(sqrt(least(1,greatest(0,pow(sin(radians(merch_lat-lat)/2),2)+cos(radians(lat))*cos(radians(merch_lat))*pow(sin(radians(merch_long-"long")/2),2))))) distance_km,
        ln(1+amt) log_amt, coalesce(date_diff('second',prev_ts,timestamp),-1) seconds_since_previous, cast(prev_ts IS NOT NULL AS INTEGER) has_history,
        CASE WHEN mean_30d>0 THEN amt/mean_30d ELSE 0 END amount_ratio_30d, CASE WHEN std_30d>1e-8 THEN (amt-mean_30d)/std_30d ELSE 0 END amount_zscore_30d FROM hist''')
        fields=', '.join(['trans_num','card_id','timestamp','category','state','is_fraud']+[f'"{x}"' for x in FEATURES]); con.execute(f"COPY (SELECT {fields} FROM enriched ORDER BY timestamp,trans_num) TO '{(out/'features.parquet').as_posix()}' (FORMAT PARQUET)"); audit['feature_seconds']=time.perf_counter()-start
        (out/'audit.json').write_text(json.dumps(audit,indent=2)); print(json.dumps(audit,indent=2));con.close()
if __name__=='__main__':main()
