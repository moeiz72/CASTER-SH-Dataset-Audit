import zipfile,csv,io,collections,re,json,sys
from pathlib import Path
src=Path(sys.argv[1])
out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
z=zipfile.ZipFile(src)
def rows(n):return csv.DictReader(io.TextIOWrapper(z.open(n),encoding='utf-8-sig'))
# Accept dash, underscore or whitespace before the numeric code. Preserve the qualifier.
# No semantic inference from a numeric code or from "time"/"sensor".
rx=re.compile(r'\berror\s*[-_]?\s*(\d+)\s*\(\s*([^()]+?)\s*\)',re.I)
def tokens(s):return frozenset((x,y.strip().lower()) for x,y in rx.findall(s))
def token_text(ts):return ';'.join(f'error-{x}({y})' for x,y in sorted(ts))
a=list(rows('annotation_rows.csv'))
raw_index=collections.defaultdict(list);raw_errors=[];nonempty_err=0;unparsed=[]
for r in rows('raw_events.csv'):
 t=tokens(r['trailing'])
 if 'error' in r['trailing'].lower():
  nonempty_err+=1
  if not t:unparsed.append({k:r[k] for k in ('path','line','timestamp','trailing')})
 if t:
  q={k:r[k] for k in ('participant_norm','path','line','sensor_norm','status_norm','timestamp','trailing','event_id')}
  q['tokens']=t;raw_errors.append(q);raw_index[(r['participant_norm'],r['sensor_norm'],r['status_norm'])].append(q)
# Independently cross-check exact timestamp+sensor+status+code set in activity recording files.
# Some releases may repeat records or have alternative groupings, so duplicates are explicit.
import datetime
def time_norm(x):
 try:return datetime.datetime.fromisoformat(x.strip()).isoformat(sep=' ',timespec='microseconds')
 except ValueError:return x.strip()
def norm_sensor(x):return x.strip().upper()
def norm_status(x):return x.strip().upper()
individual=collections.defaultdict(list);ind_raw_count=0
for r in rows('individual_recording_events.csv'):
 t=tokens(r['trailing'])
 if not t:continue
 ind_raw_count+=1
 m=re.search(r'/P0*(\d+)\.txt$',r['recording_path'],re.I)
 if not m:continue
 k=(str(int(m[1])),time_norm(r['timestamp_text']),norm_sensor(r['sensor']),norm_status(r['status']),t)
 individual[k].append(r['recording_path'])
links=[];errors=collections.Counter();duplicates=collections.Counter()
for r in a:
 t=tokens(r['error_raw'])
 candidates=[x for x in raw_index[(r['participant_norm'],r['sensor_norm'],r['status_norm'])] if t and x['tokens']==t]
 sub=[x for x in raw_index[(r['participant_norm'],r['sensor_norm'],r['status_norm'])] if t and t<=x['tokens']]
 status='unique' if len(candidates)==1 else 'ambiguous' if candidates else 'no_match'
 q={'annotation_line':r['annotation_line'],'participant':r['participant_norm'],'activity':r['activity_norm'],'sensor':r['sensor_norm'],'status':r['status_norm'],'raw_error_codes':r['error_raw'],'normalized_codes':token_text(t),'exact_candidates':len(candidates),'subset_candidates':len(sub),'match_status':status,
    'candidate_event_ids':';'.join(x['event_id'] for x in candidates),'candidate_timestamps':';'.join(x['timestamp'] for x in candidates),'unique_raw_event_id':'','unique_timestamp':'','individual_file_count':'','individual_paths':''}
 if status=='unique':
  x=candidates[0];duplicates[x['event_id']]+=1
  ik=(x['participant_norm'],time_norm(x['timestamp']),x['sensor_norm'],x['status_norm'],x['tokens'])
  paths=individual.get(ik,[])
  q.update({'unique_raw_event_id':x['event_id'],'unique_timestamp':x['timestamp'],'individual_file_count':len(paths),'individual_paths':';'.join(paths)})
 links.append(q)
 errors[status]+=1
def write(n,rs,fields=None):
 rs=list(rs);fields=fields or list(dict.fromkeys(k for r in rs for k in r)) or ['empty']
 with (out/n).open('w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rs)
write('code_aware_annotation_matches.csv',links)
write('unparsed_raw_error_text.csv',unparsed)
unique=[r for r in links if r['match_status']=='unique']
summary={'annotation_rows':len(a),'annotation_parseable':sum(bool(tokens(r['error_raw'])) for r in a),'raw_rows_containing_error_text':nonempty_err,'raw_rows_with_parseable_error_codes':len(raw_errors),'individual_rows_with_parseable_error_codes':ind_raw_count,'match_status':dict(errors),'unique_distinct_event_ids':len(duplicates),'unique_link_rows_with_individual_recording_match':sum(int(r['individual_file_count'])>0 for r in unique),'unique_link_rows_with_exactly_one_individual_recording_match':sum(int(r['individual_file_count'])==1 for r in unique),'unique_metadata_participants':len({r['participant'] for r in unique}),'interpretation':'Exact source-code + participant/sensor/status match yields candidate timestamped published error marker. No independently verified cognitive forgetting onset, hazard deadline, error class mapping, or prospective eligibility is established by code matching.'}
(out/'summary.json').write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
print('No match:',[r for r in links if r['match_status']=='no_match'][:3])
