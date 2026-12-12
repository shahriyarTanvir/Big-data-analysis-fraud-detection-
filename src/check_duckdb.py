"""Run after native SQL pipeline to compare it with the measured NumPy features."""
import pandas as pd,numpy as np
from prepare import ROOT,FEATURES
p=pd.read_csv(ROOT/'data/processed/features.csv.gz').set_index('trans_num').sort_index(); q=pd.read_parquet(ROOT/'data/duckdb/features.parquet').set_index('trans_num').sort_index(); assert p.index.equals(q.index)
for c in FEATURES: np.testing.assert_allclose(p[c],q[c],rtol=2e-4,atol=2e-3,err_msg=c)
print('All transaction IDs and 21 features match within tolerance.')
