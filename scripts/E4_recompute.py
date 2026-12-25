"""Reproduce Phase E4 tables from earlier result archives, without raw-data access or model training."""
import argparse,csv,io,json,zipfile,hashlib,collections,math,random,statistics
from pathlib import Path
arg=argparse.ArgumentParser()
arg.add_argument('--casas-dir',type=Path,required=True)
arg.add_argument('--orange-dir',type=Path,required=True,help='Directory containing E3A/B/C archives (recursive)')
arg.add_argument('--out',type=Path,required=True)
a=arg.parse_args();out=a.out;out.mkdir(parents=True,exist_ok=True)
def locate(root,name):
    p=list(root.rglob(name))
    if len(p)!=1:raise ValueError(f'Expected one {name} in {root}, got {len(p)}')
    return p[0]
names={
 'D':'CASTER_SH_Phase23D_Alignment_Audit.zip','E':'CASTER_SH_Phase23E_Validated_Episodes.zip',
 '24C':'CASTER_SH_Phase24C_Results.zip','E3A':'CASTER_SH_PhaseE3A_Orange4Home_Audit_Results.zip',
 'E3B':'CASTER_SH_PhaseE3B_Orange4Home_Episode_Results.zip','E3C':'CASTER_SH_PhaseE3C_Orange4Home_Pseudoreplication_Results.zip'}
paths={k:locate(a.casas_dir if k in ('D','E','24C') else a.orange_dir,v) for k,v in names.items()}
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def read(k,n):
    with zipfile.ZipFile(paths[k]) as z:
        return list(csv.DictReader(io.TextIOWrapper(z.open(n),encoding='utf-8-sig')))
def jread(k,n):
    with zipfile.ZipFile(paths[k]) as z:return json.loads(z.read(n))
def write(n,rs,fields=None):
    rs=list(rs); fields=fields or list(dict.fromkeys(k for r in rs for k in r))
    with (out/n).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rs)
def pct(num,den):return 100*num/den if den else None
def truth(x):return str(x).lower()=='true'
write('01_source_manifest.csv',[{'phase':k,'archive':p.name,'sha256':sha(p),'bytes':p.stat().st_size} for k,p in paths.items()])
D=read('D','annotation_event_alignment.csv');E=read('E','activity_constrained_alignment.csv')
Dmap={r['annotation_line']:r for r in D};Emap={r['annotation_line']:r for r in E}
assert len(Dmap)==len(D)==len(Emap)==len(E)==723 and set(Dmap)==set(Emap)
for key,r in Dmap.items():
    assert all(r[f]==Emap[key][f] for f in ['participant_norm','activity_norm','sensor_norm','status_norm','error_raw'])
dcounts=collections.Counter(r['match_status'] for r in D);ecounts=collections.Counter(r['alignment_status'] for r in E)
cross=collections.Counter((Dmap[k]['match_status'],Emap[k]['alignment_status']) for k in Dmap)
write('02_CASAS_alignment_cross_tab.csv',[{'participant_only_status':i,'activity_constrained_status':j,'annotation_rows':v,'percent_of_723':pct(v,len(D))} for (i,j),v in sorted(cross.items())])
intervals=read('E','paired_activity_intervals.csv');issues=read('E','marker_pairing_issues.csv')
elig=read('E','episode_benchmark_eligibility.csv')
assert len(elig)==len(intervals)==2090
assert {r['episode_id'] for r in intervals}=={r['episode_id'] for r in elig}
onset=sum(truth(r['error_onset_verified']) for r in elig);eligible=sum(truth(r['prospective_prediction_eligible']) for r in elig)
assert onset==eligible==0
write('03_CASAS_alignment_summary.csv',
      [{'stage':'participant-only','status':k,'count':v,'denominator':len(D),'percent':pct(v,len(D))} for k,v in dcounts.items()]+
      [{'stage':'activity-constrained','status':k,'count':v,'denominator':len(E),'percent':pct(v,len(E))} for k,v in ecounts.items()]+
      [{'stage':'interval eligibility','status':'verified_error_onset','count':onset,'denominator':len(elig),'percent':pct(onset,len(elig))},
       {'stage':'interval eligibility','status':'prospective_prediction_eligible','count':eligible,'denominator':len(elig),'percent':pct(eligible,len(elig))}])
