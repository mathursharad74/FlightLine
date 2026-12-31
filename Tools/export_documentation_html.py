"""Export project documentation to a local, offline HTML library.

Uses PowerShell's bundled Markdig renderer, retains source files unchanged,
embeds design diagrams, rewrites document links, and records missing citations.
"""
from pathlib import Path
import os, re, sys, json, hashlib, html, subprocess, shutil, zipfile
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote, quote

R=Path(__file__).resolve().parents[1]
OUT=R/'Documentation-HTML'
WORK=R/'Saved/DocumentationHtmlExport'
OUT.mkdir(exist_ok=True);WORK.mkdir(parents=True,exist_ok=True)
previous_outputs=[]
if (OUT/'EXPORT-MANIFEST.json').exists():
    previous_outputs=[m['output'] for m in json.loads((OUT/'EXPORT-MANIFEST.json').read_text(encoding='utf-8'))['documents']]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    t=p.read_bytes().decode('utf-8-sig',errors='surrogateescape')
    return ''.join(bytes([ord(c)-0xdc00]).decode('cp1252',errors='replace') if 0xdc80<=ord(c)<=0xdcff else c for c in t)
def relurl(target,current):return quote(os.path.relpath(target,current.parent).replace('\\','/'),safe='/.-_')
def target(p):return OUT/p.relative_to(R).with_suffix('.json.html' if p.suffix.lower()=='.json' else '.html')

md=sorted(set((R/'Docs').rglob('*.md'))|set(R.glob('*.md'))|{R/'Tools/Scenery/SKILL.md',R/'Tools/CloudScenery/HOSTING-GUIDE.md'})
js=sorted((R/'Docs').rglob('*.json'))
mapping={p.resolve():target(p) for p in md+js}
manifest=[];unavailable=[];assets={}
before={str(p.relative_to(R)):sha(p) for p in md+js}
items=[]
for i,p in enumerate(md):
    temp=WORK/'normalized'/p.relative_to(R);temp.parent.mkdir(parents=True,exist_ok=True);temp.write_text(read(p),encoding='utf-8')
    items.append(dict(source=str(p),input=str(temp)))
(WORK/'inputs.json').write_text(json.dumps(items),encoding='utf-8')
ps=WORK/'render.ps1'
ps.write_text('''param([string]$InputsFile,[string]$OutputFile)
$ErrorActionPreference='Stop'
$items=Get-Content -LiteralPath $InputsFile -Raw | ConvertFrom-Json
$rows=@(foreach($item in $items){$rendered=ConvertFrom-Markdown -Path $item.input;[pscustomobject]@{source=$item.source;html=$rendered.Html}})
$rows | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath $OutputFile -Encoding utf8
''',encoding='utf-8')
subprocess.run(['pwsh','-NoProfile','-File',str(ps),'-InputsFile',str(WORK/'inputs.json'),'-OutputFile',str(WORK/'rendered.json')],check=True,cwd=R,timeout=120,capture_output=True,text=True)
rendered={Path(j['source']):j['html'] for j in json.loads((WORK/'rendered.json').read_text(encoding='utf-8-sig'))}

