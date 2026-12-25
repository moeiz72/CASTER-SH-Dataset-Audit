"""Run with python audit.py path/to/CASTER_SH_PhaseE11C_KTA_Results.zip output_dir.
Annotation-only, retrospective procedural proxies; not cognitive labels."""
import csv, hashlib, io, json, re, statistics, sys, zipfile
from pathlib import Path
from collections import Counter, defaultdict
from xml.etree import ElementTree as ET

source=Path(sys.argv[1]); out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
def save(name,rows):
    with (out/name).open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
def norm(x):return re.sub(r'[^a-z0-9]+','_',x.strip().lower()).strip('_')
def transition(l,d):
    if d=='fridge':
        if re.match(r'^open_fridge(?:_|$)',l):return 'activate'
        if re.match(r'^close_fridge(?:_|$)',l):return 'complete'
    else:
        if re.match(r'^turn_on_hotplate(?:_|$)',l):return 'activate'
        if re.match(r'^turn_off_hotplate(?:_|$)',l):return 'complete'
rules={
 'fridge_departure':('fridge',r'^walk_fridge_(?!fridge(?:_|$))\w+'),
 'fridge_milk_placement':('fridge',r'^put_milk_table(?:_|$)'),
 'stove_first_serving_pour':('stove',r'^pour_saucepan_paper_cup(?:\d+)?(?:_|$)'),
 'stove_cup_preparation':('stove',r'^take_paper_cups?_?\d*_table(?:_|$)'),
}
# Rules fixed for this descriptive audit after earlier exploration; no confirmatory claim.
actions=[]; runs=[]; anchors=[]; pairs=[]; cases=[]; gaps=[]
with zipfile.ZipFile(source) as z:
    payload=z.read('KTA_original_annotations.zip')
    rec=list(csv.DictReader(io.StringIO(z.read('recovered_annotations.csv').decode())))
    with zipfile.ZipFile(io.BytesIO(payload)) as q:
        assert all(hashlib.sha256(q.read(r['name'])).hexdigest()==r['sha256'] for r in rec)
        for n in sorted(q.namelist()):
            if not n.endswith('.eaf'):continue
            m=re.fullmatch(r'(s\d+)-kta(_error)?\.eaf',Path(n).name);assert m,n
            person=m[1]; condition='error' if m[2] else 'normal'; run=person+'_'+condition
            root=ET.fromstring(q.read(n)); times={x.get('TIME_SLOT_ID'):int(x.get('TIME_VALUE'))/1000 for x in root.iter('TIME_SLOT') if x.get('TIME_VALUE')}
            tiers=[(t.get('TIER_ID'),list(t.iter('ALIGNABLE_ANNOTATION'))) for t in root.iter('TIER')]
            active=[(t,a) for t,a in tiers if a]
            assert len(active)==1,(n,[(t,len(a)) for t,a in active])
            tier,aa=active[0]
            # Single nonempty timed tier. S004 error has misnamed action tier.
            rr=[]
            for a in aa:
                label=a.find('ANNOTATION_VALUE').text or ''
                s,e=times[a.get('TIME_SLOT_REF1')],times[a.get('TIME_SLOT_REF2')]
                assert 0<=s<=e
                rr.append(dict(run=run,participant=person,condition=condition,tier=tier,row=a.get('ANNOTATION_ID'),start_s=s,end_s=e,label=label.strip(),norm=norm(label)))
            rr.sort(key=lambda x:(x['start_s'],x['end_s']))
            assert rr
            actions.extend(rr)
            # Quantify gaps and overlaps, including all target-free traces.
            gg=[max(0,b['start_s']-a['end_s']) for a,b in zip(rr,rr[1:])]
            oo=[max(0,a['end_s']-b['start_s']) for a,b in zip(rr,rr[1:])]
            runs.append(dict(run=run,participant=person,condition=condition,tier=tier,tier_repair=tier!='action',n_actions=len(rr),start_s=rr[0]['start_s'],end_s=rr[-1]['end_s'],gap_total_s=sum(gg),gap_max_s=max(gg,default=0),overlap_total_s=sum(oo)))
            for rule,(device,pat) in rules.items():
                events=[dict(a,kind=transition(a['norm'],device)) for a in rr if transition(a['norm'],device)]
                # First milestone, regardless of whether activation is recorded: avoids silently discarding missing activation.
                hit=next((a for a in rr if re.match(pat,a['norm'])),None)
                row=dict(run=run,participant=person,condition=condition,tier=tier,device=device,rule=rule,n_transitions=len(events),ref_row=hit['row'] if hit else '',ref_s=hit['start_s'] if hit else '',ref_label=hit['label'] if hit else '',state='NO_REFERENCE' if not hit else 'UNKNOWN',reason='',activation_end_s='',completion_end_s='',available_s='',unlabeled_gap_s='',max_gap_s='',h15='',h30='',h60='',h120='',completed_after_reference='',trace_end_s=rr[-1]['end_s'])
                if not hit:
                    row['reason']='milestone_not_observed';anchors.append(row);continue
                t=hit['start_s']
                pending=None; latest_a=None; latest_c=None; state='UNKNOWN'; bad=False
                for x in events:
                    if x['start_s']>=t:break
                    if x['end_s']>t:bad=True;break
                    if x['kind']=='activate':
                        if pending is not None:bad=True
                        pending=x;latest_a=x;latest_c=None;state='OPEN'
                    elif pending is not None:
                        latest_c=x;pending=None;state='CLOSED'
                    else:
                        bad=True
                if bad or latest_a is None:
                    row['reason']='unmatched_or_ambiguous_transition' if bad else 'no_observed_activation_before_milestone'
                else:
                    row['state']=state
                    row['activation_end_s']=latest_a['end_s']
                    row['completion_end_s']=latest_c['end_s'] if latest_c else ''
                    row['available_s']=round(t-latest_a['end_s'],6)
                    # Coverage in the interval from completed activation to milestone, including annotation gaps.
                    cursor=latest_a['end_s']; holes=[]
                    for a in rr:
                        if a['end_s']<=cursor:continue
                        if a['start_s']>=t:break
                        lo=max(a['start_s'],latest_a['end_s'])
                        if lo>cursor:holes.append(lo-cursor)
                        cursor=max(cursor,min(t,a['end_s']))
                    if cursor<t:holes.append(t-cursor)
                    row['unlabeled_gap_s']=round(sum(holes),6);row['max_gap_s']=round(max(holes,default=0),6)
                    for h in [15,30,60,120]:row['h'+str(h)]=row['available_s']>=h
                    row['completed_after_reference']=any(x['kind']=='complete' and x['start_s']>=t for x in events)
                    row['reason']='annotation-derived state; not device ground truth'
                anchors.append(row)

