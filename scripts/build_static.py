"""Export the dashboard with relative URLs for GitHub Pages subdirectories."""
import json,pathlib,shutil
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/'public';(OUT/'data').mkdir(parents=True,exist_ok=True)
html=(ROOT/'web/index.html').read_text(encoding='utf-8')
html=html.replace('href="/style.css"','href="./style.css"').replace('src="/app.js"','src="./app.js"').replace('href="/methodology.md"','href="./methodology.md"').replace('href="/" aria-label=','href="./" aria-label=')
html=html.replace('网站服务运行在 Sites 的 Cloudflare Workers，更新数据存储于云端 R2。','此替代方案由 GitHub Pages 提供网站服务，GitHub Actions 定时采集，公告快照随仓库版本持久保存。')
html=html.replace('原始 PDF 保留官方链接，不在网站长期复制存放。','GitHub 定时任务可能存在排队延迟。原始 PDF 保留官方链接，不在网站长期复制存放。')
app=(ROOT/'web/app.js').read_text(encoding='utf-8').replace("fetch('/api/events'","fetch('./data/events.json'").replace("fetch('/api/rules'","fetch('./data/rules.json'")
for name,content in [('index.html',html),('app.js',app)]: (OUT/name).write_text(content,encoding='utf-8')
shutil.copy2(ROOT/'web/style.css',OUT/'style.css');shutil.copy2(ROOT/'评分体系与研究方法.md',OUT/'methodology.md')
shutil.copy2(ROOT/'data/seed.json',OUT/'data/events.json');shutil.copy2(ROOT/'data/rules.json',OUT/'data/rules.json')
(OUT/'.nojekyll').touch()
print(json.dumps({'built':str(OUT),'events':len(json.loads((ROOT/'data/seed.json').read_text(encoding='utf-8'))['events'])}))
