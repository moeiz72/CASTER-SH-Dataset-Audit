import hashlib, json, zipfile, shutil, math
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score
BASE=Path('/content') if Path('/content').exists() else Path.cwd()
OUT=BASE/'CASTER_SH_PhaseE14C_Results'; OUT.mkdir(exist_ok=True)
NAMES={'D':'CASTER_SH_Phase23D_Alignment_Audit.zip','E':'CASTER_SH_Phase23E_Validated_Episodes.zip','E5':'CASTER_SH_PhaseE5_Preliminary_Code_Aware_Correction.zip','E5B':'CASTER_SH_PhaseE5B_Real_Data_Audit_Results.zip','24C':'CASTER_SH_Phase24C_Results.zip'}
def locate(n):
    for d in (BASE,BASE/'casas_sources',BASE/'upload'):
        if (d/n).is_file():return d/n
    return None
if any(locate(n) is None for n in NAMES.values()):
    from google.colab import files
    files.upload()
paths={k:locate(n) for k,n in NAMES.items()}
assert all(paths.values()),'Required source results archives missing'
def read(k,n):
    with zipfile.ZipFile(paths[k]) as z:return pd.read_csv(z.open(n),float_precision='round_trip')
def write(d,n):d.to_csv(OUT/n,index=False)
write(pd.DataFrame([dict(phase=k,file=p.name,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for k,p in paths.items()]),'source_manifest.csv')
d=read('D','annotation_event_alignment.csv')
e=read('E','activity_constrained_alignment.csv')
c=read('E5','code_aware_annotation_matches.csv')
p=read('E5B','primary/annotation_links.csv')
s=read('E5B','sensitivity/annotation_links.csv')
assert p.equals(s)
for x in (d,e,c,p):assert len(x)==723 and x.annotation_line.is_unique
for x in (d,c,p):assert set(x.annotation_line)==set(e.annotation_line)
j=e.merge(d[['annotation_line','match_status']],on='annotation_line',validate='one_to_one').rename(columns={'match_status':'participant_only_status'})
j=j.merge(c[['annotation_line','participant','activity','sensor','status','match_status','unique_timestamp']],on='annotation_line',validate='one_to_one').rename(columns={'match_status':'code_status'})
j=j.merge(p[['annotation_line','matches','timestamp','raw_path','raw_line']],on='annotation_line',validate='one_to_one')
for a,b in [('participant_norm','participant'),('activity_norm','activity'),('sensor_norm','sensor'),('status_norm','status')]:assert j[a].astype(str).equals(j[b].astype(str))
assert (j.code_status.eq('unique')==j.matches.eq(1)).all()
assert j.loc[j.matches.eq(1),'unique_timestamp'].equals(j.loc[j.matches.eq(1),'timestamp'])
j['old_unique']=j.alignment_status.eq('UNIQUE_EVENT_CANDIDATE')
j['code_unique']=j.matches.eq(1)
j['timestamp_agreement']=j.old_unique & j.code_unique & j.candidate_event_time.eq(j.timestamp)
assert j.old_unique.sum()==36 and j.code_unique.sum()==705 and j.timestamp_agreement.sum()==36
write(j,'annotation_crosswalk.csv')
write(pd.crosstab(j.alignment_status,j.code_unique).rename(columns={False:'code_ambiguous',True:'code_unique'}).reset_index(),'linkage_cross_tab.csv')
rows=[]
for mode in ['primary','sensitivity']:
    a=read('E5B',mode+'/test_schema_audit.csv')
    t=read('E5B',mode+'/typed_events.csv')
    g=read('E5B',mode+'/aggregate_linkage.csv')
    w=read('E5B',mode+'/temporal_eligibility.csv')
    q=t[(t['class']=='omission')&(t.label_status=='accepted')]
    rows.append(dict(mode=mode,test_files=a.path.nunique(),supported_files=a.loc[a.status.eq('supported'),'path'].nunique(),unique_raw_marker_links=int(j.code_unique.sum()),aggregate_unique_links=int(g.status.eq('unique_code_link').sum()),accepted_omission_markers=len(q),accepted_without_repaired_header=int((~q.repair_in_any_claim).sum()),eligible_60s_marker_windows=int(((w['class']=='omission')&w.eligible_60s).sum()),verified_forgetting_onsets=0))
assert read('E5B','primary/typed_events.csv').equals(read('E5B','sensitivity/typed_events.csv'))
write(pd.DataFrame(rows),'schema_repair_sensitivity.csv')
# Read locked test predictions; verify split and exact matching.
m=read('24C','strict_split_manifest.csv')
key=['ParticipantID','source_file','row_index']
assert not m.duplicated(key).any()
sets={k:set(v.ParticipantID) for k,v in m.groupby('split')}
assert all(not sets[a]&sets[b] for a,b in [('train','val'),('train','test'),('val','test')])
support=[]
for split,g in m.groupby('split'):
    pos=g[g.target_error==1]
    support.append(dict(split=split,participants=g.ParticipantID.nunique(),recording_files=g.source_file.nunique(),event_rows=len(g),positive_rows=len(pos),other_rows=len(g)-len(pos),positive_participants=pos.ParticipantID.nunique(),positive_recording_files=pos.source_file.nunique()))
write(pd.DataFrame(support),'split_support.csv')
f=read('24C','fpr_budget_predictions.csv')
features=['identity','all_row_order_history']
f=f[(f.model=='RandomForest')&(f.budget==.01)&f.features.isin(features)]
t=m[m.split=='test'][key+['target_error']].copy()
assert len(t)==3847 and t.target_error.sum()==58
for i,name in enumerate(features):
    q=f[f.features==name][key+['target_error','score','pred_error']]
    assert len(q)==len(t) and not q.duplicated(key).any()
    t=t.merge(q,on=key,validate='one_to_one',suffixes=('','_q'))
    assert t.target_error.eq(t.target_error_q).all()
    t=t.drop(columns='target_error_q').rename(columns={'score':f'score{i}','pred_error':f'pred{i}'})
assert len(t)==3847
orig=read('24C','fpr_budget_metrics.csv')
orig=orig[(orig.model=='RandomForest')&(orig.budget==.01)&(orig.split=='test')&orig.features.isin(features)].set_index('features')
y=t.target_error.to_numpy(int)
people=sorted(t.ParticipantID.unique())
assert len(people)==49
g=pd.Categorical(t.ParticipantID,categories=people).codes
p0=t.pred0.to_numpy();p1=t.pred1.to_numpy()
scores=[t.score0.to_numpy(),t.score1.to_numpy()]
def calc(w):
    pos=np.dot(w,y);neg=np.dot(w,1-y)
    if not pos or not neg:return None
    return np.array([[np.dot(w,y*p)/pos,np.dot(w,(1-y)*p)/neg,average_precision_score(y,s,sample_weight=w)] for p,s in zip([p0,p1],scores)])
est=calc(np.ones(len(y)))
for i,name in enumerate(features):
    assert np.allclose(est[i],orig.loc[name,['recall','fpr','pr_auc']].to_numpy(float))
# Paired fixed-prediction participant-cluster bootstrap; AP recomputed on each weighted sample.
rng=np.random.default_rng(20261222)
weights=rng.multinomial(len(people),np.ones(len(people))/len(people),size=5000)
draw=np.array([v for w in weights if (v:=calc(w[g])) is not None])
results=[]
for i,name in enumerate(features+['history_minus_identity']):
    x=draw[:,i,:] if i<2 else draw[:,1,:]-draw[:,0,:]
    point=est[i] if i<2 else est[1]-est[0]
    for k,metric in enumerate(['recall','fpr','average_precision']):
        lo,hi=np.quantile(x[:,k],[.025,.975])
        results.append(dict(features=name,metric=metric,estimate=point[k],lower_95=lo,upper_95=hi,valid_replicates=len(draw),cluster='participant'))
write(pd.DataFrame(results),'cluster_intervals.csv')
per=[]
for person,z in t.groupby('ParticipantID'):
    for i,name in enumerate(features):
        per.append(dict(participant=person,features=name,recording_files=z.source_file.nunique(),positive_rows=int(z.target_error.sum()),negative_rows=int((1-z.target_error).sum()),tp=int((z.target_error*z[f'pred{i}']).sum()),fp=int(((1-z.target_error)*z[f'pred{i}']).sum())))
write(pd.DataFrame(per),'participant_support.csv')
write(orig.reset_index(),'locked_test_metrics.csv')
summary=dict(scope='Reanalysis of archived predictions and linkage tables, not raw-data rerun or model refitting',old_unique=36,code_unique=705,additional_unique=669,exact_timestamp_agreement=36,ambiguity=18,verified_forgetting_onsets=0,cluster_bootstrap='5000 paired participant draws, fixed thresholds and predictions; percentile intervals; AP weighted by participant multiplicity',limitations='Event labels indicate published errors of any type, not confirmed forgetting; source-file counts are not verified session counts; no lead time or hazard deadline demonstrated. No guaranteed population FPR.')
(OUT/'summary.json').write_text(json.dumps(summary,indent=2))
print(pd.DataFrame(support).to_string(index=False));print(pd.DataFrame(rows).to_string(index=False));print(pd.DataFrame(results).to_string(index=False))
