"""Render the source-based design document as offline HTML/SVG and editable Markdown.

No game launch, network request, external diagram service or runtime modification.
"""
from pathlib import Path
import re, json, hashlib, html, sys, math, textwrap

R = Path(__file__).resolve().parents[1]
D = R / 'Docs/FlightGear-Parity'
A = D / 'DesignDiagrams'
A.mkdir(exist_ok=True)
sys.path.insert(0, str(R / 'Tools/CityPython'))
from PIL import Image, ImageDraw, ImageFont

# IDs are semantic, while explicit positions keep small engineering figures legible.
# Each graph is a readable view of the associated editable Mermaid source.
GRAPHS = [
 ('runtime', 'Runtime boundaries', [
  ('input','Joystick + keyboard',40,40),('xr','Quest Link / OpenXR',430,40),('data','Local scenery files',820,40),
  ('pawn','AFlightlinePawn\ninput, lifecycle, state',40,190),('camera','Independent camera\nhead pose only',430,190),('workers','Background preparation\nimmutable tile data',820,190),
  ('bridge','Python bridge\nloopback JSON UDP',40,350),('displays','Cockpit / HUD / combat\nprocedural audio',430,350),('world','Terrain / cities / roads\nairports / vegetation',820,350),
  ('fdm','Compiled JSBSim\nplayer physics authority',40,510),('gpu','Unreal / D3D12 / RTX\ndesktop and XR output',650,510)],
  [('input','pawn'),('xr','camera'),('data','workers'),('pawn','bridge'),('bridge','fdm'),('pawn','displays'),('workers','world'),('camera','displays'),('displays','gpu'),('world','gpu')]),
 ('threading','Threading model and cross-thread handoffs',[
  ('joystick','Dedicated joystick thread\nWinMM polling ~100 Hz',40,30),
  ('solver','SEPARATE Python process\nserve loop + synchronous JSBSim',820,30),
  ('sample','Shared latest device sample\nFCriticalSection / atomic quit',40,200),
  ('ipc','Process-boundary messages\nloopback JSON UDP',820,200),
  ('game','UNREAL GAME THREAD\ninput / state / AI / scene commits',430,370),
  ('audio_params','Atomic audio controls\ntelemetry and pending gun pulse',820,370),
  ('pool','Shared scenery worker pool\nload / decode / prepare buffers',40,550),
  ('render','Engine render thread\nscene and render commands',430,550),
  ('audio','Engine audio callback\nAudioSynth and PCM generation',820,550),
  ('future','TFuture / prepared data\nready-result handoff to game',40,730),
  ('rhi','Engine RHI submission path\nD3D12 command / resource work',430,730),
  ('gpu','RTX GPU\nasynchronous graphics work',430,910),
  ('xr','External Meta / OpenXR\ncompositor and Link delivery',820,910)],
  [('joystick','sample'),('sample','game'),('game','ipc'),('ipc','solver'),('solver','ipc'),('ipc','game'),('game','pool'),('pool','future'),('future','game'),('game','audio_params'),('audio_params','audio'),('game','render'),('render','rhi'),('rhi','gpu'),('gpu','xr'),('xr','game')]),
 ('hierarchy','Selected inheritance hierarchy',[
  ('gm','AGameModeBase',40,40),('pawn','APawn',430,40),('hud','AHUD',820,40),
  ('fgm','AFlightlineGameMode',40,170),('fp','AFlightlinePawn',430,170),('fhud','AFlightlineDuelHUD',820,170),
  ('component','UActorComponent',430,330),
  ('controls','UFlightlineJoystick\nUFlightlineCockpit\nUFlightlineDogfight',40,490),
  ('world','UFlightlineRegionalTerrain\nUFlightlineCityScenery\nUFlightlineWeather',430,490),
  ('other','UFlightlineRouteGuides\nUFlightlineAircraftAudio\nUFlightlineValidationDriver',820,490)],
  [('gm','fgm'),('pawn','fp'),('hud','fhud'),('component','controls'),('component','world'),('component','other')]),
 ('composition','Pawn composition and helper models',[
  ('pawn','AFlightlinePawn\ncomposition root',430,30),
  ('input','UFlightlineJoystick\nworker + sample + mapping',40,210),
  ('presentation','UFlightlineCockpit\ncamera / HUD / VR layer',430,210),
  ('world','Regional terrain / cities\nroads / traffic / vegetation',820,210),
  ('combat','UFlightlineDogfight\nFFlightlineDuel + FShot',40,410),
  ('audio','UFlightlineAircraftAudio\nSoundWave + AudioSynth',430,410),
  ('nav','RouteGuides / MiniMap\nweather / airports / labels',820,410)],
  [('pawn','input'),('pawn','presentation'),('pawn','world'),('pawn','combat'),('pawn','audio'),('pawn','nav')]),
 ('startup','Startup and aircraft lifecycle',[
  ('launch','Launch package\nGameMode creates pawn',40,40),('init','Load assets/preferences\nstart local solver / optional XR',430,40),('reset','Reset request\nmatching reset ID required',820,40),
  ('ready','Valid telemetry\nready but paused',820,220),('resume','Explicit resume\nfocus and input gates',430,220),('flight','Normal flight frame loop\ncontrols / physics / rendering',40,220),
  ('fault','Device / focus / solver fault\npause and report status',40,420),('retry','Recover / retry\nexplicit player resume',430,420),('exit','Exit: restore VR overrides\nshutdown owned solver',820,420)],
  [('launch','init'),('init','reset'),('reset','ready'),('ready','resume'),('resume','flight'),('flight','fault'),('fault','retry'),('retry','ready'),('flight','exit')]),
 ('sequence','Simulation exchange: separate clocks',[
  ('device','Joystick worker\n~100 Hz polling',40,40),('pawn','Unreal pawn frame\ninput ownership + commands',430,40),('bridge','Python bridge\nloopback UDP',820,40),
  ('view','Cockpit / transform / audio\naccepted newest state',40,250),('validate','Sender + reset-ID + finite\ntelemetry validation',430,250),('solver','JSBSim\n1/120-second target step',820,250),
  ('note','Render FPS, command rate and solver scheduling are separate; overload can miss real-time deadlines.',430,450)],
  [('device','pawn'),('pawn','bridge'),('bridge','solver'),('solver','validate'),('validate','view')]),
 ('input','Input ownership and safety',[
  ('sample','WinMM sample\naxes / buttons / age / identity',40,40),('valid','Validate supported device\nfresh and finite sample',430,40),('focus','Focus / menu gate\nneutral when blocked',820,40),
  ('camera','Mouse / look keys / HMD\ncamera only; never steering',40,240),('fallback','Keyboard axis fallback\nonly when disconnected',430,240),('map','X: roll; Y: pitch; R: yaw\nZ: throttle with pickup',820,240),
  ('command','Normalized aircraft commands\nexclusive primary-axis owner',820,440),('safe','Disconnect / stale device\npause; calibration unchanged',430,440)],
  [('sample','valid'),('valid','focus'),('focus','map'),('map','command'),('fallback','command'),('valid','safe')]),
 ('streaming','Asynchronous scenery replacement',[
  ('plan','Position / quality selection\nplan wanted tiles',40,40),('queue','Queue nearest missing work\ntrack desired generation/tier',430,40),('worker','Worker preparation\nvalidate local data / build mips',820,40),
  ('current','Still wanted?\ndiscard obsolete result',820,230),('commit','Game-thread commit\none component/chunk at a time',430,230),('more','Replacement incomplete?\ncontinue later ticks',40,230),
  ('swap','Complete replacement\nreveal new / hide old',40,430),('retire','Retire old components\nrelease prepared buffers',430,430),('limit','Commit count is bounded;\nsingle-operation time is not.',820,430)],
  [('plan','queue'),('queue','worker'),('worker','current'),('current','commit'),('commit','more'),('more','swap'),('swap','retire')]),
 ('combat','Radar, AI and world-space gunfire',[
  ('enemy','Nearby enemy actor\ngame AI, not player JSBSim',40,40),('track','Relative target motion\ncontact / radar range / lock',430,40),('cue','Radar, canopy diamond\nand predictive lead cue',820,40),
  ('trigger','Allowed gun trigger\nplayer pose + velocity',40,250),('round','Muzzle + inherited velocity\ngravity / wind-relative drag',430,250),('hit','Substepped swept hit test\nmoving target intersection',820,250),
  ('tracer','Depth-tested scene tracer\nnot a cockpit-overlaid HUD line',430,450),('health','Health / ammunition\nengaged / won / lost',820,450)],
  [('enemy','track'),('track','cue'),('trigger','round'),('round','hit'),('round','tracer'),('hit','health')]),
 ('vr','VR readiness and recovery',[
  ('desktop','Desktop mode',40,40),('request','VR requested\nOpenXR + HMD enable',430,40),('session','Stereo active?\notherwise safe paused fallback',820,40),
  ('ready','Tracked + focused + worn\nHMD camera and seated origin',820,240),('menu','VR menu / paused\nP or button 2 to resume',430,240),('flight','VR flight\nhead pose never moves aircraft',40,240),
  ('lost','Tracking / focus loss\npause and neutralize inputs',40,440),('wait','Recover readiness\nrequire explicit resume',430,440),('restore','Return to desktop\nrestore tagged quality values',820,440)],
  [('desktop','request'),('request','session'),('session','ready'),('ready','menu'),('menu','flight'),('flight','lost'),('lost','wait'),('wait','ready'),('flight','restore')]),
 ('release','Evidence-based build promotion',[
  ('work','Small requirement / defect\nrecord work unit',40,40),('build','Implement + compile\ncook assets only if needed',430,40),('native','Native regression suite\ninput / math / VR / gameplay',820,40),
  ('stage','Exact staged executable\nmatched cooked assets / data',820,230),('actual','Actual views, normal input\nmoving flight and worn VR',430,230),('decision','Evidence sufficient?\npreserve failed runs',40,230),
  ('rollback','Verify hashes\ncreate rollback',40,430),('promote','Promote exact tested build\npublished package smoke',430,430),('status','Release report + status\nhonest remaining limitations',820,430)],
  [('work','build'),('build','native'),('native','stage'),('stage','actual'),('actual','decision'),('decision','rollback'),('rollback','promote'),('promote','status')]),
 ('proposal','Proposed future decomposition — not implemented',[
  ('root','Aircraft actor\ncomposition root',430,30),('input','Input router',40,220),('transport','Solver transport / health',430,220),('view','View and VR controller',820,220),
  ('scenario','Scenario lifecycle',40,420),('systems','Aircraft systems\ninstrument bindings',430,420),('scheduler','Shared scenery scheduler\nterrain / city / road commits',820,420)],
  [('root','input'),('root','transport'),('root','view'),('root','scenario'),('root','systems'),('root','scheduler')])
]

