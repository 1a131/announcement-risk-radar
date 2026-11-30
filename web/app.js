const $=s=>document.querySelector(s), esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let data={events:[],meta:{}}, rules, selectedCategory='all', page=1, matches=[], loaded=false;
const today=()=>new Date(Date.now()+8*3600000).toISOString().slice(0,10);
const dateTime=s=>s?new Intl.DateTimeFormat('zh-CN',{timeZone:'Asia/Shanghai',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',hour12:false}).format(new Date(s)):'暂无成功记录';
const scoreClass=s=>!s?'pending':s.value>=9?'critical':s.value>=7?'high':s.value>=4?'mid':'low';
const badge=s=>s?`<span class="badge ${scoreClass(s)}"><b>${s.value}</b><small>/ 10</small></span>`:'<span class="badge pending">待核实</span>';
const num=n=>Number(n||0).toLocaleString('zh-CN');
function applyFilters(){
 const term=$('#search').value.trim().toLowerCase(),from=$('#date-start').value,to=$('#date-end').value,filter=$('#score-filter').value;
 matches=data.events.filter(e=>(selectedCategory==='all'||e.category===selectedCategory)&&(!from||e.disclosureDate>=from)&&(!to||e.disclosureDate<=to)&&(!term||[e.company,e.code,e.title].join(' ').toLowerCase().includes(term))&&(filter==='all'||filter==='pending'&&!e.score||filter==='relief'&&e.score?.relief>0||!isNaN(+filter)&&e.score?.value>=+filter));
 matches.sort((a,b)=>$('#sort').value==='score'?(b.score?.value??0)-(a.score?.value??0)||b.disclosedAt.localeCompare(a.disclosedAt):b.disclosedAt.localeCompare(a.disclosedAt)||b.id.localeCompare(a.id));
 page=Math.min(page,Math.max(1,Math.ceil(matches.length/20)));renderTable();renderStats();
}
function renderTable(){
 $('#events').innerHTML=matches.slice((page-1)*20,page*20).map(e=>`<tr><td><div class="company">${esc(e.company)}</div><div class="code">${esc(e.code)}</div></td><td><button class="event-title" data-detail="${esc(e.id)}">${esc(e.title)}</button><div class="event-sub"><span class="category-tag">${esc(e.categoryName)}</span><span class="${e.score?.relief?'relief':''}">${esc(e.status)}</span><span>${esc(e.verification)}</span></div></td><td>${badge(e.score)}</td><td class="disclosure-date">${esc(e.disclosureDate)}</td><td><button class="detail-btn" data-detail="${esc(e.id)}">查看</button></td></tr>`).join('');
 $('#empty').hidden=matches.length>0;$('#result-count').textContent=`${num(matches.length)} 条`;
 const total=Math.max(1,Math.ceil(matches.length/20));$('#page-info').textContent=`第 ${page} / ${total} 页 · 共 ${num(matches.length)} 条公告`;$('#prev').disabled=page===1;$('#next').disabled=page>=total;
}
function renderStats(){
 const high=matches.filter(e=>e.score?.value>=7).length,companies=new Set(matches.map(e=>e.code)).size,pending=matches.filter(e=>!e.score).length;
 $('#stats').innerHTML=[['风险公告',num(matches.length),'当前筛选范围 · 按公告去重','', '▤'],['高关注公告',num(high),'事件关注度达到 7 分及以上','high-stat','◈'],['涉及公司',num(companies),'按证券代码去重','', '◫'],['待核实原文',num(pending),'未计入正式评分','pending-stat','⋯']].map(([label,value,hint,cls,icon])=>`<div class="stat ${cls}"><div class="stat-label">${label}<span>${icon}</span></div><div class="stat-number">${value}</div><small>${hint}</small></div>`).join('');
}
function renderTrend(){
 const last=today(),dates=Array.from({length:30},(_,i)=>new Date(new Date(last+'T00:00:00+08:00').getTime()+(i-29)*86400000+8*3600000).toISOString().slice(0,10)),counts=dates.map(d=>data.events.filter(e=>e.disclosureDate===d).length),max=Math.max(1,...counts);
 $('#trend').innerHTML=dates.map((d,i)=>`<button class="bar" data-date="${d}" title="${d}：${counts[i]} 条" aria-label="筛选 ${d}，${counts[i]} 条"><i style="height:${Math.max(3,counts[i]/max*100)}%"></i></button>`).join('');$('#axis-start').textContent=dates[0];$('#axis-end').textContent=last;
}
function renderMethod(){
 $('#base-rules').innerHTML=rules.categories.map(c=>`<div class="rule-row"><span>${esc(c.name)}</span><b>${c.base} 分</b></div>`).join('');
 $('#adjustments').innerHTML=[['I · 相对金额影响（0—2）',rules.impact.description],['P · 结果确认（0—1）',rules.progress.description],['R · 解除减分',rules.relief.description]].map(([name,text])=>`<div class="adjustment"><strong>${esc(name)}</strong><p>${esc(text)}</p></div>`).join('');
}
function renderMeta(){
 const m=data.meta,stale=!m.lastSuccessAt||(Date.now()-new Date(m.lastSuccessAt)>36*3600000),warn=!m.queryComplete||stale;
 $('.update-strip').classList.toggle('warn',warn);$('#update-state').textContent=!m.queryComplete?'采集存在未完成查询，请查看数据状态':stale?'数据需要更新，请核对最近成功时间':'公告数据已载入 · 原文可追溯';$('#update-time').textContent='最近成功采集 '+dateTime(m.lastSuccessAt);
 $('#source-meta').innerHTML=[['已覆盖披露日期',`${m.windowStart||'—'} 至 ${m.windowEnd||'—'}`],['最近采集尝试',dateTime(m.collectedAt)],['本轮查询状态',m.queryComplete?'关键词查询完成':'存在未完成查询'],['全文证据提取',`${data.events.filter(e=>e.score).length} / ${data.events.length}`],['云端写入验证',m.writerVerifiedAt?dateTime(m.writerVerifiedAt):'初始快照，待验证更新通道'],['定时更新',m.schedule?.is_enabled?'已启用 · 每日 23:30（北京时间）':'待验证启用'],['规则版本',m.ruleVersion||'1.0.0']].map(([k,v])=>`<div class="rule-row"><span>${esc(k)}</span><span>${esc(v)}</span></div>`).join('');
 $('#scan-list').innerHTML=(m.scans||[]).map(s=>`<div class="scan-item"><span>${esc(s.keyword)}</span><span>${s.complete?num(s.total):'查询失败'}</span></div>`).join('');
 if(m.errors?.length)$('#scan-list').innerHTML+=`<p class="error">${esc(m.errors.map(e=>e.keyword+'：'+e.error).join('；'))}</p>`;
}
function openDetail(id){
 const e=data.events.find(x=>x.id===id);if(!e)return;const s=e.score;
 $('#detail-content').innerHTML=`<h2>${esc(e.title)}</h2><div class="detail-meta">${esc(e.company)} · ${esc(e.code)}<br>披露时间：${esc(dateTime(e.disclosedAt))}（北京时间）<br>事件发生时间：未可靠抽取，以原文为准</div>${badge(s)} <span class="badge pending">${esc(e.categoryName)}</span> <span class="badge pending">${esc(e.status)}</span><h3 class="detail-heading">摘录式摘要</h3><p class="evidence">${esc(e.summary)}</p><h3 class="detail-heading">评分构成</h3>${s?`<div class="score-breakdown">${[['B 基础分',s.base],['I 金额影响',s.impact],['P 结果确认',s.progression],['R 解除减分',s.relief]].map(([n,v])=>`<div>${n}<b>${v}</b></div>`).join('')}</div><p class="footnote">${s.ratio!==null?`原文明确的事件金额 / 净资产比例：${esc(s.ratio)}%。`:'事件金额 / 净资产比例未知，I 不加分。'}${s.residual?'本条标题含部分、继续或新增等残余状态，解除减分未启用。':''} 分值按规则 ${esc(e.ruleVersion)} 计算；不是公司整体风险评分。</p>${s.ratioEvidence?`<p class="evidence">${esc(s.ratioEvidence)}</p>`:''}`:'<p class="footnote">有效证据未提取成功，正式评分留空；请人工核对原文。</p>'}<h3 class="detail-heading">原文证据</h3>${e.evidence.length?e.evidence.map(t=>`<blockquote class="evidence">${esc(t)}</blockquote>`).join(''):'<p class="footnote">暂无有效全文证据，可能需要 OCR 或人工核对。</p>'}<p class="footnote">${e.textTruncated?'长文仅处理前 60 页；可能遗漏后文信息。 ':''}证据采用 PDF 文本抽取，换行和空格已规范化。“原文规则抽取”不等于人工审核。</p><a class="button primary" href="${esc(e.pdfUrl)}" target="_blank" rel="noopener noreferrer">查看巨潮公告原文 PDF</a>`;
 $('#detail').showModal();
}
async function loadData(){
 $('#refresh').disabled=true;$('#load-error').hidden=true;
 try{const [r,s]=await Promise.all([fetch('/api/events',{cache:'no-store'}),rules?Promise.resolve(null):fetch('/api/rules')]);if(!r.ok||s&&!s.ok)throw Error('数据服务暂时不可用');data=await r.json();if(s)rules=await s.json();if(!Array.isArray(data.events))throw Error('公告数据格式异常');
 if(!loaded){$('#date-end').value=today();$('#date-end').max=today();$('#date-start').max=today();renderMethod();loaded=true;}
 $('#categories').innerHTML=[{id:'all',name:'全部类别'},...rules.categories].map(c=>`<button class="chip ${c.id===selectedCategory?'active':''}" data-category="${esc(c.id)}">${esc(c.name)}</button>`).join('');renderMeta();renderTrend();applyFilters();
 }catch(e){$('#load-error').textContent='无法读取最新公告：'+e.message+'。请稍后刷新；此状态不表示没有风险事件。';$('#load-error').hidden=false;$('#update-state').textContent='数据读取失败';$('.update-strip').classList.add('warn');}finally{$('#refresh').disabled=false;}
}
document.addEventListener('click',e=>{
 const view=e.target.closest('[data-view]');if(view){const v=view.dataset.view;document.querySelectorAll('.view').forEach(el=>el.hidden=el.id!==v);document.querySelectorAll('.nav').forEach(el=>el.classList.toggle('active',el===view));$('#crumb').textContent=view.textContent.trim().replace(/^[^\u4e00-\u9fff]+/,'');$('#page-title').textContent={radar:'看见公告里的风险信号。',method:'每个分值，都有迹可循。',sources:'数据有来源，更新有记录。'}[v];$('#subtitle').textContent={radar:'追踪披露，理解进展。每一个分值，都有原文依据。',method:'固定规则、公开权重，为课程论文提供可复现的方法。',sources:'区分披露时间与发生时间，区分没有事件与没有采到数据。'}[v];}
 const cat=e.target.closest('[data-category]');if(cat){selectedCategory=cat.dataset.category;document.querySelectorAll('.chip').forEach(el=>el.classList.toggle('active',el===cat));page=1;applyFilters();}
 const detail=e.target.closest('[data-detail]');if(detail)openDetail(detail.dataset.detail);
 const date=e.target.closest('[data-date]');if(date){$('#date-start').value=$('#date-end').value=date.dataset.date;page=1;applyFilters();}
});
['#search','#score-filter','#sort','#date-start','#date-end'].forEach(s=>$(s).addEventListener(s==='#search'?'input':'change',()=>{page=1;applyFilters();}));
$('#prev').onclick=()=>{page--;renderTable();};$('#next').onclick=()=>{page++;renderTable();};$('#refresh').onclick=loadData;
$('#today').onclick=()=>{$('#date-start').value=$('#date-end').value=today();page=1;applyFilters();};
$('#november').onclick=()=>{$('#date-start').value='2026-11-01';$('#date-end').value='2026-11-30';page=1;applyFilters();};
$('#reset').onclick=()=>{$('#search').value='';$('#score-filter').value='all';$('#sort').value='date';$('#date-start').value='2026-11-01';$('#date-end').value=today();selectedCategory='all';document.querySelectorAll('.chip').forEach(el=>el.classList.toggle('active',el.dataset.category==='all'));page=1;applyFilters();};
$('#close-detail').onclick=()=>$('#detail').close();$('#detail').addEventListener('click',e=>{if(e.target===$('#detail')){const r=$('#detail').getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)$('#detail').close();}});
$('#export').onclick=()=>{const cell=v=>'"'+String(v??'').replace(/^[=+@-]/,"'$&").replace(/"/g,'""')+'"';const rows=[['证券代码','公司','公告标题','披露日期','风险类别','状态','评分','基础分','影响分','确认分','解除减分','摘要','原文链接','规则版本'],...matches.map(e=>[e.code,e.company,e.title,e.disclosureDate,e.categoryName,e.status,e.score?.value,e.score?.base,e.score?.impact,e.score?.progression,e.score?.relief,e.summary,e.pdfUrl,e.ruleVersion])];const blob=new Blob(['\ufeff'+rows.map(r=>r.map(cell).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8;'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='公告风险雷达-'+today()+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
loadData();