STYLE='''*{box-sizing:border-box}body{margin:0;font:16px/1.65 "Segoe UI",Arial,sans-serif;color:#22384b;background:#edf2f7}header{background:#12334d;color:#fff;padding:17px max(24px,calc((100vw - 1140px)/2));position:sticky;top:0;z-index:2}header a{color:#fff;text-decoration:none;margin-right:22px}main{max-width:1140px;margin:26px auto;padding:32px 42px 60px;background:white;border-radius:12px;box-shadow:0 4px 25px #15324c0b}h1{font-size:34px;line-height:1.2;color:#12334d}h2{font-size:25px;color:#194766;border-top:1px solid #dce7ef;padding-top:24px;margin-top:38px}h3{color:#28536e}a{color:#075b9b}pre{padding:18px;background:#f1f5f8;border:1px solid #dbe5ec;border-radius:7px;overflow:auto;font-size:13px;line-height:1.5}code{font-size:.87em;background:#edf3f7;padding:2px 4px;border-radius:4px;overflow-wrap:anywhere}pre code{padding:0;background:none}table{border-collapse:collapse;width:100%;font-size:14px;display:block;overflow:auto;margin:20px 0}td,th{border:1px solid #d4e0e9;padding:10px 13px;text-align:left;vertical-align:top}th{background:#194766;color:white}tr:nth-child(even){background:#f5f8fa}blockquote,.note{border-left:4px solid #4b84ac;background:#edf5fb;margin:20px 0;padding:14px 19px}p{overflow-wrap:anywhere}img,svg{max-width:100%;height:auto}figure{margin:22px 0;border:1px solid #dce6ed;border-radius:9px;overflow:hidden}figcaption{font-size:13px;padding:10px 15px;background:#edf3f8}.meta{font-size:13px;color:#64798b;margin:15px 0 25px}.badge{display:inline-block;padding:3px 9px;background:#e7eef6;border-radius:20px;font-size:12px;color:#315776}.missing{color:#835321;text-decoration:underline dotted}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:16px}.card{display:block;border:1px solid #d9e6ef;border-radius:9px;padding:19px;text-decoration:none;background:#f8fbfd}.card strong{display:block;font-size:19px}.search{display:flex;gap:10px;flex-wrap:wrap;margin:22px 0}.search input,.search select{font:inherit;padding:10px 14px;border:1px solid #afc5d6;border-radius:6px}.search input{flex:1;min-width:220px}.docrow{padding:14px 0;border-bottom:1px solid #e3ebf1}.docrow a{font-weight:600}.docrow small{display:block;color:#64798b}summary{cursor:pointer;color:#315e7a}footer{margin-top:35px;font-size:13px;color:#64798b}.json{white-space:pre-wrap;overflow-wrap:anywhere}button{font:inherit;cursor:pointer;padding:8px 15px;border-radius:6px;border:1px solid #c2d4e0;background:#f7fafc}@media(max-width:720px){main{margin:0;border-radius:0;padding:24px 18px}h1{font-size:28px}header{position:static;padding:15px 18px}}@media print{header,.search,button{display:none}main{margin:0;padding:0;box-shadow:none}body{background:white}figure,tr{break-inside:avoid}h2,h3{break-after:avoid}}'''
CSP="default-src 'none'; img-src 'self' data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'; base-uri 'none'; object-src 'none'"

def wrapper(title,body,p,source=None,script=''):
    home=relurl(OUT/'index.html',p)
    info=''
    if source:
        historical='DevelopmentHandoff' in source.parts or source.name.startswith('WORK-')
        info='<p class="meta"><span class="badge">'+('Historical record / work log' if historical else 'Project documentation')+'</span> Source: '+html.escape(str(source.relative_to(R)))+'</p>'
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="'+CSP+'"><title>'+html.escape(title)+' — Flightline</title><style>'+STYLE+'</style></head><body><header><a href="'+home+'"><strong>Flightline documentation</strong></a><a href="'+home+'#browse">Browse all documents</a></header><main>'+info+body+'<footer>Offline HTML edition. Source content and historical acceptance limitations are retained. No game, calibration or release changes were made.</footer></main>'+script+'</body></html>'