write('04_CASAS_marker_issues.csv',[{'issue':k,'count':v} for k,v in collections.Counter(r['issue'] for r in issues).items()])
# Phase 24C saved validation-selected scores, exact join.
groups=['identity','all_row_order_history']
metrics=[r for r in read('24C','fpr_budget_metrics.csv') if r['model']=='RandomForest' and r['features'] in groups and r['budget']=='0.01']
with zipfile.ZipFile(paths['24C']) as z:
    predictions=collections.defaultdict(dict)
    for r in csv.DictReader(io.TextIOWrapper(z.open('fpr_budget_predictions.csv'))):
        if r['model']=='RandomForest' and r['features'] in groups and r['budget']=='0.01':
            key=(r['ParticipantID'],r['source_file'],r['row_index'])
            assert key not in predictions[r['features']]
            predictions[r['features']][key]=(int(r['target_error']),float(r['score']),int(r['pred_error']))
assert set(predictions[groups[0]])==set(predictions[groups[1]])
keys=sorted(predictions[groups[0]])
assert all(predictions[groups[0]][k][0]==predictions[groups[1]][k][0] for k in keys)
n=len(keys);n_pos=sum(predictions[groups[0]][k][0] for k in keys);n_neg=n-n_pos
def cm(vals):
    t=collections.Counter((y,p) for y,s,p in vals)
    tp,tn,fp,fn=t[1,1],t[0,0],t[0,1],t[1,0]
    return dict(tp=tp,tn=tn,fp=fp,fn=fn,recall=tp/(tp+fn) if tp+fn else None,fpr=fp/(fp+tn) if fp+tn else None)
fixed=[]
for g in groups:
    raw=next(r for r in metrics if r['features']==g and r['split']=='test')
    stats=cm(predictions[g].values())
    assert all(stats[k]==int(raw[k]) for k in ('tp','tn','fp','fn'))
    fixed.append({'features':g,'split':'test','validation_threshold':raw['threshold'],'n':n,'positives':n_pos,
                  **stats,'pr_auc':float(raw['pr_auc']),'roc_auc':float(raw['roc_auc']),
                  'protocol':'validation-selected threshold; untouched test evaluation'})
write('05_RF_validation_locked_test_metrics.csv',fixed)
write('06_RF_validation_and_test_original.csv',metrics)
# Post-hoc test operating points: threshold groups kept intact (no tie breaking).
# Maximal attainable recall at an empirical bound, ties resolved by fewer FP.
def points(vals):
    grouped=collections.defaultdict(lambda:[0,0])
    for y,s,p in vals:grouped[s][y]+=1
    tp=fp=0;result=[(0,0,None)]
    for score,(neg,pos) in sorted(grouped.items(),reverse=True):
        tp+=pos;fp+=neg;result.append((fp,tp,score))
    return result
matched=[]
for cap_name,cap in [('identity_locked_FP_count',fixed[0]['fp']),('one_percent_empirical_cap',math.floor(.01*n_neg))]:
    for g in groups:
        fp,tp,score=max((p for p in points(predictions[g].values()) if p[0]<=cap),key=lambda p:(p[1],-p[0]))
        matched.append({'cap':cap_name,'max_fp':cap,'features':g,'threshold_test_selected':score,
                        'fp':fp,'tp':tp,'n_neg':n_neg,'n_pos':n_pos,'fpr':fp/n_neg,'recall':tp/n_pos,
                        'protocol':'descriptive test-score envelope only; not prospective threshold selection'})
write('07_RF_posthoc_common_cap.csv',matched)
# Participant-cluster paired bootstrap of fixed test recall difference, and
# individual intervals; resampling does not recalibrate validation thresholds.
by_part=collections.defaultdict(lambda:[0,0,0])
for k in keys:
    p0,p1=predictions[groups[0]][k],predictions[groups[1]][k]
    if p0[0]:
        by_part[k[0]][0]+=1;by_part[k[0]][1]+=p0[2];by_part[k[0]][2]+=p1[2]
