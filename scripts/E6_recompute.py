"""Consolidate executed audit artifacts; no new raw processing or prediction fitting.
Usage: python recompute.py <directory containing E4,E5,E5B,E3C zips> <output directory>
"""
import csv,io,json,sys,zipfile,hashlib,math
from pathlib import Path
from collections import Counter
src=Path(sys.argv[1]); out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
names={
'E4':'CASTER_SH_PhaseE4_Consolidated_Evidence.zip',
'E5':'CASTER_SH_PhaseE5_Preliminary_Code_Aware_Correction.zip',
'E5B':'CASTER_SH_PhaseE5B_Real_Data_Audit_Results.zip',
'E3C':'CASTER_SH_PhaseE3C_Orange4Home_Pseudoreplication_Results.zip'}
z={k:zipfile.ZipFile(src/v) for k,v in names.items()}
def js(k,n):return json.loads(z[k].read(n))
def rows(k,n):return list(csv.DictReader(io.StringIO(z[k].read(n).decode('utf-8-sig'))))
def write(n,rs):
 with (out/n).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
write('source_manifest.csv',[dict(phase=k,filename=v,sha256=hashlib.sha256((src/v).read_bytes()).hexdigest()) for k,v in names.items()])
a=js('E5','summary.json'); b=js('E5B','primary/summary.json'); c=js('E5B','sensitivity/summary.json'); o=js('E3C','11_summary.json'); old=js('E4','tables/16_consolidated_summary.json')
assert b==c and a['unique_distinct_event_ids']==b['unique_marker_links']
ar=rows('E5B','primary/aggregate_linkage.csv')
class_counts=[]
for cl,n in b['aggregate_classes'].items():
 nlink=sum(r['class']==cl and r['status']=='unique_code_link' for r in ar)
 class_counts.append(dict(error_type=cl,published_rows=n,unique_code_links=nlink,accepted_distinct_events=b['accepted_events_by_class'].get(cl,0),accepted_fraction=b['accepted_events_by_class'].get(cl,0)/n,unmatched=sum(r['class']==cl and r['status']=='no_exact_match' for r in ar),ambiguous=sum(r['class']==cl and r['status']=='ambiguous_test_rows' for r in ar)))
write('CASAS_class_recovery.csv',class_counts)
write('CASAS_window_counts.csv',b['window_counts'])
write('Orange4Home_device_episodes.csv',rows('E4','tables/11_Orange4Home_task_summary.csv'))
write('Orange4Home_grouped_support.csv',rows('E3C','09_test_support_by_unit.csv'))
write('RF_contemporaneous_marker_case_study.csv',rows('E4','tables/05_RF_validation_locked_test_metrics.csv'))
write('RF_exploratory_common_cap.csv',rows('E4','tables/07_RF_posthoc_common_cap.csv'))
write('RF_participant_uncertainty.csv',rows('E4','tables/08_RF_paired_uncertainty.csv'))
schema=[]
for mode in ('primary','sensitivity'):
 r=rows('E5B',mode+'/test_schema_audit.csv')
 schema.append(dict(mode=mode,test_files=len({x['path'] for x in r}),supported_files=len({x['path'] for x in r if x['status']=='supported'}),unique_error_type_links=b['aggregate_linkage']['unique_code_link'],accepted_omissions=b['accepted_events_by_class']['omission']))
write('schema_sensitivity.csv',schema)
n0=math.ceil(math.log(.05)/math.log(.99))
assert n0==299
summary=dict(CASAS=dict(annotation_rows=b['annotation_rows'],unique_marker_links=b['unique_marker_links'],marker_link_rate=b['unique_marker_links']/b['annotation_rows'],ambiguous=a['match_status']['ambiguous'],unique_individual_links=a['unique_link_rows_with_exactly_one_individual_recording_match'],aggregate_rows=b['aggregate_rows'],accepted_label_events=sum(b['accepted_events_by_class'].values()),omission_rows=b['aggregate_classes']['omission'],accepted_omission_events=b['accepted_events_by_class']['omission'],omission_windows=[x for x in b['window_counts'] if x['class']=='omission'],source_normal_recordings=b['source_normal_recordings_without_marker'],normal_participants=b['source_normal_participants_without_marker'],zero_verified_cognitive_forgetting_or_hazard_deadlines=True),Orange4Home=o,minimum_independent_negatives_for_zero_FP_95pct_upper_at_1pct=n0)
(out/'summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