SAFE={'a','p','div','span','h1','h2','h3','h4','h5','h6','table','thead','tbody','tfoot','tr','td','th','ul','ol','li','pre','code','blockquote','hr','br','img','strong','em','b','i','del','s','details','summary','sup','sub','input','figure','figcaption','kbd'}
VOID={'hr','br','img','input'}
BLOCK={'script','style','iframe','object','embed'}
class Rewrite(HTMLParser):
    def __init__(self,source,output):super().__init__(convert_charrefs=False);self.source=source;self.output=output;self.result=[];self.blocked=0
    def link(self,v,image=False):
        u=urlsplit(v)
        if u.scheme in ('http','https','mailto'):
            return None if image else v
        if u.scheme in ('javascript','data','vbscript'):return None
        if not u.path:return v
        path=Path(unquote(u.path))
        resolved=(path if path.is_absolute() else self.source.parent/path).resolve()
        if resolved.suffix.lower()=='.html' and resolved.with_suffix('.md') in mapping:
            resolved=resolved.with_suffix('.md')
        if resolved in mapping:
            return relurl(mapping[resolved],self.output)+('#'+u.fragment if u.fragment else '')
        if resolved.is_file() and resolved.suffix.lower() in {'.png','.jpg','.jpeg','.gif','.webp','.svg','.txt','.csv','.pdf'}:
            try:resolved.relative_to(R)
            except ValueError:return None
            if resolved.stat().st_size>30*1024*1024:return None
            if resolved not in assets:
                out=OUT/'assets'/(sha(resolved)[:16]+'-'+resolved.name);out.parent.mkdir(exist_ok=True);shutil.copy2(resolved,out);assets[resolved]=out
            return relurl(assets[resolved],self.output)
        unavailable.append(dict(source=str(self.source.relative_to(R)),reference=v));return None
    def handle_starttag(self,tag,attrs):
        if tag in BLOCK:self.blocked+=1;return
        if self.blocked or tag not in SAFE:return
        out=[];missing=None
        for k,v in attrs:
            if k not in {'href','src','alt','title','id','class','colspan','rowspan','start','type','checked','disabled'}:continue
            if k in ('src','href'):
                nv=self.link(v or '',k=='src')
                if nv is None:missing=v;continue
                v=nv
            out.append((k,v))
        if missing:out.extend([('class','missing'),('title','Original reference not bundled: '+missing)])
        self.result.append('<'+tag+''.join(' '+k+'="'+html.escape(v or '',quote=True)+'"' for k,v in out)+'>')
        if missing and tag=='img':self.result.append('<span class="missing">External or unavailable image reference: '+html.escape(missing)+'</span>')
    def handle_endtag(self,tag):
        if tag in BLOCK:self.blocked=max(0,self.blocked-1);return
        if not self.blocked and tag in SAFE and tag not in VOID:self.result.append('</'+tag+'>')
    def handle_data(self,d):
        if not self.blocked:self.result.append(d)
    def handle_entityref(self,n):
        if not self.blocked:self.result.append('&'+n+';')
    def handle_charref(self,n):
        if not self.blocked:self.result.append('&#'+n+';')

design=R/'Docs/FlightGear-Parity/DESIGN-DOCUMENT.md'
svgfiles=['runtime','threading','hierarchy','composition','startup','sequence','input','streaming','combat','vr','release','proposal']
legacy_svg='''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 460" role="img" aria-label="Historical Cessna-era architecture"><defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="#52728d"/></marker></defs><rect width="1040" height="460" fill="#f4f8fc"/>'''
nodes=[(30,35,'Keyboard / Slate buttons'),(375,35,'Unreal FlightlinePawn'),(720,35,'Loopback UDP / backend.py'),(720,200,'JSBSim C++ / aircraft XML'),(375,200,'Aircraft transform / gauges'),(30,200,'Independent head / camera'),(30,365,'Local geography / assets'),(375,365,'Logan map / scenery'),(720,365,'Unreal D3D12 renderer')]
for a,b in [(0,1),(1,2),(2,3),(3,4),(1,4),(4,5),(5,8),(6,7),(7,8),(4,8)]:
    x,y,_=nodes[a];xx,yy,_=nodes[b];legacy_svg+=f'<path d="M{x+140} {y+55}L{xx+140} {yy}" stroke="#52728d" fill="none" stroke-width="2" marker-end="url(#arrow)"/>'
for x,y,label in nodes:legacy_svg+=f'<rect x="{x}" y="{y}" width="285" height="55" rx="7" fill="white" stroke="#88a7c2"/><text x="{x+142}" y="{y+32}" text-anchor="middle" font-family="Segoe UI,Arial" font-size="15" fill="#18344b">{label}</text>'
legacy_svg+='</svg>'

def group(p):
    if 'DevelopmentHandoff' in p.parts:return 'Historical handoff and evidence'
    if p.name.startswith('WORK-'):return 'Work logs'
    if 'Specifications' in p.parts:return 'System specifications'
    if p.suffix=='.json':return 'Structured records'
    if 'Tools' in p.parts:return 'Skills'
    if p.parent==R:return 'Game guides'
    return 'Requirements and design'

