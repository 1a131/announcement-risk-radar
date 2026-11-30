"""Daily cloud acquisition and persistent historical merge for the alternative host."""
import datetime as dt,json,pathlib,subprocess,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
TZ=dt.timezone(dt.timedelta(hours=8))

def merge_history(old,batch):
    if not batch['meta'].get('queryComplete'):raise ValueError('Incomplete source queries: preserve prior published data')
    if batch['meta']['windowStart']>old['meta']['windowEnd']:raise ValueError('Coverage gap: backfill required')
    history={e['id']:e for e in old['events']}
    for e in batch['events']:
        prev=history.get(e['id'])
        if not prev or not prev.get('score') or e.get('score'):history[e['id']]=e
    rows=sorted(history.values(),key=lambda e:(e['disclosedAt'],e['id']),reverse=True)
    meta={**old['meta'],**batch['meta'],'windowStart':old['meta']['windowStart'],'windowEnd':max(old['meta']['windowEnd'],batch['meta']['windowEnd']),'verifiedCount':sum(bool(e.get('score')) for e in rows),'writerVerifiedAt':dt.datetime.now(TZ).isoformat(),'schedule':{'is_enabled':True,'provider':'GitHub Actions','timezone':'Asia/Shanghai','time':'23:30'}}
    return {'events':rows,'meta':meta}

def main():
    file=ROOT/'data/seed.json';old=json.loads(file.read_text(encoding='utf-8'))
    today=dt.datetime.now(TZ).date();end=today.isoformat()
    start=max('2026-11-01',min((today-dt.timedelta(days=2)).isoformat(),old['meta']['windowEnd']))
    batch_file=ROOT/'data/batch.json'
    run=subprocess.run([sys.executable,str(ROOT/'scripts/collect.py'),'--start',start,'--end',end,'--output',str(batch_file)])
    if run.returncode:raise SystemExit(run.returncode)
    updated=merge_history(old,json.loads(batch_file.read_text(encoding='utf-8')))
    temporary=file.with_suffix('.json.tmp');temporary.write_text(json.dumps(updated,ensure_ascii=False,separators=(',',':')),encoding='utf-8');temporary.replace(file)
    check=json.loads(file.read_text(encoding='utf-8'))
    assert len(check['events'])==len(updated['events'])
    print(json.dumps({'ok':True,'added':len(updated['events'])-len(old['events']),'total':len(updated['events']),'through':updated['meta']['windowEnd']}))

if __name__=='__main__':main()
