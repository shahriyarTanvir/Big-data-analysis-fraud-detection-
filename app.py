"""Live replay of previously unseen transactions with causal features computed by the pipeline."""
import json
from pathlib import Path
import joblib,pandas as pd,streamlit as st
ROOT=Path(__file__).resolve().parent
st.set_page_config(page_title='FraudGuard',layout='wide')
@st.cache_resource
def load_model():
    meta=json.loads((ROOT/'models/metadata.json').read_text()); return meta,joblib.load(ROOT/'models'/(meta['selected_model'].lower().replace(' ','_')+'.joblib'))
@st.cache_data
def load_data():
    a=pd.read_csv(ROOT/'dashboard/fraud_predictions.csv'); b=pd.read_csv(ROOT/'dashboard/demo_features.csv.gz'); return a.merge(b,on='trans_num',validate='one_to_one')
meta,model=load_model();d=load_data();st.title('FraudGuard | Transaction risk replay');st.caption('Synthetic transactions • locked model • held-out chronological test data')
st.write('Select a recorded transaction. Its features are computed from strictly earlier transactions, rather than guessed from manual fields.')
mode=st.radio('Transaction selection',['Any','Actual fraud','Actual legitimate'],horizontal=True);subset=d if mode=='Any' else d[d.actual_fraud==int(mode=='Actual fraud')];
index=st.number_input('Row in selected set (0-based)',min_value=0,max_value=len(subset)-1,value=0,step=1); r=subset.iloc[[int(index)]]; st.write(r[['trans_num','timestamp','category','state','amount']]);
if st.button('Score transaction',type='primary'):
    score=float(model.predict_proba(r[meta['features']].astype('float32'))[0,1]); flagged=score>=meta['threshold'];a,b,c=st.columns(3);a.metric('Fraud model score',f'{score:.4f}');b.metric('Decision','Flagged' if flagged else 'Not flagged');c.metric('Locked threshold',f"{meta['threshold']:.4f}"); st.write('Actual label (revealed for demo):',int(r.actual_fraud.iloc[0]));st.caption('Class weighting means scores are not calibrated probabilities.');st.dataframe(r[meta['features']].T.rename(columns={r.index[0]:'Feature value'}))
st.divider();st.header('Holdout results');st.dataframe(pd.read_csv(ROOT/'dashboard/model_metrics.csv').query("split=='test' and mode=='optimized'"));st.image(str(ROOT/'reports/figures/precision_recall.png'))
