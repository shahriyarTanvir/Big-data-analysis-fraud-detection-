"""Train and select on chronological validation; evaluate locked models on holdout."""
import json,time
from pathlib import Path
import numpy as np,pandas as pd,joblib,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import average_precision_score,precision_recall_curve,auc,roc_auc_score,precision_score,recall_score,f1_score,accuracy_score,confusion_matrix,roc_curve
from xgboost import XGBClassifier
from prepare import FEATURES,ROOT
R=ROOT/'reports'; F=R/'figures'; M=ROOT/'models'; D=ROOT/'dashboard'
FP_COST=5.0; FN_COST_MULT=1.0 # illustrative investigation cost and missed amount, in dataset currency units

def optimize(y,p,amt):
    # Include all-negative and all-positive decisions; tie-safe exact threshold scan.
    order=np.argsort(-p,kind='stable'); y=y[order]; p=p[order]; amt=amt[order]; cost=np.r_[np.sum(amt*y)*FN_COST_MULT,np.sum(amt*y)*FN_COST_MULT+np.cumsum((1-y)*FP_COST-y*amt*FN_COST_MULT)]; ends=np.r_[0,np.flatnonzero(p[:-1]!=p[1:])+1,len(p)]; th=np.r_[np.nextafter(float(p[0]),np.inf),p[ends[1:]-1]]; vals=cost[ends]; best=np.argmin(vals); return float(th[best]),float(vals[best]),pd.DataFrame({'threshold':th,'cost':vals})

def metrics(y,p,amt,t):
    pred=(p>=t).astype(int); tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel(); prec,rec,_=precision_recall_curve(y,p)
    return dict(threshold=float(t),average_precision=float(average_precision_score(y,p)),pr_auc=float(auc(rec,prec)),roc_auc=float(roc_auc_score(y,p)),accuracy=float(accuracy_score(y,pred)),precision=float(precision_score(y,pred,zero_division=0)),recall=float(recall_score(y,pred,zero_division=0)),f1=float(f1_score(y,pred,zero_division=0)),tn=int(tn),fp=int(fp),fn=int(fn),tp=int(tp),cost=float(fp*FP_COST+amt[(y==1)&(pred==0)].sum()*FN_COST_MULT))

