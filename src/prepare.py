"""Validate raw data and generate causal card-level features. Run from project root."""
import argparse, hashlib, json, tempfile, time, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import psutil
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'data/processed'; REPORT=ROOT/'reports'
COLS=['trans_num','trans_date_trans_time','cc_num','merchant','category','amt','city','state','lat','long','merch_lat','merch_long','is_fraud']
NUM=['amt','lat','long','merch_lat','merch_long','is_fraud']
WINDOWS={'5min':300,'1h':3600,'24h':86400,'7d':604800,'30d':2592000}
FEATURES=['amt','hour','weekday','is_weekend','distance_km','log_amt','seconds_since_previous','has_history','previous_merchant_count','previous_category_count']+[f'count_{k}' for k in WINDOWS]+['sum_24h','mean_7d','mean_30d','std_30d','amount_ratio_30d','amount_zscore_30d']

def read_raw(path,engine):
    if engine=='pandas':
        return pd.read_csv(path,usecols=COLS,dtype=str,keep_default_na=False)
    import duckdb
    with tempfile.TemporaryDirectory() as temp:
        p=Path(path)
        if zipfile.is_zipfile(p):
            with zipfile.ZipFile(p) as z:
                members=[n for n in z.namelist() if n.lower().endswith('.csv')]
                if len(members)!=1: raise ValueError('Expected exactly one CSV in ZIP')
                p=Path(temp)/'source.csv'
                with z.open(members[0]) as a,p.open('wb') as b:
                    import shutil; shutil.copyfileobj(a,b)
        con=duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute('SET threads=4')
        fields=', '.join('"'+x+'"' for x in COLS)
        # Explicit VARCHAR staging prevents numeric coercion of long account IDs.
        df=con.execute(f'SELECT {fields} FROM read_csv(?, header=true, all_varchar=true, strict_mode=true)',[str(p)]).df()
        con.close(); return df

def clean(d):
    raw=len(d); d=d.copy(); d['timestamp']=pd.to_datetime(d.trans_date_trans_time,format='%Y-%m-%d %H:%M:%S',errors='coerce')
    for c in NUM: d[c]=pd.to_numeric(d[c],errors='coerce')
    invalid=(d.timestamp.isna()|~d.is_fraud.isin([0,1])|~np.isfinite(d.amt)|(d.amt<0)|d.trans_num.fillna('').str.strip().eq('')|d.cc_num.fillna('').str.strip().eq(''))
    for c,limit in [('lat',90),('merch_lat',90),('long',180),('merch_long',180)]: invalid |= ~d[c].between(-limit,limit)
    rejects=d.loc[invalid,['trans_num']].assign(reason='invalid required value')
    d=d.loc[~invalid].copy(); dup=d.trans_num.duplicated(keep='first'); rejects=pd.concat([rejects,d.loc[dup,['trans_num']].assign(reason='duplicate transaction ID')]); d=d.loc[~dup].copy()
    for c in ['merchant','category','city','state']: d[c]=d[c].fillna('').str.strip().replace('','Unknown')
    d['card_id']=d.cc_num.map(lambda s:hashlib.sha256(s.encode()).hexdigest()[:16]); d['is_fraud']=d.is_fraud.astype('int8')
    d=d.drop(columns=['cc_num','trans_date_trans_time']).sort_values(['card_id','timestamp','trans_num']).reset_index(drop=True)
    return d,rejects,{'raw_rows':raw,'clean_rows':len(d),'invalid_rows':int(invalid.sum()),'duplicate_rows':int(dup.sum())}

def engineer(d):
    d=d.copy(); t=d.timestamp; d['hour']=t.dt.hour; d['weekday']=t.dt.dayofweek; d['is_weekend']=(d.weekday>=5).astype(int); d['log_amt']=np.log1p(d.amt)
    la,lo,ml,mo=map(np.radians,[d.lat,d.long,d.merch_lat,d.merch_long]); a=np.sin((ml-la)/2)**2+np.cos(la)*np.cos(ml)*np.sin((mo-lo)/2)**2; d['distance_km']=6371*2*np.arcsin(np.sqrt(np.clip(a,0,1)))
    result={k:np.zeros(len(d),dtype=np.float64) for k in FEATURES if k not in d.columns}; result['seconds_since_previous'].fill(-1)
    for _,g in d.groupby('card_id',sort=False):
        ix=g.index.to_numpy(); ts=g.timestamp.to_numpy(dtype='datetime64[s]').astype('int64'); v=g.amt.to_numpy(float); n=len(g)
        # Equal timestamps excluded: only strictly earlier events enter history.
        end=np.searchsorted(ts,ts,side='left'); pref=np.r_[0.,np.cumsum(v)]; sq=np.r_[0.,np.cumsum(v*v)]
        result['has_history'][ix]=end>0; m=end>0; result['seconds_since_previous'][ix[m]]=ts[m]-ts[end[m]-1]
        for key,w in WINDOWS.items():
            start=np.searchsorted(ts,ts-w,side='left'); cnt=end-start; total=pref[end]-pref[start]; result['count_'+key][ix]=cnt
            if key=='24h': result['sum_24h'][ix]=total
            if key in ('7d','30d'):
                mean=np.divide(total,cnt,out=np.zeros(n),where=cnt>0); result['mean_'+key][ix]=mean
                if key=='30d':
                    var=np.divide(sq[end]-sq[start],cnt,out=np.zeros(n),where=cnt>0)-mean**2; std=np.sqrt(np.maximum(var,0)); result['std_30d'][ix]=std
                    result['amount_ratio_30d'][ix]=np.divide(v,mean,out=np.zeros(n),where=mean>0); result['amount_zscore_30d'][ix]=np.divide(v-mean,std,out=np.zeros(n),where=std>1e-8)
        for c in ['merchant','category']:
            # A per-value timeline with searchsorted avoids same-timestamp leakage.
            for _,positions in g.groupby(c,sort=False).indices.items():
                p=np.asarray(positions); result['previous_'+c+'_count'][ix[p]]=np.searchsorted(ts[p],ts[p],side='left')
    for k,v in result.items(): d[k]=v.astype('float32')
    d=d.sort_values(['timestamp','trans_num']).reset_index(drop=True)
    return d

def main():
    p=argparse.ArgumentParser(); p.add_argument('--input',required=True); p.add_argument('--engine',choices=['duckdb','pandas'],default='duckdb'); args=p.parse_args()
    OUT.mkdir(parents=True,exist_ok=True); REPORT.mkdir(exist_ok=True)
    start=time.perf_counter(); raw=read_raw(args.input,args.engine); d,rejects,audit=clean(raw); del raw
    audit.update(engine=args.engine,clean_seconds=round(time.perf_counter()-start,3),fraud=int(d.is_fraud.sum()),cards=int(d.card_id.nunique()),start=str(d.timestamp.min()),end=str(d.timestamp.max()),null_counts={k:int(v) for k,v in d.isna().sum().items()})
    d.to_csv(OUT/'cleaned.csv.gz',index=False,compression={'method':'gzip','compresslevel':3}); rejects.to_csv(REPORT/'rejected_rows.csv',index=False)
    start=time.perf_counter(); d=engineer(d); audit['feature_seconds']=round(time.perf_counter()-start,3); audit['features']=FEATURES
    d[['trans_num','card_id','timestamp','category','state','is_fraud']+FEATURES].to_csv(OUT/'features.csv.gz',index=False,compression={'method':'gzip','compresslevel':3})
    (REPORT/'data_audit.json').write_text(json.dumps(audit,indent=2)); print(json.dumps(audit,indent=2),flush=True)
if __name__=='__main__':main()
