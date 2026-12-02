"""Export the dashboard with relative URLs for GitHub Pages subdirectories."""
import hashlib,json,pathlib,shutil
from build_pdf import build_pdf
ROOT=pathlib.Path(__file__).resolve().parents[1]
OUT=ROOT/'public';(OUT/'data').mkdir(parents=True,exist_ok=True)
pdf=build_pdf(ROOT/'output/pdf/scoring-rules.pdf')
html=(ROOT/'web/index.html').read_text(encoding='utf-8')
html=html.replace('href="/style.css"','href="./style.css"').replace('src="/app.js"','src="./app.js"').replace('href="/scoring-rules.pdf"','href="./scoring-rules.pdf"').replace('href="/" aria-label=','href="./" aria-label=')
app=(ROOT/'web/app.js').read_text(encoding='utf-8').replace("fetch('/api/events'","fetch('./data/events.json'").replace("fetch('/api/rules'","fetch('./data/rules.json'")
versions={'app.js':hashlib.sha256(app.encode()).hexdigest()[:12],
          'style.css':hashlib.sha256((ROOT/'web/style.css').read_bytes()).hexdigest()[:12],
          'scoring-rules.pdf':hashlib.sha256(pdf.read_bytes()).hexdigest()[:12]}
for name,version in versions.items():html=html.replace('./'+name+'"','./'+name+'?v='+version+'"')
for name,content in [('index.html',html),('app.js',app)]: (OUT/name).write_text(content,encoding='utf-8')
shutil.copy2(ROOT/'web/style.css',OUT/'style.css');shutil.copy2(ROOT/'docs/scoring.md',OUT/'methodology.md')
shutil.copy2(pdf,OUT/'scoring-rules.pdf')
shutil.copy2(ROOT/'data/seed.json',OUT/'data/events.json');shutil.copy2(ROOT/'data/rules.json',OUT/'data/rules.json')
(OUT/'.nojekyll').touch()
print(json.dumps({'built':str(OUT),'events':len(json.loads((ROOT/'data/seed.json').read_text(encoding='utf-8'))['events'])}))