def main():
    d=pd.read_csv(ROOT/'data/processed/features.csv.gz',parse_dates=['timestamp']); n=len(d); a=d.timestamp.iloc[int(n*.7)]; b=d.timestamp.iloc[int(n*.85)]; splits=[d[d.timestamp<a],d[(d.timestamp>=a)&(d.timestamp<b)],d[d.timestamp>=b]]; train,val,test=splits
    X=lambda x:x[FEATURES].astype('float32'); Y=lambda x:x.is_fraud.to_numpy(); wt=(len(train)-Y(train).sum())/Y(train).sum()
    models={'Logistic Regression':make_pipeline(StandardScaler(),LogisticRegression(max_iter=250,class_weight='balanced',random_state=42)), 'Random Forest':RandomForestClassifier(n_estimators=65,max_depth=13,min_samples_leaf=4,max_features='sqrt',class_weight='balanced_subsample',n_jobs=4,random_state=42), 'XGBoost':XGBClassifier(n_estimators=180,max_depth=5,learning_rate=.09,subsample=.9,colsample_bytree=.85,scale_pos_weight=wt,tree_method='hist',n_jobs=4,random_state=42,eval_metric='aucpr')}
    info={'splits':[{'name':name,'rows':len(s),'fraud':int(s.is_fraud.sum()),'start':str(s.timestamp.min()),'end':str(s.timestamp.max())} for name,s in zip(['train','validation','test'],splits)],'cost_assumptions':{'false_positive':FP_COST,'false_negative':'missed transaction amount','currency':'dataset units (not BDT)'}}
    rows=[]; preds={}; curves={}; thresholds={};
    for name,model in models.items():
        st=time.perf_counter(); model.fit(X(train),Y(train)); vp=model.predict_proba(X(val))[:,1].astype(float); tp=model.predict_proba(X(test))[:,1].astype(float); threshold,vc,curve=optimize(Y(val),vp,val.amt.to_numpy()); thresholds[name]=threshold; curves[name]=curve; preds[name]=tp
        for split,s,p in [('validation',val,vp),('test',test,tp)]:
            for mode,t in [('default',.5),('optimized',threshold)]: rows.append(dict(model=name,split=split,mode=mode,**metrics(Y(s),p,s.amt.to_numpy(),t)))
        joblib.dump(model,M/(name.lower().replace(' ','_')+'.joblib'),compress=3); print(name,'seconds',round(time.perf_counter()-st,1),'val cost',vc,flush=True)
    results=pd.DataFrame(rows); results.to_csv(R/'model_metrics.csv',index=False); candidates=results.query("split=='validation' and mode=='optimized'").sort_values(['cost','average_precision'],ascending=[True,False]); chosen=candidates.iloc[0].model; threshold=thresholds[chosen]; p=preds[chosen]; y=Y(test); pred=(p>=threshold).astype(int); info.update(selected_model=chosen,threshold=threshold,features=FEATURES,selection='lowest validation cost, ties by AP',test_metrics=metrics(y,p,test.amt.to_numpy(),threshold),test_default=metrics(y,p,test.amt.to_numpy(),.5)); (M/'metadata.json').write_text(json.dumps(info,indent=2)); (R/'results.json').write_text(json.dumps(info,indent=2))
    export=test[['trans_num','card_id','timestamp','category','state','amt','is_fraud']].copy(); export=export.rename(columns={'amt':'amount','is_fraud':'actual_fraud'}); export['fraud_score']=p; export['predicted_fraud']=pred; export['risk_band']=np.where(pred==1,'Flagged','Not flagged'); export['outcome']=np.select([(y==1)&(pred==1),(y==0)&(pred==1),(y==1)&(pred==0)],['TP','FP','FN'],default='TN'); export['estimated_cost']=np.where(export.outcome=='FP',FP_COST,np.where(export.outcome=='FN',export.amount,0)); export.to_csv(D/'fraud_predictions.csv',index=False)
    test[['trans_num']+FEATURES].to_csv(D/'demo_features.csv.gz',index=False,compression='gzip'); results.to_csv(D/'model_metrics.csv',index=False)
    for name,curve in curves.items(): curve.to_csv(R/(name.lower().replace(' ','_')+'_validation_cost.csv'),index=False)
    plt.figure(figsize=(8,5));
    for name,p in preds.items():
        precision,recall,_=precision_recall_curve(y,p); plt.plot(recall,precision,label=f'{name} (AP {average_precision_score(y,p):.3f})')
    plt.axhline(y.mean(),ls='--',label='Prevalence baseline'); plt.xlabel('Recall');plt.ylabel('Precision');plt.title('Held-out test precision-recall');plt.legend();plt.tight_layout();plt.savefig(F/'precision_recall.png',dpi=160);plt.close()
    plt.figure(figsize=(8,5));
    for name,p in preds.items():
        fpr,tpr,_=roc_curve(y,p);plt.plot(fpr,tpr,label=f'{name} ({roc_auc_score(y,p):.3f})')
    plt.plot([0,1],[0,1],'--');plt.xlabel('False positive rate');plt.ylabel('True positive rate');plt.title('Held-out test ROC');plt.legend();plt.tight_layout();plt.savefig(F/'roc.png',dpi=160);plt.close()
    plt.figure(figsize=(8,5)); c=curves[chosen].sort_values('threshold');plt.plot(c.threshold,c.cost);plt.axvline(threshold,ls='--',label=f'Chosen {threshold:.4f}');plt.xlabel('Threshold');plt.ylabel('Estimated validation cost');plt.title('Validation-only threshold optimization');plt.legend();plt.tight_layout();plt.savefig(F/'cost_curve.png',dpi=160);plt.close()
    cm=confusion_matrix(y,pred,labels=[0,1]);plt.figure(figsize=(5,4));plt.imshow(cm,cmap='Blues');
    for i in range(2):
        for j in range(2):plt.text(j,i,f'{cm[i,j]:,}',ha='center',va='center',color='white' if cm[i,j]>cm.max()/2 else 'black')
    plt.xticks([0,1],['Legitimate','Fraud']);plt.yticks([0,1],['Legitimate','Fraud']);plt.xlabel('Predicted');plt.ylabel('Actual');plt.title(chosen+' - test');plt.tight_layout();plt.savefig(F/'confusion_matrix.png',dpi=160);plt.close()
    tree=models['XGBoost']; importance=pd.DataFrame({'feature':FEATURES,'importance':tree.feature_importances_}).sort_values('importance');importance.to_csv(R/'xgboost_feature_importance.csv',index=False);plt.figure(figsize=(8,5));plt.barh(importance.feature.tail(12),importance.importance.tail(12));plt.title('XGBoost feature importance (gain, not causal)');plt.tight_layout();plt.savefig(F/'feature_importance.png',dpi=160);plt.close()
    # Native TreeSHAP contributions: no extra SHAP dependency; exact for XGBoost raw margin.
    import xgboost as xgb
    subset=test.sample(min(2000,len(test)),random_state=42); contrib=tree.get_booster().predict(xgb.DMatrix(X(subset)),pred_contribs=True); shap=pd.DataFrame({'feature':FEATURES,'mean_abs_shap':np.abs(contrib[:,:-1]).mean(axis=0)}).sort_values('mean_abs_shap');shap.to_csv(R/'xgboost_shap.csv',index=False);plt.figure(figsize=(8,5));plt.barh(shap.feature.tail(12),shap.mean_abs_shap.tail(12));plt.title('XGBoost TreeSHAP (2,000 held-out rows)');plt.xlabel('Mean absolute raw-margin contribution');plt.tight_layout();plt.savefig(F/'shap.png',dpi=160);plt.close()
    print(json.dumps(info,indent=2),flush=True)
if __name__=='__main__':main()