for p in md:
    text=read(p);title=next((line.lstrip('#').strip() for line in text.splitlines() if line.startswith('# ')),p.stem)
    body=rendered[p];out=mapping[p.resolve()];rw=Rewrite(p,out);rw.feed(body);body=''.join(rw.result)
    count=0
    def diagram(m):
        global count
        original=html.unescape(m.group(1) if m.group(1) is not None else m.group(2))
        if p==design:
            svg=(R/'Docs/FlightGear-Parity/DesignDiagrams'/(svgfiles[count]+'.svg')).read_text(encoding='utf-8');count+=1
        else:svg=legacy_svg;count+=1
        return '<figure>'+svg+'<figcaption>'+('Historical architecture — retained as a historical record' if p!=design else 'Source-based architecture diagram')+'</figcaption></figure><details><summary>Editable Mermaid source</summary><pre>'+html.escape(original)+'</pre></details>'
    body=re.sub(r'<pre><code class="language-mermaid">(.*?)</code></pre>|<pre class="mermaid">(.*?)</pre>',diagram,body,flags=re.S)
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(wrapper(title,body,out,p),encoding='utf-8')
    manifest.append(dict(title=title,category=group(p),source=str(p.relative_to(R)).replace('\\','/'),output=str(out.relative_to(OUT)).replace('\\','/'),sha256=sha(p),diagrams=count))

for slug in svgfiles:
    src=R/'Docs/FlightGear-Parity/DesignDiagrams'/(slug+'.svg')
    out=OUT/'Diagrams'/(slug+'.html');out.parent.mkdir(exist_ok=True)
    title=slug.replace('-',' ').title()+' diagram'
    body='<h1>'+title+'</h1><figure>'+src.read_text(encoding='utf-8')+'</figure><p><a href="../Docs/FlightGear-Parity/DESIGN-DOCUMENT.html">Read the full design and explanations</a></p>'
    out.write_text(wrapper(title,body,out),encoding='utf-8')
    manifest.append(dict(title=title,category='Diagram gallery',source=str(src.relative_to(R)).replace('\\','/'),output=str(out.relative_to(OUT)).replace('\\','/'),sha256=sha(src),diagrams=1))

for p in js:
    out=mapping[p.resolve()];j=json.loads(read(p));title=p.stem.replace('-',' ').replace('_',' ')
    body='<h1>'+html.escape(title)+'</h1><p>This is a structured source record, not a new acceptance result.</p>'
    if isinstance(j,dict) and isinstance(j.get('requirements'),list):
        body+='<table><thead><tr><th>ID</th><th>Domain</th><th>Status</th><th>Requirement</th><th>Acceptance</th></tr></thead><tbody>'
        for q in j['requirements']:
            body+='<tr>'+''.join('<td>'+html.escape(str(q.get(k,'')))+'</td>' for k in ['id','domain','status','title','acceptance'])+'</tr>'
        body+='</tbody></table>'
    body+='<details open><summary>Full structured record</summary><pre class="json">'+html.escape(json.dumps(j,indent=2,ensure_ascii=False))+'</pre></details>'
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(wrapper(title,body,out,p),encoding='utf-8');manifest.append(dict(title=title,category=group(p),source=str(p.relative_to(R)).replace('\\','/'),output=str(out.relative_to(OUT)).replace('\\','/'),sha256=sha(p),diagrams=0))

