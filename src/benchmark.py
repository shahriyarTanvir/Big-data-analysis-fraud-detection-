"""Fair benchmark: identical aggregation on extracted CSV, separate fresh processes.
Run after installing duckdb. Measures peak process RSS via parent polling, not a claimed result.
"""
import argparse,sys,subprocess,time,tempfile,zipfile,shutil,json
from pathlib import Path
import psutil
from prepare import ROOT

def worker(engine,path):
    if engine=='pandas':
        import pandas as pd
        d=pd.read_csv(path,usecols=['category','amt','is_fraud']); r=d.groupby('category',dropna=False).agg(n=('amt','size'),amount=('amt','sum'),fraud=('is_fraud','sum')).reset_index().sort_values('category'); print(r.to_json(orient='records'))
    else:
        import duckdb
        c=duckdb.connect();c.execute('SET threads=4');c.execute("SET memory_limit='1GB'"); r=c.execute('SELECT category,count(*) n,sum(amt) amount,sum(is_fraud) fraud FROM read_csv_auto(?) GROUP BY category ORDER BY category',[path]).fetchall(); print(json.dumps([dict(zip(['category','n','amount','fraud'],v)) for v in r]))
def main():
    p=argparse.ArgumentParser();p.add_argument('--input',required=True);p.add_argument('--worker',choices=['pandas','duckdb']);args=p.parse_args()
    if args.worker:worker(args.worker,args.input);return
    with tempfile.TemporaryDirectory() as tmp:
        source=Path(args.input)
        if zipfile.is_zipfile(source):
            with zipfile.ZipFile(source) as z:
                name=next(x for x in z.namelist() if x.lower().endswith('.csv'));source=Path(tmp)/'source.csv'
                with z.open(name) as a,source.open('wb') as b:shutil.copyfileobj(a,b)
        import pandas as pd
        rows=[]; reference=None
        for engine in ['pandas','duckdb']:
            for trial in range(1,4):
                st=time.perf_counter(); proc=subprocess.Popen([sys.executable,__file__,'--worker',engine,'--input',str(source)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True); peak=0; ps=psutil.Process(proc.pid)
                while proc.poll() is None:
                    try:peak=max(peak,ps.memory_info().rss)
                    except psutil.Error:pass
                    time.sleep(.01)
                stdout,stderr=proc.communicate()
                if proc.returncode: print(f'{engine}: {stderr}',file=sys.stderr);break
                result=pd.DataFrame(json.loads(stdout)).sort_values('category').reset_index(drop=True)
                if reference is None:reference=result
                else:pd.testing.assert_frame_equal(reference,result,check_dtype=False,rtol=1e-7,atol=1e-5)
                rows.append({'engine':engine,'trial':trial,'seconds':time.perf_counter()-st,'peak_rss_mib':peak/2**20})
        df=pd.DataFrame(rows);df.to_csv(ROOT/'reports/benchmark_results.csv',index=False);print(df.to_string(index=False))
if __name__=='__main__':main()
