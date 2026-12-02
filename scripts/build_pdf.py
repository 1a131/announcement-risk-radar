"""Build the downloadable scoring guide from its Markdown source."""
import html,pathlib,re,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.python-deps'))
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,KeepTogether

def build_pdf(destination):
    destination=pathlib.Path(destination);destination.parent.mkdir(parents=True,exist_ok=True)
    for name,file in [('Radar','RadarSansSC-Regular.ttf'),('RadarBold','RadarSansSC-Semibold.ttf')]:
        pdfmetrics.registerFont(TTFont(name,str(ROOT/'assets/fonts'/file)))
    pdfmetrics.registerFontFamily('Radar',normal='Radar',bold='RadarBold',italic='Radar',boldItalic='RadarBold')
    ink=colors.HexColor('#203249');mint=colors.HexColor('#17765f');muted=colors.HexColor('#728092')
    body=ParagraphStyle('Body',fontName='Radar',fontSize=9.6,leading=16,textColor=ink,spaceAfter=9,wordWrap='CJK',alignment=TA_LEFT)
    styles={
        'body':body,
        'title':ParagraphStyle('Title',parent=body,fontName='RadarBold',fontSize=21,leading=30,spaceAfter=14),
        'h2':ParagraphStyle('H2',parent=body,fontName='RadarBold',fontSize=13.5,leading=20,spaceBefore=13,spaceAfter=8,keepWithNext=True,textColor=mint),
        'h3':ParagraphStyle('H3',parent=body,fontName='RadarBold',fontSize=10.8,leading=17,spaceBefore=9,spaceAfter=6,keepWithNext=True),
        'cell':ParagraphStyle('Cell',parent=body,fontSize=8.6,leading=13.4,spaceAfter=0),
        'header':ParagraphStyle('Header',parent=body,fontName='RadarBold',fontSize=8.6,leading=13.4,spaceAfter=0,textColor=colors.white),
        'bullet':ParagraphStyle('Bullet',parent=body,leftIndent=12,bulletIndent=0),
    }
    def inline(text):
        text=text.replace('—','-').replace('–','-').replace('−','-')
        text=html.escape(text)
        text=re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)',r'<link href="\2" color="#17765f">\1</link>',text)
        text=re.sub(r'\*\*([^*]+)\*\*',r'<b>\1</b>',text)
        text=re.sub(r'`([^`]+)`',r'\1',text)
        text=re.sub(r'(?<!["=])(https?://[^\s<>]+)$',r'<link href="\1" color="#17765f">\1</link>',text) if '<link' not in text else text
        return text
    lines=(ROOT/'docs/scoring.md').read_text(encoding='utf-8').splitlines();story=[];i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line:i+=1;continue
        if line.startswith('|'):
            rows=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                cells=[c.strip() for c in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r'[:\- ]+',c) for c in cells):rows.append(cells)
                i+=1
            count=len(rows[0]);width=A4[0]-88
            widths=[width*.28,width*.08,width*.64] if count==3 else [width*.75,width*.25]
            table=Table([[Paragraph(inline(c),styles['header' if n==0 else 'cell']) for c in row] for n,row in enumerate(rows)],colWidths=widths,repeatRows=1,hAlign='LEFT')
            table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),ink),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#f1f6f4'),colors.white]),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),8),('RIGHTPADDING',(0,0),(-1,-1),8),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),('LINEBELOW',(0,0),(-1,0),.5,ink),('LINEBELOW',(0,1),(-1,-1),.3,colors.HexColor('#e3e9e7'))]))
            story.extend([KeepTogether([table]) if len(rows)<=6 else table,Spacer(1,10)]);continue
        if line.startswith('# '):story.append(Paragraph(inline(line[2:]),styles['title']))
        elif line.startswith('## '):
            if line=='## 计算示例':story.append(PageBreak())
            story.append(Paragraph(inline(line[3:]),styles['h2']))
        elif line.startswith('### '):
            if line.startswith('### I：'):story.append(PageBreak())
            story.append(Paragraph(inline(line[4:]),styles['h3']))
        elif line.startswith('- '):story.append(Paragraph(inline(line[2:]),styles['bullet'],bulletText='-'))
        else:story.append(Paragraph(inline(line),body))
        i+=1
    def furniture(canvas,doc):
        canvas.saveState();canvas.setStrokeColor(colors.HexColor('#dde6e2'));canvas.setLineWidth(.5);canvas.line(44,39,A4[0]-44,39)
        canvas.setFont('Radar',8);canvas.setFillColor(muted);canvas.drawString(44,25,'公告风险雷达 / 评分规则说明');canvas.drawRightString(A4[0]-44,25,f'{doc.page}')
        if doc.page>1:canvas.drawString(44,A4[1]-28,'ANNOUNCEMENT RADAR  /  SCORING RULES 1.0.0')
        canvas.restoreState()
    doc=SimpleDocTemplate(str(destination),pagesize=A4,rightMargin=44,leftMargin=44,topMargin=48,bottomMargin=52,title='公告风险雷达：评分规则说明',author='公告风险雷达',subject='1-10分评分规则、计算示例与适用边界',pageCompression=1)
    doc.build(story,onFirstPage=furniture,onLaterPages=furniture)
    return destination

if __name__=='__main__':print(build_pdf(ROOT/'output/pdf/scoring-rules.pdf'))