participants=sorted({k[0] for k in keys});rng=random.Random(20261221)
boot=[]
for i in range(5000):
    samples=rng.choices(participants,k=len(participants))
    den,t0,t1=[sum(by_part[p][j] for p in samples) for j in range(3)]
    if den:boot.append((t0/den,t1/den,(t1-t0)/den))
def quantile(xs,q):
    xs=sorted(xs);i=(len(xs)-1)*q;lo=int(i);hi=min(lo+1,len(xs)-1)
    return xs[lo]+(i-lo)*(xs[hi]-xs[lo])
ci=[]
for j,label in enumerate(['identity_recall','history_recall','history_minus_identity_recall']):
    xs=[r[j] for r in boot]
    ci.append({'quantity':label,'estimate':[fixed[0]['recall'],fixed[1]['recall'],fixed[1]['recall']-fixed[0]['recall']][j],
               'lower_95_percent':quantile(xs,.025),'upper_95_percent':quantile(xs,.975),'replicates':len(xs),
               'resampling_unit':'test participant; fixed predictions, no threshold recalibration'})
ap=[float(r['delta_pr_auc']) for r in read('24C','paired_participant_bootstrap.csv') if r['model']=='RandomForest']
ci.append({'quantity':'history_minus_identity_PR_AUC','estimate':fixed[1]['pr_auc']-fixed[0]['pr_auc'],
           'lower_95_percent':quantile(ap,.025),'upper_95_percent':quantile(ap,.975),'replicates':len(ap),
           'resampling_unit':'Phase24C saved paired participant bootstrap; not independently regenerated'})
write('08_RF_paired_uncertainty.csv',ci)
# Verify participant disjointness, label counts, chronology constraints.
manifest=read('24C','strict_split_manifest.csv')
p_sets={k:{r['ParticipantID'] for r in manifest if r['split']==k} for k in ['train','val','test']}
assert all(not p_sets[a]&p_sets[b] for a,b in [('train','val'),('train','test'),('val','test')])
assert set(participants)==p_sets['test']
splitrows=[]
for k,p in p_sets.items():
    c=collections.Counter(r['target_error'] for r in manifest if r['split']==k)
    splitrows.append({'partition':k,'participants':len(p),'negative_events':c['0'],'positive_events':c['1'],'events':sum(c.values())})
