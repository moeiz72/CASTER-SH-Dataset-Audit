"""Recompute cross-dataset audit and horizon-consistent first-alert metrics from archived results."""
import argparse,hashlib,json,zipfile
from pathlib import Path
import pandas as pd
import numpy as np

def run(root, out):
 out.mkdir(parents=True,exist_ok=True)
 paths={'E6':root/'CASTER_SH_PhaseE6_Consolidated_Audit.zip',**{ph:root/f'CASTER_SH_Phase{ph}_Results.zip' for ph in ('E8A','E8B','E8C','E8D')}}
 manifest=[]
 for phase,path in paths.items():
  with zipfile.ZipFile(path) as z: assert z.testzip() is None
  manifest.append(dict(phase=phase,archive=path.name,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
 pd.DataFrame(manifest).to_csv(out/'source_manifest.csv',index=False)
 def js(phase,member):
  with zipfile.ZipFile(paths[phase]) as z:return json.loads(z.read(member))
 def rd(phase,member):
  with zipfile.ZipFile(paths[phase]) as z:return pd.read_csv(z.open(member),float_precision='round_trip')
 s6=js('E6','tables/summary.json');a=js('E8A','summary.json');b=js('E8B','summary.json');c=js('E8C','summary.json');d=js('E8D','summary.json')
 assert a['manifest']['archive_sha256']==b['source_sha256']==c['source_sha256']
 assert d['source_sha256']==next(x['sha256'] for x in manifest if x['phase']=='E8C')
 cas=s6['CASAS'];oh=s6['Orange4Home'];f=oh['primary_fragmentation']
 m=rd('E6','tables/RF_contemporaneous_marker_case_study.csv')
 for name,df in [('CASAS_marker_case_study',m),('CASAS_class_recovery',rd('E6','tables/CASAS_class_recovery.csv')),('CASAS_window_counts',rd('E6','tables/CASAS_window_counts.csv')),('Orange4Home_device_episodes',rd('E6','tables/Orange4Home_device_episodes.csv')),('Orange4Home_grouped_support',rd('E6','tables/Orange4Home_grouped_support.csv'))]:
  df.to_csv(out/(name+'.csv'),index=False)
 cross=[
 dict(dataset='CASAS',source_unit='annotation rows',source_count=cas['annotation_rows'],intermediate_unit='distinct marker links',intermediate_count=cas['unique_marker_links'],target_unit='accepted omission markers',target_count=cas['accepted_omission_events'],prior_60s_unit='accepted omission markers with preceding recording coverage',prior_60s_count=next(x['eligible_events'] for x in cas['omission_windows'] if x['window_s']==60),verified_cognitive_onsets=0,verified_hazard_deadlines=0,forecast_target='not measured; contemporaneous event-marker classification only'),
 dict(dataset='Orange4Home',source_unit='paired activity intervals',source_count=oh['E3B_activity_intervals'],intermediate_unit='cooktop activation pulses',intermediate_count=f['pulse_count'],target_unit='cooking activity groups containing pulses',target_count=f['all_cooking_activities'],prior_60s_unit='not applicable: no annotated omissions',prior_60s_count=None,verified_cognitive_onsets=0,verified_hazard_deadlines=0,forecast_target='not measured; retrospective persistence only'),
 dict(dataset='CaptainCook4D',source_unit='missing-step labels / rows',source_count=a['missing_tag_occurrences'],intermediate_unit='graph-derived candidate omission references',intermediate_count=b['eligible']['rows'],target_unit='causal risk-set positive proxy episodes',target_count=c['episode_counts']['positive_proxy'],prior_60s_unit='graph-reconstructed references with preceding observation support (not equivalent to risk episodes)',prior_60s_count=next(x['prior']['rows'] for x in b['horizons'] if x['seconds']==60),verified_cognitive_onsets=0,verified_hazard_deadlines=0,forecast_target='procedural proxy; oracle annotated action boundaries')]
 pd.DataFrame(cross).to_csv(out/'cross_dataset_evidence.csv',index=False)
 pd.DataFrame([dict(dataset='CaptainCook4D',stage=k,count=v) for k,v in b['status_counts'].items()]).to_csv(out/'CaptainCook4D_reconstruction_status.csv',index=False)
 # Preserve validation-selected policies. Reconcile any-warning and bounded first-warning recall.
 policies=[];participant=[];checks=[]
 for ph in ('E8C','E8D'):
  q=rd(ph,'heldout_episode_alerts.csv');old=rd(ph,'policy_metrics.csv')
  val=rd(ph,'validation_thresholds.csv')
  assert (val.val_fp<=np.floor(val.budget*val.val_neg+1e-9)).all()
  assert not q.duplicated(['episode','horizon','model','budget']).any()
  assert (q.alert==q.alert_time.notna()).all()
  # Verify saved alert policy against saved test predictions and validation threshold per person.
  pred=rd(ph,'heldout_landmark_predictions.csv')
  for (h,model,budget),g in q.groupby(['horizon','model','budget']):
   threshold=val[(val.horizon==h)&(val.model==model)&(val.budget==budget)].set_index('test_person').threshold
   assert np.allclose(g.threshold,g.person.map(threshold),rtol=0,atol=1e-12)
   v=pred[(pred.horizon==h)&(pred.model==model)].copy()
   v['threshold']=v.person.map(threshold)
   hit=v[v.score>=v.threshold].groupby('episode').t.min()
   rec=g.episode.map(hit)
   assert rec.notna().equals(g.alert)
   assert np.allclose(rec[g.alert],g.loc[g.alert,'alert_time'],rtol=0,atol=1e-8)
   for _,gg in [(None,g)]+list(g.groupby('person')):
    pos=gg.status=='positive_proxy';neg=gg.status=='negative_start_first';unk=~(pos|neg);alert=gg.alert
    leads=gg.terminal-gg.alert_time
    assert ((leads[pos&alert]>0)).all()
    anyhit=pos&alert
    timely=anyhit&(leads<=h+1e-8)
    early=anyhit&(leads>h+1e-8)
    np_=int(pos.sum());nn=int(neg.sum());tp=int(anyhit.sum());tt=int(timely.sum());fp=int((neg&alert).sum())
    row=dict(phase=ph,horizon=int(h),model=model,budget=float(budget),positive_episodes=np_,negative_episodes=nn,any_tp=tp,timely_tp=tt,too_early_first_alerts=int(early.sum()),missed_positive_episodes=np_-tp,fp=fp,any_recall=tp/np_ if np_ else np.nan,timely_recall=tt/np_ if np_ else np.nan,fpr=fp/nn if nn else np.nan,median_any_lead_s=leads[anyhit].median(),median_timely_lead_s=leads[timely].median(),timely_lead_ge_30=int((timely&(leads>=30-1e-8)).sum()),unresolved_episodes=int(unk.sum()),unresolved_alerts=int((unk&alert).sum()))
    if _ is None:
     original=old[(old.horizon==h)&(old.model==model)&(old.budget==budget)] if 'horizon' in old else old[(old.model==model)&(old.budget==budget)]
     assert len(original)==1 and int(original.iloc[0].tp)==tp and int(original.iloc[0].fp)==fp
     policies.append(row);checks.append(dict(phase=ph,horizon=h,model=model,budget=budget,original_counts_reproduced=True,first_alerts_reproduced=True,validation_budget_met=True))
    else:participant.append(dict(person=int(_),**row))
  del pred
 p=pd.DataFrame(policies);pp=pd.DataFrame(participant)
 p.to_csv(out/'CaptainCook4D_horizon_consistent_metrics.csv',index=False);pp.to_csv(out/'CaptainCook4D_participant_metrics.csv',index=False);pd.DataFrame(checks).to_csv(out/'policy_replay_checks.csv',index=False)
 # Confirm base RF reused exactly across phases.
 rr=p[(p.phase=='E8C')&(p.horizon==60)&(p.model=='RandomForest')].reset_index(drop=True)
 dd=p[(p.phase=='E8D')&(p.horizon==60)&(p.model=='RandomForest')].reset_index(drop=True)
 assert rr.drop(columns='phase').equals(dd.drop(columns='phase'))
 # fixed-policy paired participant bootstrap on strict recall and realized FPR; descriptive, 8 clusters
 rng=np.random.default_rng(2026);people=sorted(pp.person.unique());B=5000;draw=rng.integers(0,len(people),size=(B,len(people)));boot=[]
 for budget in (.01,.02,.05):
  for name in sorted(set(dd.model)|set(p[p.phase=='E8D'].model)-{'RandomForest'}):
   if name=='RandomForest':continue
   arr=[]
   for model in [name,'RandomForest']:
    x=pp[(pp.phase=='E8D')&(pp.model==model)&(pp.budget==budget)].set_index('person').reindex(people)
    z=x[['timely_tp','positive_episodes','fp','negative_episodes']].to_numpy()[draw].sum(axis=1)
    arr.append(np.stack([z[:,0]/z[:,1],z[:,2]/z[:,3]],axis=1))
   delta=arr[0]-arr[1]
   for i,metric in enumerate(['timely_recall','fpr']):
    boot.append(dict(model=name,reference='RandomForest',budget=budget,metric=metric,lower=np.quantile(delta[:,i],.025),upper=np.quantile(delta[:,i],.975),replicates=B))
 pd.DataFrame(boot).to_csv(out/'CaptainCook4D_bounded_paired_bootstrap.csv',index=False)
 for filename in ['task_strata_support.csv','positive_task_support_by_fold.csv','near_terminal_landmarks.csv','landmark_metrics.csv']:
  rd('E8D',filename).to_csv(out/('CaptainCook4D_'+filename),index=False)
 matrix=[
 ('R1','Task obligation','Partial: scripted activity','Partial: activity/device state','Partial: recipe graph; edges not mandatory','Independent task-obligation definition'),
 ('R2','Observable chronological boundaries','Partial: 281 unique recording links','Partial: 493 activity pairs; pulse != task','Oracle annotation intervals; 341 complete mappings','Timestamped activation, progression, completion'),
 ('R3','Outcome and operational omission reference','5 linked scripted markers; onset not independently adjudicated','No verified omission label','164 graph proxies; not independent onset','Independent omission criteria and annotation'),
 ('R4','Cognitive forgetting evidence','Not established','Not established','Not established','Independent adjudication; distinguish intention/interruption'),
 ('R5','Safety deadline','Not established','Not established','Not established','Prespecified task-specific deadline and provenance'),
 ('R6','Observation and censoring','3 reconstructed omission markers with >=60s prior coverage','77 left-censored; 1 known-activation episode right-censored','124 ambiguous competing + 34 right-censored episodes','Document observation bounds and causes of loss'),
 ('R7','Independent evaluation grouping','Participant IDs; 3 eligible 60s omission participants','Single occupant; 3 held-out cooking groups','8 IDs; 19 conflicting recording identities','Group disjoint household / participant evaluation'),
 ('R8','Temporal prediction protocol','Contemporaneous marker only','Retrospective persistence only','Causal oracle proxy windows; validation locked','Online landmarks and horizon-consistent scoring'),
 ('R9','Alarm budget evidence','History 1.37% FPR at nominal 1% marker budget','No valid omission FPR','Bounded proxy recall very low at 1% budget','Per-episode FPR, per-day alarms and clustered uncertainty'),
 ('R10','Deployment generalization','Not established','Not established','Not established','External households, actual sensors, prospective validation')]
 pd.DataFrame(matrix,columns=['id','requirement','CASAS','Orange4Home','CaptainCook4D','minimum_requirement']).to_csv(out/'eligibility_requirements_matrix.csv',index=False)
 summary=dict(scope='Secondary consolidation of 5 executed archives, no new model fitting or raw-data reconstruction',verified_cognitive_onsets_in_eligible_audited_records=0,verified_hazard_deadlines_in_eligible_audited_records=0,casas=cas,orange4home=oh,captaincook4d=dict(missing_rows=a['missing_tag_occurrences'],reconstructed_refs=b['eligible']['rows'],risk_positive=c['episode_counts']['positive_proxy'],risk_negative=c['episode_counts']['negative_start_first'],ambiguous=c['episode_counts']['ambiguous_competing'],censored=c['episode_counts']['right_censored'],person_id_conflicts=a['manifest']['person_id_conflicts'],graph_edges_start_violation=b['source_normal_edges_predecessor_not_started'],graph_edges_completion_violation=b['source_normal_edges_predecessor_not_completed'],source_normal_edge_instances=b['source_normal_edge_instances']),policy_replay_count=len(checks),primary_definition='first alert counted as timely only when 0 < reference-alert <= horizon (1e-8 s numerical tolerance at upper bound); earlier first alerts counted separately. Thresholds were originally chosen with any-positive-alert objective; no reoptimization, strict validation predictions not archived.',comparison_warning='different targets and denominators; never pool or rank cross-dataset recall; E8C and E8D same people and episodes, not independent replication',new_model_trained=False)
 (out/'summary.json').write_text(json.dumps(summary,indent=2))
 print(p[(p.horizon==60)&(p.phase=='E8D')][['model','budget','any_tp','timely_tp','fp','median_timely_lead_s']].to_string(index=False))
 print('Replay checks:',len(checks))
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,default=Path.cwd());parser.add_argument('--out',type=Path,default=Path('CASTER_SH_PhaseE9_Results'));args=parser.parse_args();run(args.root,args.out)
