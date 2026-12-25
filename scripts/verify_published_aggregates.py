"""Verify selected current manuscript claims using bundled aggregate outputs.
No raw-data rerun, confidence-interval re-estimation or source licence validation."""
from pathlib import Path
import csv, json, math
R=Path(__file__).resolve().parents[1]
def rows(n):return list(csv.DictReader((R/n).open(encoding='utf-8-sig')))
def js(n):return json.loads((R/n).read_text())
def check(x,e,label):
    if isinstance(e,(float,int)):assert math.isclose(float(x),e,rel_tol=1e-8,abs_tol=1e-10),(label,x,e)
    else:assert x==e,(label,x,e)
    print('PASS',label)
s=next(x for x in rows('results/CASAS/split_support.csv') if x['split']=='test')
for k,v in dict(participants=49,recording_files=100,event_rows=3847,positive_rows=58,other_rows=3789,positive_participants=28).items():check(s[k],v,'CASAS '+k)
for x in rows('results/CASAS/schema_repair_sensitivity.csv'):
 for k,v in dict(unique_raw_marker_links=705,aggregate_unique_links=25,accepted_omission_markers=5,eligible_60s_marker_windows=3,verified_forgetting_onsets=0).items():check(x[k],v,'CASAS '+x['mode']+' '+k)
 check(x['supported_files'],138 if x['mode']=='primary' else 489,'CASAS supported files')
for x in rows('results/CASAS/locked_test_metrics.csv'):
 check(float(x['tp'])/58,float(x['recall']),'CASAS recall '+x['features'])
 check(float(x['fp'])/3789,float(x['fpr']),'CASAS FPR '+x['features'])
c=rows('results/CASAS/cluster_intervals.csv')
check(len(c),9,'CASAS cluster interval count')
for x in c:check(x['valid_replicates'],5000,'CASAS bootstrap '+x['features']+'/'+x['metric'])
j=js('results/Orange4Home/E3C_summary.json')
check(j['E3B_activity_intervals'],493,'Orange4Home activities')
check(j['E3B_primary_episodes_all_tasks'],345,'Orange4Home episodes')
check(j['primary_fragmentation']['pulse_count'],202,'Orange4Home pulses')
check(j['primary_fragmentation']['all_cooking_activities'],19,'Orange4Home cooking groups')
j=js('results/CaptainCook4D/E8B_summary.json')
for k,v in dict(source_missing_rows=285,source_normal_edge_instances=2270,source_normal_edges_predecessor_not_completed=117).items():check(j[k],v,'CaptainCook4D '+k)
check(j['status_counts']['eligible'],164,'CaptainCook4D graph references')
for x in rows('results/CaptainCook4D/test_metrics.csv'):
 if x['objective']!='timely':continue
 check(x['positive_episodes'],107,'CaptainCook4D positive count')
 check(x['negative_episodes'],3304,'CaptainCook4D negative count')
 check(float(x['timely_tp'])/107,float(x['timely_recall']),'CaptainCook4D recall '+x['model']+' '+x['budget'])
 check(float(x['fp'])/3304,float(x['fpr']),'CaptainCook4D FPR '+x['model']+' '+x['budget'])
 if float(x['budget'])==.02 and x['model'] in ['RandomForest','RF_Dynamic']:
  check(x['fp'],31 if x['model']=='RandomForest' else 38,'CaptainCook4D 2% false positives '+x['model'])
  check(x['timely_tp'],4 if x['model']=='RandomForest' else 6,'CaptainCook4D 2% true positives '+x['model'])
j=js('results/CaptainCook4D/timely_detection_overlap.json')
check(j['wait_history_shared'],1,'CaptainCook4D shared timely case')
check(j['distinct_timely_episodes_across_models'],2,'CaptainCook4D distinct timely cases')
q=rows('results/KTA/revised_subset_summary.csv')
check(sum(int(x['tabular_profiled']) for x in q),38,'Revised KTA files')
check(sum(int(x['rows']) for x in q if x['kind']=='labels'),160706,'Revised KTA label rows')
check(sum(int(x['temporal_candidate_columns']) for x in q),0,'Revised KTA time columns')
check(sum(int(x['device_candidate_columns']) for x in q),0,'Revised KTA device columns')
q=rows('results/KTA/original_candidate_spans.csv')
check(next(x['available_s'] for x in q if x['device']=='stove'),543.729,'Original KTA stove span')
check(next(x['available_s'] for x in q if x['device']=='fridge'),1.4,'Original KTA fridge span')
print('All aggregate checks passed.')