write('09_CASAS_event_split_support.csv',splitrows)
chron=collections.Counter((r['field'],r['monotonic_nondecreasing']) for r in read('24C','chronology_audit.csv'))
write('10_CASAS_time_field_audit.csv',[{'field':f,'monotonic_nondecreasing':m,'files':c} for (f,m),c in sorted(chron.items())])
# Orange4Home cross-check E3A/B/C provenance and directly count outcome support.
A=jread('E3A','12_audit_summary.json');B=jread('E3B','20_summary.json');C=jread('E3C','11_summary.json')
assert A['sha256']==B['sha256']==C['source_Orange4Home_sha256']
assert sha(paths['E3B'])==C['E3B_archive_sha256']
acts=read('E3B','04_activity_intervals.csv');eps=read('E3B','10_primary_episodes.csv')
assert len(acts)==B['paired_activity_intervals'] and len(eps)==B['primary_episodes']
stove=[e for e in eps if e['task']=='stove']
align=read('E3C','01_stove_episode_alignment_all_configurations.csv')
prim=[r for r in align if r['primary']=='1']
assert len(prim)==len(stove) and {r['episode_id'] for r in prim}=={r['episode_id'] for r in stove}
assert all(r['status']=='strict_unique' for r in prim)
counts=collections.Counter(r['activity_id'] for r in prim)
assert len(counts)==sum(r['label']=='Kitchen|Cooking' for r in acts)==19
write('11_Orange4Home_task_summary.csv',read('E3B','18_primary_episode_summary.csv'))
write('12_Orange4Home_fragmentation.csv',read('E3C','03_fragmentation_sensitivity.csv'))
write('13_Orange4Home_grouped_test_support.csv',read('E3C','09_test_support_by_unit.csv'))
write('14_Orange4Home_grouped_validation_support.csv',read('E3C','10_validation_support_by_unit.csv'))
# Explicit evidence matrix; "not established" is not an assertion of source-wide absence.
matrix=[
 ('R1','Task obligation and context of intended completion','Partial: scripted activities and injected errors; task-specific obligation not mapped','Partial: activity labels/planning; device-specific obligation unverified'),
 ('R2','Timestamped task initiation trigger','Partial: candidate activity markers; linkage not verified','Partial: device-state transitions observed; task identity distinct from power pulse'),
 ('R3','Chronological task boundaries','Partial: 2090 candidate intervals; 582 flagged overlaps, 4470 pairing issues','Activity level: 493 reconstructed intervals, zero detected pairing issues; device/task correspondence partial'),
 ('R4','Independently justified outcome or hazard deadline','Not established','Not established; exploratory time horizons not hazard deadlines'),
 ('R5','Verified omission outcome and operational onset','Not established: injected error type/event labels are not verified prospective omission onset','Not established: no explicit forgetting annotation identified in audited label distribution'),
 ('R6','Observation completeness and censoring semantics','Not established','Partial: sampled states, gaps and day resets; coverage assumptions remain'),
 ('R7','Stable participant and task-episode identifiers','Partial: participant IDs available, activity/event matching ambiguous','Partial: one occupant; day/activity IDs reconstructed'),
 ('R8','Annotation provenance and semantic mapping','Partial: published error definitions; row-level candidate links unverified','Partial: author dataset and activity labels; device thresholds exploratory'),
 ('R9','Leakage-free prediction landmark before target event/deadline','Not established for forgetting; row-order contemporaneous error-marker analysis only','Not established for forgetting; descriptive persistence only'),
 ('R10','Sufficient independent positives and negatives at target FPR','Not established for forgotten-task endpoint','Not established: only 19 cooking activities; 3 in test; single occupant')]
write('15_TOP_DEF_evidence_matrix.csv',[dict(requirement_id=i,requirement=r,CASAS=c,Orange4Home=o) for i,r,c,o in matrix])
summary={'CASAS':{'annotation_rows':len(D),'participant_only':dict(dcounts),'activity_constrained':dict(ecounts),
 'unique_to_unique':cross['UNIQUE_PARTICIPANT_EVENT','UNIQUE_EVENT_CANDIDATE'],
 'ambiguous_to_unique':cross['AMBIGUOUS_MULTIPLE_EVENTS','UNIQUE_EVENT_CANDIDATE'],
 'unique_to_no_interval':cross['UNIQUE_PARTICIPANT_EVENT','NO_ACTIVITY_INTERVAL'],
 'paired_intervals':len(intervals),'overlapping_intervals':sum(truth(r['overlap_flag']) for r in intervals),
 'marker_issue_rows':len(issues),'verified_onset_intervals':onset,'eligible_intervals':eligible,
 'test_participants':len(participants),'test_events':n,'test_positives':n_pos,'test_negatives':n_neg,
 'locked_rf':fixed,'posthoc_common_cap':matched,'uncertainty':ci},
 'Orange4Home':{'timestamped_rows':B['rows'],'activity_intervals':len(acts),'primary_device_episodes':len(eps),
 'known_activation':sum(e['known_activation_transition']=='1' for e in eps),
 'completed_with_known_activation':sum(e['known_activation_transition']=='1' and e['completion_observed']=='1' for e in eps),
 'strict_stove_links':len(prim),'cooking_activity_groups':len(counts),'multiplicity_ratio':len(prim)/len(counts),
 'unambiguous_grouping':True,'verified_forgotten_task_onset':'NOT_ESTABLISHED'},
 'scope':'Secondary reanalysis of saved output archives, not independent source reannotation or new model training.'}
(out/'16_consolidated_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