FONT = Path('C:/Windows/Fonts/segoeui.ttf')
def make_figure(slug, title, nodes, edges):
    w, h, bw, bh = 1150, max(n[3] for n in nodes)+145, 290, 105
    font = ImageFont.truetype(str(FONT), 15)
    im = Image.new('RGB', (w*2, h*2), '#f5f8fc')
    draw = ImageDraw.Draw(im)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(title)}"><title>{html.escape(title)}</title><defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#52728d"/></marker></defs><rect width="100%" height="100%" fill="#f5f8fc"/>']
    byid={n[0]:n for n in nodes}
    for a,b in edges:
        _,_,ax,ay=byid[a];_,_,bx,by=byid[b]
        if abs(by-ay)<40:
            p=(ax+bw,ay+bh/2) if bx>ax else (ax,ay+bh/2)
            q=(bx,by+bh/2) if bx>ax else (bx+bw,by+bh/2)
            pts=[p,q]
        else:
            p=(ax+bw/2,ay+bh) if by>ay else (ax+bw/2,ay)
            q=(bx+bw/2,by) if by>ay else (bx+bw/2,by+bh)
            middle=(p[1]+q[1])/2
            pts=[p,(p[0],middle),(q[0],middle),q]
        if slug=='threading':
            # Keep return handoffs outside unrelated execution boxes.
            routes={
                ('future','game'):[(40,782.5),(15,782.5),(15,422.5),(430,422.5)],
                ('sample','game'):[(185,305),(185,330),(500,330),(500,370)],
                ('game','ipc'):[(700,370),(700,325),(1000,325),(1000,305)],
                ('ipc','game'):[(930,305),(930,345),(650,345),(650,370)],
                ('xr','game'):[(1110,962.5),(1130,962.5),(1130,500),(750,500),(750,490),(700,490),(700,475)]
            }
            pts=routes.get((a,b),pts)
        path='M '+' L '.join(f'{x},{y}' for x,y in pts)
        parts.append(f'<path d="{path}" fill="none" stroke="#52728d" stroke-width="2" marker-end="url(#arrow)"/>')
        pp=[(int(x*2),int(y*2)) for x,y in pts];draw.line(pp,fill='#52728d',width=4)
        vx,vy=pts[-1][0]-pts[-2][0],pts[-1][1]-pts[-2][1];ln=math.hypot(vx,vy)
        if ln:
            ux,uy=vx/ln,vy/ln;x,y=pts[-1]
            draw.polygon([(int(x*2),int(y*2)),(int((x-10*ux+4*uy)*2),int((y-10*uy-4*ux)*2)),(int((x-10*ux-4*uy)*2),int((y-10*uy+4*ux)*2))],fill='#52728d')
    for ident,label,x,y in nodes:
        parts.append(f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="10" fill="#fff" stroke="#88a7c2" stroke-width="1.5"/>')
        draw.rounded_rectangle((x*2,y*2,(x+bw)*2,(y+bh)*2),radius=20,fill='white',outline='#88a7c2',width=3)
        lines=[]
        for line in label.split('\n'):lines.extend(textwrap.wrap(line,35) or [''])
        yy=y+bh/2-(len(lines)-1)*11
        bigfont=ImageFont.truetype(str(FONT),30)
        for line in lines:
            assert draw.textlength(line,font=bigfont)<bw*2-14,(slug,line)
            parts.append(f'<text x="{x+bw/2}" y="{yy}" text-anchor="middle" dominant-baseline="middle" font-family="Segoe UI,Arial,sans-serif" font-size="15" fill="#18344b">{html.escape(line)}</text>')
            draw.text(((x+bw/2)*2,yy*2),line,font=bigfont,fill='#18344b',anchor='mm');yy+=22
    parts.append('</svg>');svg=''.join(parts)
    (A/f'{slug}.svg').write_text(svg,encoding='utf-8');im.save(A/f'{slug}.png')
    return svg

figures=[make_figure(*g) for g in GRAPHS]
text=(D/'DESIGN-DOCUMENT.md').read_text(encoding='utf-8')
mermaids=re.findall(r'```mermaid\n(.*?)```',text,re.S)
assert len(mermaids)==len(figures)
for g,m in zip(GRAPHS,mermaids):(A/(g[0]+'.mmd')).write_text(m,encoding='utf-8')

def inline(s):
    s=html.escape(s)
    s=re.sub(r'`([^`]+)`',r'<code>\1</code>',s)
    return re.sub(r'\*\*([^*]+)\*\*',r'<strong>\1</strong>',s)

lines=text.splitlines();blocks=[];toc=[];i=0;figure_index=0;heading_index=0
while i<len(lines):
    line=lines[i]
    if not line.strip():i+=1;continue
    if line.startswith('```'):
        lang=line[3:];buf=[];i+=1
        while i<len(lines) and not lines[i].startswith('```'):buf.append(lines[i]);i+=1
        if lang=='mermaid':
            title=GRAPHS[figure_index][1]
            blocks.append(f'<figure>{figures[figure_index]}<figcaption>Figure {figure_index+1}. {html.escape(title)}</figcaption></figure><details><summary>Editable Mermaid source</summary><pre>{html.escape(chr(10).join(buf))}</pre></details>');figure_index+=1
        else:blocks.append('<pre>'+html.escape('\n'.join(buf))+'</pre>')
        i+=1;continue
    if line.startswith('#'):
        level=len(line)-len(line.lstrip('#'));label=line[level:].strip();anchor='s-'+str(heading_index);heading_index+=1;blocks.append(f'<h{level} id="{anchor}">{inline(label)}</h{level}>')
        if level==2:toc.append((anchor,label))
        i+=1;continue
    if line.startswith('|'):
        table=[]
        while i<len(lines) and lines[i].startswith('|'):
            row=[c.strip() for c in lines[i].strip('|').split('|')]
            if not all(re.fullmatch(r'[:\- ]+',c or '-') for c in row):table.append(row)
            i+=1
        blocks.append('<div class="table"><table><thead><tr>'+''.join('<th>'+inline(c)+'</th>' for c in table[0])+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+inline(c)+'</td>' for c in row)+'</tr>' for row in table[1:])+'</tbody></table></div>');continue
    para=[line];i+=1
    while i<len(lines) and lines[i].strip() and not lines[i].startswith(('#','|','```')):para.append(lines[i]);i+=1
    blocks.append('<p>'+inline(' '.join(para))+'</p>')

