"""E13 secondary consolidation. Usage: python consolidate.py E9.zip E11A.zip E11C.zip E12.zip OUTPUT_DIR"""
import csv, hashlib, io, json, sys, zipfile
from pathlib import Path
from collections import Counter
paths=[Path(p) for p in sys.argv[1:5]];out=Path(sys.argv[5]);out.mkdir(parents=True,exist_ok=True)
def j(z,n):return json.loads(z.read(n))
def c(z,n):return list(csv.DictReader(io.StringIO(z.read(n).decode())))
def write(n,rows):
    with (out/n).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
with zipfile.ZipFile(paths[0]) as e9,zipfile.ZipFile(paths[1]) as e11a,zipfile.ZipFile(paths[2]) as e11c,zipfile.ZipFile(paths[3]) as e12:
    a=j(e9,'summary.json');b=j(e11a,'audit_decision.json');d=j(e11c,'audit_decision.json');q=j(e11c,'acquisition.json');m=j(e12,'manifest.json')
    assert m['source_sha256']==sha(paths[2])
    assert m['annotation_bundle_sha256']==hashlib.sha256(e11c.read('KTA_original_annotations.zip')).hexdigest()
    f=c(e11a,'schema_audit.csv'); f=[r for r in f if r['status']=='inventory_only_no_verified_interval_schema']
    assert len(f)==19
    refs=c(e12,'reference_audit.csv');primary=[r for r in refs if r['rule'] in ('fridge_departure','stove_first_serving_pour')]
    cnt=Counter(r['state'] for r in primary)
    assert len(primary)==48 and cnt=={'CLOSED':39,'OPEN':2,'UNKNOWN':2,'NO_REFERENCE':5}
    assert len(c(e12,'run_inventory.csv'))==24
    src=[dict(phase=p,archive=x.name,sha256=sha(x),bytes=x.stat().st_size) for p,x in zip(['E9','E11A','E11C','E12'],paths)]
    write('source_manifest.csv',src)
    evidence=c(e9,'cross_dataset_evidence.csv')
    for r in evidence:
        r['verified_cognitive_onsets']='not established';r['verified_hazard_deadlines']='not established'
    evidence.extend([
       dict(dataset='KTA revised 2024',source_unit='label rows in inspected classifier files',source_count=sum(int(r['rows']) for r in f),intermediate_unit='label files',intermediate_count=len(f),target_unit='timed object-specific target transitions recovered',target_count=b['candidate_transitions'],prior_60s_unit='not assessable from inspected labels',prior_60s_count='',verified_cognitive_onsets='not established',verified_hazard_deadlines='not established',forecast_target='none; two feature archives exceeded inspection limit'),
       dict(dataset='KTA original 2020',source_unit='paired normal/erroneous executions',source_count=24,intermediate_unit='run-device combinations at primary rules',intermediate_count=len(primary),target_unit='open-state procedural proxy candidates',target_count=cnt['OPEN'],prior_60s_unit='positive candidate in retrospective 60s risk set (stove only)',prior_60s_count=1,verified_cognitive_onsets='not established',verified_hazard_deadlines='not established',forecast_target='retrospective procedural landmark; no prediction fitted')])
    write('cross_release_evidence.csv',evidence)
    metrics=[r for r in c(e9,'CaptainCook4D_horizon_consistent_metrics.csv') if r['horizon']=='60' and float(r['budget']) in (.01,.02)]
    write('captain_60s_replay.csv',metrics)
    write('kta_reference_summary.csv',c(e12,'reference_summary.csv'));write('kta_risk_set_summary.csv',c(e12,'risk_set_summary.csv'))
    write('kta_primary_open_cases.csv',c(e12,'primary_open_cases.csv'))
    orig=c(e9,'proposed_episode_schema.csv')
    orig+=[dict(field='reference_interval_lower_upper',definition='Adjudicated uncertainty bounds, distinct from hazard deadline',requirement='Required when exact reference is uncertain'),dict(field='reviewer_and_agreement',definition='Independent blinded reviewers, disagreement and adjudication record',requirement='Required for independently established reference'),dict(field='label_eligibility_reason',definition='Confirmed/proxy/unknown/censored/not at risk, with reason',requirement='Required'),dict(field='source_version_and_hash',definition='Raw release, version, immutable checksum and processing lineage',requirement='Required'),dict(field='event_available_timestamp',definition='Time observation becomes available to the prediction system, not merely occurrence time',requirement='Required for online evaluation')]
    write('minimum_episode_schema.csv',orig)
    (out/'summary.json').write_text(json.dumps(dict(casas=a['casas'],orange4home=a['orange4home'],captaincook4d=a['captaincook4d'],kta_revised=dict(files=len(f),rows=sum(int(r['rows']) for r in f),timed_transitions=b['candidate_transitions']),kta_original=dict(recovery_files=q['extracted_member_count'],range_bytes=q['received'],episodes=d['candidate_episodes'],run_device_primary_counts=dict(cnt),action_rows=sum(int(r['n_actions']) for r in c(e12,'run_inventory.csv'))),scope='Five release-level assessments, four dataset families; original and revised KTA are overlapping releases, not independent cohorts. No new model training or independent annotation.'),indent=2))