primary={'fridge_departure','stove_first_serving_pour'}
for r in anchors:
    if r['rule'] in primary and r['state']=='OPEN':
        mate=next(x for x in anchors if x['participant']==r['participant'] and x['condition']=='normal' and x['rule']==r['rule'])
        cases.append(dict(**r,paired_normal_state=mate['state'],paired_normal_ref_s=mate['ref_s'],paired_normal_activation_end_s=mate['activation_end_s'],paired_normal_completion_end_s=mate['completion_end_s']))
for rule in rules:
 for subject in sorted({x['participant'] for x in runs}):
    a,b=[next(x for x in anchors if x['rule']==rule and x['participant']==subject and x['condition']==c) for c in ['normal','error']]
    pairs.append(dict(participant=subject,rule=rule,normal_state=a['state'],error_state=b['state'],normal_available_s=a['available_s'],error_available_s=b['available_s'],error_later_completion=b['completed_after_reference']))
summary=[]
for rule in rules:
 for condition in ['normal','error','all']:
    ss=[x for x in anchors if x['rule']==rule and (condition=='all' or x['condition']==condition)]
    cc=Counter(x['state'] for x in ss)
    summary.append(dict(rule=rule,condition=condition,n=len(ss),closed=cc['CLOSED'],open=cc['OPEN'],unknown=cc['UNKNOWN'],no_reference=cc['NO_REFERENCE'],open_with_later_completion=sum(x['state']=='OPEN' and x['completed_after_reference'] is True for x in ss)))
coverage=[]
for r in anchors:
 if r['rule'] in primary and r['state'] in ('OPEN','CLOSED'):
    for h in [1,5,15,30,60,120]:
        # coverage before milestone is not necessarily all at-risk time for resolved negatives.
        # Live risk set at a landmark excludes episodes already resolved before it.
        t=r['ref_s']-h
        eligible=t>=r['activation_end_s'] and (r['completion_end_s']=='' or t<r['completion_end_s'])
        rr=[a for a in actions if a['run']==r['run']]
        # Count only observations fully available between activation end and landmark; no future events.
        n=sum(a['end_s']<=t and a['start_s']>=r['activation_end_s'] for a in rr) if eligible else 0
        coverage.append(dict(run=r['run'],rule=r['rule'],state_at_ref=r['state'],horizon_s=h,landmark_s=t,at_risk_at_landmark=eligible,complete_annotation_actions_since_activation=n,retrospective_landmark=True))
risk=[]
for rule in primary:
 for h in [1,5,15,30,60,120]:
    x=[r for r in coverage if r['rule']==rule and r['horizon_s']==h and r['at_risk_at_landmark']]
    risk.append(dict(rule=rule,horizon_s=h,positive=sum(r['state_at_ref']=='OPEN' for r in x),negative=sum(r['state_at_ref']=='CLOSED' for r in x)))
save('run_inventory.csv',runs);save('all_actions.csv',actions);save('reference_audit.csv',anchors);save('paired_comparison.csv',pairs);save('reference_summary.csv',summary);save('primary_open_cases.csv',cases);save('retrospective_risk_sets.csv',coverage);save('risk_set_summary.csv',risk)
(out/'manifest.json').write_text(json.dumps(dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),annotation_bundle_sha256=hashlib.sha256(payload).hexdigest(),member_hashes_verified=len(rec),rules=rules,limitations=['Post hoc rule definitions; no independent adjudication.','Timestamps reflect annotations; future milestone timing not known online.','OPEN at milestone is not clinical forgetting or a verified hazardous state.','No independent sensor/video validation; no model fit or statistical performance claims.']),indent=2))
print('RUNS',len(runs),'ACTIONS',len(actions),'max gaps',max(r['gap_max_s'] for r in runs),'max overlap',max(r['overlap_total_s'] for r in runs))
for x in summary: print(x)
print('CASES',cases)
print('RISK',risk)