style='''body{margin:0;color:#21364a;background:#edf2f7;font:16px/1.65 "Segoe UI",Arial,sans-serif}nav{position:fixed;width:240px;inset:0 auto 0 0;padding:26px 22px;background:#102d46;color:white;overflow:auto;box-sizing:border-box}nav a{display:block;color:#d8e6f2;text-decoration:none;font-size:13px;line-height:1.5;margin:14px 0}nav strong{font-size:23px}main{max-width:1120px;margin-left:240px;background:white;padding:40px 55px 80px}h1{font-size:36px;line-height:1.2;color:#102d46}h2{margin-top:55px;padding-top:18px;border-top:2px solid #deebf4;font-size:25px;color:#102d46}h3{font-size:20px;color:#315671;margin-top:28px}p{max-width:94ch}code{font-size:.87em;background:#eef3f7;padding:2px 4px;border-radius:4px;overflow-wrap:anywhere}pre{background:#f2f6fa;padding:20px;overflow:auto;font-size:13px;line-height:1.55;border:1px solid #dce7f0;border-radius:8px}.table{overflow:auto}table{width:100%;border-collapse:collapse;font-size:14px;margin:22px 0}th{background:#173e5b;color:#fff;text-align:left}td,th{padding:11px 13px;border:1px solid #dce5ed;vertical-align:top}tr:nth-child(even){background:#f4f7fa}figure{margin:24px 0 8px;border:1px solid #dce7f0;border-radius:10px;overflow:hidden}svg{display:block;width:100%;height:auto}figcaption{background:#edf3f8;padding:10px 16px;font-size:13px;color:#456078}summary{cursor:pointer;color:#476b87;font-size:13px}details{margin-bottom:28px}.banner{padding:17px 20px;background:#edf5fc;border-left:5px solid #337aaa;border-radius:5px}footer{margin-top:45px;color:#64778a;font-size:13px}@media(max-width:850px){nav{position:static;width:auto}nav a{display:inline-block;margin:5px 12px 5px 0}main{margin:0;padding:25px 20px}}@media print{nav{display:none}main{margin:0;padding:0;max-width:none}details{display:none}h2{break-after:avoid}figure,tr{break-inside:avoid}body{background:white}}'''
doc='<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Flightline — Game Design and Architecture</title><style>'+style+'</style></head><body><nav><strong>Flightline</strong><p>Design & architecture</p>'+''.join(f'<a href="#{a}">{html.escape(t)}</a>' for a,t in toc)+'</nav><main><div class="banner">Source-based snapshot · Offline diagrams · Current implementation and proposed changes clearly separated</div>'+''.join(blocks)+'<footer>Generated from DESIGN-DOCUMENT.md. Diagrams are embedded SVG; no external scripts, fonts or network resources are required.</footer></main></body></html>'
(D/'DESIGN-DOCUMENT.html').write_text(doc,encoding='utf-8')
files=list((R/'Source/Flightline').glob('*.h'))+list((R/'Source/Flightline').glob('*.cpp'))+list((R/'Source/Flightline').rglob('*.inl'))+list((R/'Tools/CloudScenery').glob('*.py'))+[R/'WindowsBuild-VR-Candidate/Flightline/FdmRuntime/backend.py',R/'Docs/FlightGear-Parity/STATUS.json']
inventory={str(p.relative_to(R)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}
(D/'DESIGN-SOURCE-INVENTORY.json').write_text(json.dumps(dict(scope='Source snapshot for design document; not release certification',files=inventory,diagram_count=len(figures),runtime_modified=False),indent=2)+'\n',encoding='utf-8')
assert '<script' not in doc and 'https://' not in doc
assert figure_index==len(GRAPHS) and all((A/(g[0]+'.svg')).exists() for g in GRAPHS)
print(json.dumps(dict(markdown=str(D/'DESIGN-DOCUMENT.md'),html=str(D/'DESIGN-DOCUMENT.html'),figures=figure_index,source_files=len(inventory))))
