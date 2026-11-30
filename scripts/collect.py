"""CNINFO public-announcement collector. No model key required. See UPDATE_GUIDE.md."""
import argparse, concurrent.futures, datetime as dt, html, io, json, os, pathlib, re, sys, time, urllib.parse, urllib.request
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '.python-deps'))
from pypdf import PdfReader
TZ = dt.timezone(dt.timedelta(hours=8))
HEADERS = {'User-Agent':'Mozilla/5.0 (compatible; AnnouncementResearch/1.0)', 'Referer':'https://www.cninfo.com.cn/'}

def request(url, data=None, headers=None):
    last = None
    for n in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, headers={**HEADERS, **(headers or {})}), timeout=35) as r:
                return r.read()
        except Exception as e:
            last=e; time.sleep(1+n*2)
    raise last

def clean(s):
    return html.unescape(re.sub('<[^>]+>', '', s or '')).strip()

def query(keyword, start, end, page=1):
    fields={'pageNum':page,'pageSize':30,'column':'szse','tabName':'fulltext','plate':'','stock':'','searchkey':keyword,'secid':'','category':'','trade':'','seDate':start+'~'+end,'sortName':'time','sortType':'asc','isHLtitle':'false'}
    data=json.loads(request('https://www.cninfo.com.cn/new/hisAnnouncement/query',urllib.parse.urlencode(fields).encode()))
    if not isinstance(data,dict) or 'totalAnnouncement' not in data or not isinstance(data.get('announcements'),(list,type(None))):
        raise ValueError('Unexpected CNINFO response')
    total=int(data['totalAnnouncement'])
    items=data.get('announcements') or []
    if total>0 and not items: raise ValueError('Empty page with nonzero total')
    return total,items

def classify(title,rules):
    if re.search('投资者适当性|可转换公司债券.*(赎回|交易异常)|可转债.*(赎回|交易异常)|上市公司.*管理制度|风险管理制度|募集说明书|招股说明书|法律意见书|核查意见|股票.*上市公告书',title): return None
    return next((c for c in rules['categories'] if re.search(c['pattern'],title)),None)

def score(title,text,category):
    base=category['base']; impact=0; ratio=None; progression=0; relief=0
    # Only a local, explicit event-amount/net-asset statement is allowed; ordinary report ratios are ignored.
    ratio_evidence=None
    for sentence in re.split(r'[。；\n]',text):
        if not re.search(r'(?:诉讼|仲裁|涉案|涉诉|逾期|冻结).{0,100}?(?:金额|总额|合计)|(?:诉讼金额|仲裁金额|逾期金额|冻结金额|涉案金额|涉诉金额)',sentence): continue
        if not re.search(r'\d[\d,.，]*\s*(?:亿|万)?元',sentence): continue
        match=re.search(r'(?:占|达到)[^。；\n]{0,50}?净资产(?:绝对值)?(?:的)?\s*(\d+(?:\.\d+)?)\s*[%％]',sentence)
        if not match: continue
        context=sentence[max(0,match.start()-15):match.end()+8]
        if re.search(r'超过|不超过|低于|不低于|未达到|不足|不满|以上|以下|负值',context): continue
        ratio=float(match.group(1)); impact=2 if ratio>=20 else 1 if ratio>=5 else 0; ratio_evidence=sentence[max(0,match.start()-180):match.end()+60]; break
    if re.search('收到.*行政处罚决定书|生效判决|收到.*终止上市决定|收到.*终止上市.*决定',title) and re.search('行政处罚决定书|生效|终止上市',text): progression=1
    residual=bool(re.search('部分|新增|尚未|仍有|未解除|继续|申请撤销|拟撤销|拟解除|申请解除|拟撤诉',title) or re.search('解除.*冻结.*(?:及|暨|与).*冻结|撤销.*风险警示.*(?:实施|其他风险)',title))
    if re.search('撤销.*风险警示|解除(?:司法|轮候|银行账户|公司银行账户|账户|股份|股权|资产)?冻结|撤回.*申请|撤诉|结案|清偿完毕|全部.*解除',title) and not residual:
        relief=base-1; impact=progression=0
    value=min(10,max(1,base+impact+progression-relief))
    return {'value':value,'base':base,'impact':impact,'progression':progression,'relief':relief,'ratio':ratio,'ratioEvidence':ratio_evidence,'residual':residual}