status=json.loads(read(R/'Docs/FlightGear-Parity/STATUS.json'))
pins=[('Design and diagrams','Docs/FlightGear-Parity/DESIGN-DOCUMENT.html','Class hierarchy, threading model, flows and implementation boundaries.'),('Requirements','Docs/FlightGear-Parity/REQUIREMENTS.html','Product requirements and acceptance criteria.'),('System specifications','Docs/FlightGear-Parity/Specifications/INDEX.html','System-level requirements, interfaces and verification procedures.'),('Current status','Docs/FlightGear-Parity/STATUS.json.html','Accepted package, candidate distinctions and unresolved work.'),('Architecture','Docs/FlightGear-Parity/ARCHITECTURE.html','Contracts, dependencies and milestone design.'),('VR specification','Docs/FlightGear-Parity/Specifications/VR-QUEST-LINK.html','Quest Link behavior and physical acceptance requirements.')]
body='<h1>Flightline documentation library</h1><p>Offline HTML editions of the project requirements, specifications, design, game guides, skills, work logs and evidence records.</p><div class="note"><strong>Current recorded status:</strong> '+html.escape(status['phase'])+'<br>Requirements: '+str(status['partial'])+' partial, '+str(status['open'])+' open, '+str(status['checked'])+' fully checked. Historical documents are retained and labeled; they do not override the latest status.</div><div class="cards">'
for title,path,desc in pins:body+='<a class="card" href="'+path+'"><strong>'+title+'</strong>'+desc+'</a>'
body+='</div><h2 id="browse">Browse all '+str(len(manifest))+' documents</h2><div class="search"><input id="query" type="search" placeholder="Search titles, paths or categories" aria-label="Search documents"><select id="category" aria-label="Filter category"><option value="">All categories</option>'+''.join('<option>'+html.escape(c)+'</option>' for c in sorted({m['category'] for m in manifest}))+'</select></div><p id="count" class="meta"></p><div id="documents">'
for m in sorted(manifest,key=lambda x:(x['category'],x['title'].lower())):
    body+='<div class="docrow" data-category="'+html.escape(m['category'])+'"><a href="'+quote(m['output'],safe='/.-_')+'">'+html.escape(m['title'])+'</a><small>'+html.escape(m['category']+' · '+m['source'])+'</small></div>'
body+='</div><p class="meta">Original Markdown/JSON content is preserved. Unavailable source references are marked rather than silently replaced. Diagrams are embedded SVG; the library needs no web server or internet connection.</p>'
script='''<script>const q=document.getElementById('query'),c=document.getElementById('category'),rows=[...document.querySelectorAll('.docrow')];function filter(){let n=0;for(const r of rows){const yes=r.textContent.toLowerCase().includes(q.value.toLowerCase())&&(!c.value||r.dataset.category===c.value);r.hidden=!yes;if(yes)n++;}document.getElementById('count').textContent=n+' documents shown';}q.addEventListener('input',filter);c.addEventListener('change',filter);filter();</script>'''
(OUT/'index.html').write_text(wrapper('Documentation library',body,OUT/'index.html',script=script),encoding='utf-8')
assert all(sha(R/p)==h for p,h in before.items()),'Source changed during export'
result=dict(markdown_documents=len(md),structured_records=len(js),html_documents=len(manifest),embedded_diagrams=sum(m['diagrams'] for m in manifest),copied_assets=len(assets),source_files_unchanged=True,unavailable_original_references=unavailable,documents=manifest)
(OUT/'EXPORT-MANIFEST.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')

# Remove only obsolete HTML files explicitly owned by the previous export.
# JSON gets a .json.html suffix to avoid Windows case-insensitive collisions
# between REQUIREMENTS.md and requirements.json.
expected={m['output'].casefold() for m in manifest}
for name in previous_outputs:
    stale=(OUT/name).resolve();stale.relative_to(OUT.resolve())
    if name.casefold() not in expected and stale.suffix=='.html' and stale.is_file():stale.unlink()
assert len(expected)==len(manifest),'Duplicate output path'

# Validate every generated HTML navigation link; source gaps have no broken href.
broken=[]
class Links(HTMLParser):
    def __init__(self,p):super().__init__();self.p=p
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k not in ('src','href') or not v:continue
            u=urlsplit(v)
            if u.scheme or not u.path:continue
            if not (self.p.parent/unquote(u.path)).exists():broken.append((str(self.p),v))
for p in OUT.rglob('*.html'):parser=Links(p);parser.feed(p.read_text(encoding='utf-8'))
assert not broken,broken
assert len(list(OUT.rglob('*.html')))==len(manifest)+1
(OUT/'VALIDATION.json').write_text(json.dumps(dict(passed=True,html_pages_checked=len(list(OUT.rglob('*.html'))),broken_generated_links=broken,source_files_unchanged=True,offline_assets=True,unavailable_source_reference_count=len(unavailable)),indent=2)+'\n',encoding='utf-8')
archive=R/'Flightline-Documentation-HTML.zip'
with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(OUT.rglob('*')):
        if p.is_file():z.write(p,p.relative_to(R))
print(json.dumps({k:v for k,v in result.items() if k not in ('documents','unavailable_original_references')},indent=2))
print('INDEX',OUT/'index.html');print('ZIP',archive)
