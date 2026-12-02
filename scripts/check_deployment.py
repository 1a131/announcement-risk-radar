"""Anonymous cloud-side checks for the deployed dashboard and public data source."""
import datetime as dt,json,urllib.request,urllib.parse
BASE='https://1a131.github.io/announcement-risk-radar/'
report={'website':BASE,'checks':[]}
for path in ['', 'app.js', 'style.css', 'data/rules.json', 'data/events.json', 'scoring-rules.pdf']:
    try:
        request=urllib.request.Request(BASE+path,headers={'User-Agent':'Mozilla/5.0','Cache-Control':'no-cache'})
        with urllib.request.urlopen(request,timeout=25) as response:
            body=response.read();item={'path':path or '/','status':response.status,'bytes':len(body),'ok':response.status==200}
            if path=='scoring-rules.pdf':
                item.update({'contentType':response.headers.get('Content-Type'),'isPdf':body.startswith(b'%PDF-')})
                item['ok']=item['ok'] and item['isPdf'] and 'application/pdf' in (item['contentType'] or '')
            if path=='data/events.json':
                state=json.loads(body);item.update({'events':len(state['events']),'windowEnd':state['meta']['windowEnd'],'lastSuccessAt':state['meta'].get('lastSuccessAt'),'writerVerifiedAt':state['meta'].get('writerVerifiedAt')})
    except Exception as e:item={'path':path or '/','ok':False,'error':str(e)}
    report['checks'].append(item)
try:
    end=dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date().isoformat()
    fields={'pageNum':1,'pageSize':30,'column':'szse','tabName':'fulltext','plate':'','stock':'','searchkey':'立案','secid':'','category':'','trade':'','seDate':'2026-11-01~'+end,'sortName':'time','sortType':'asc','isHLtitle':'false'}
    request=urllib.request.Request('https://www.cninfo.com.cn/new/hisAnnouncement/query',data=urllib.parse.urlencode(fields).encode(),headers={'User-Agent':'Mozilla/5.0','Referer':'https://www.cninfo.com.cn/'})
    with urllib.request.urlopen(request,timeout=25) as response:
        data=json.load(response);report['source']={'ok':'totalAnnouncement' in data,'count':data.get('totalAnnouncement')}
except Exception as e:report['source']={'ok':False,'error':str(e)}
print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
raise SystemExit(0 if all(c['ok'] for c in report['checks']) and report['source']['ok'] else 1)