def parse_event(item,rules,cache):
    title=clean(item.get('announcementTitle')); cat=classify(title,rules)
    if not cat: return None
    code=item.get('secCode','')
    if not re.fullmatch(r'(?:00|30|60|68|43|83|87|88|92)\d{4}',code): return None
    ident=str(item['announcementId']); pdf_url='https://static.cninfo.com.cn/'+item['adjunctUrl'].lstrip('/')
    path=cache/(ident+'.json')
    if path.exists():
        saved=json.loads(path.read_text(encoding='utf-8'))
        if saved.get('parserRevision')==3: return saved
    text=''; error=None
    try:
        body=request(pdf_url)
        reader=PdfReader(io.BytesIO(body))
        # Long prospectuses are excluded. Retain up to 60 pages and explicitly flag truncation.
        text='\n'.join(p.extract_text() or '' for p in reader.pages[:60])
        truncated=len(reader.pages)>60
        if len(re.sub(r'\s','',text))<80: raise ValueError('PDF text unavailable; OCR/manual review required')
    except Exception as e: error=type(e).__name__+': '+str(e); truncated=False
    normalized=re.sub(r'[ \t\r\f\v]+',' ',text)
    compact=re.sub(r'\s+','',text)
    evidence=[]
    for segment in re.split(r'(?<=[。；！？])',compact):
        if re.search(cat['pattern'],segment) and 15<=len(segment)<=900 and not re.search('本公司及董事会全体成员|保证信息披露',segment):
            evidence.append(segment[:650])
            if len(evidence)==3: break
    if not error and not evidence: error='No effective supporting sentence extracted; manual review required'
    s=score(title,compact,cat) if not error else None
    status='解除/缓释' if s and s['relief'] else '进展披露' if re.search('进展|累计|再次',title) else '公告披露'
    summary='；'.join(evidence[:2])[:480] if evidence else '标题命中风险类别。全文证据未提取成功，请打开原文核实。'
    event={'id':ident,'code':code,'company':clean(item.get('secName')),'title':title,'disclosedAt':dt.datetime.fromtimestamp(item['announcementTime']/1000,TZ).isoformat(),'disclosureDate':dt.datetime.fromtimestamp(item['announcementTime']/1000,TZ).date().isoformat(),'category':cat['id'],'categoryName':cat['name'],'status':status,'score':s,'summary':summary,'evidence':evidence,'pdfUrl':pdf_url,'source':'巨潮资讯网','verification':'原文规则抽取' if not error else '待核实','parseError':error,'textTruncated':truncated,'eventDate':None,'ruleVersion':rules['version'],'parserRevision':3}
    if not error: path.write_text(json.dumps(event,ensure_ascii=False),encoding='utf-8')
    return event

def main():
    p=argparse.ArgumentParser(); p.add_argument('--start',default='2026-11-01'); p.add_argument('--end',default=dt.datetime.now(TZ).date().isoformat()); p.add_argument('--output',default=str(ROOT/'data'/'seed.json')); p.add_argument('--rules',default=str(ROOT/'data'/'rules.json')); p.add_argument('--site'); p.add_argument('--workers',type=int,default=4)
    args=p.parse_args(); rules=json.loads(pathlib.Path(args.rules).read_text(encoding='utf-8-sig')); cache=ROOT/'data'/'cache'; cache.mkdir(parents=True,exist_ok=True)
    if args.start<'2026-11-01' or args.end<args.start or args.end>dt.datetime.now(TZ).date().isoformat(): raise ValueError('Invalid disclosure window')
    items={}; errors=[]; scans=[]
    for keyword in rules['queries']:
        try:
            total,rows=query(keyword,args.start,args.end)
            for row in rows: items[str(row['announcementId'])]=row
            for page in range(2,(total+29)//30+1):
                _,rows=query(keyword,args.start,args.end,page)
                for row in rows: items[str(row['announcementId'])]=row
                time.sleep(.15)
            scans.append({'keyword':keyword,'total':total,'complete':True})
            print(json.dumps({'keyword':keyword,'total':total,'unique':len(items)},ensure_ascii=True),flush=True)
        except Exception as e:
            errors.append({'keyword':keyword,'error':str(e)}); scans.append({'keyword':keyword,'complete':False})
    candidates=[v for v in items.values() if classify(clean(v.get('announcementTitle')),rules)]
    events=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        for i,event in enumerate(pool.map(lambda item:parse_event(item,rules,cache),candidates)):
            if event and args.start<=event['disclosureDate']<=args.end: events.append(event)
            if i%50==0: print(json.dumps({'parsed':i,'of':len(candidates)}),flush=True)
    now=dt.datetime.now(TZ).isoformat(); events.sort(key=lambda e:(e['disclosedAt'],e['id']),reverse=True)
    result={'events':events,'meta':{'windowStart':args.start,'windowEnd':args.end,'collectedAt':now,'lastSuccessAt':now if not errors else None,'queryComplete':not errors,'scans':scans,'errors':errors,'candidateCount':len(candidates),'verifiedCount':sum(e['score'] is not None for e in events),'source':'巨潮资讯网公开公告查询','scope':'A股；28组标题关键词筛选；公告披露口径；不保证覆盖所有公告风险','ruleVersion':rules['version']}}
    out=pathlib.Path(args.output); out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    print(json.dumps({'saved':str(out),'events':len(events),'verified':result['meta']['verifiedCount'],'queryComplete':not errors}),flush=True)
    if args.site:
        token=os.environ.get('SITES_SERVICE_TOKEN'); headers={'Content-Type':'application/json'}
        if token: headers['OAI-Sites-Authorization']='Bearer '+token
        response=request(args.site.rstrip('/')+'/api/update',json.dumps(result,ensure_ascii=False).encode(),headers)
        print(response.decode(),flush=True)
    if errors: sys.exit(2)

if __name__=='__main__': main()
