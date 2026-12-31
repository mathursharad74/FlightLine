"""Audit the exact staged source; reports locations/rules, never secret values."""
from pathlib import Path
import hashlib,json,re,subprocess

ROOT=Path(__file__).resolve().parents[2]
CODE={'.py','.ps1','.cmd','.bat','.sh','.cpp','.h','.hpp','.c','.cxx','.cs','.js','.ts'}
TEXT=CODE|{'.md','.txt','.json','.ini','.cfg','.xml','.toml','.yaml','.yml','.pth','.gitignore','.gitattributes','.uproject'}
MACHINE={'AWSCLI','CityPython','NSIS','SkillPython','GitHubCLI','__pycache__'}
RULES={
 'github_token':re.compile(rb'(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{60,})'),
 'aws_access_key':re.compile(rb'(?:AKIA|ASIA)[A-Z0-9]{16}'),
 'private_key':re.compile(rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----'),
 'credential_assignment':re.compile(rb'''(?i)(?:aws_secret_access_key|client_secret|access_token|refresh_token|api_key|password)\s*[:=]\s*["']([^"'\r\n]{12,})["']''')
}

def git(*args,input=None):return subprocess.check_output(['git',*args],cwd=ROOT,input=input)

def text_blobs(rows):
    # One persistent process avoids thousands of Windows Git process launches.
    process=subprocess.Popen(['git','cat-file','--batch'],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        for name,row in rows.items():
            if row['bytes']>5_000_000:continue
            if Path(name).suffix.lower() not in TEXT and Path(name).name not in {'LICENSE','COPYING','.gitignore','.gitattributes'}:continue
            process.stdin.write((row['oid']+'\n').encode());process.stdin.flush()
            header=process.stdout.readline().split()
            if len(header)!=3 or header[0].decode()!=row['oid'] or header[1]!=b'blob' or int(header[2])!=row['bytes']:raise ValueError('staged blob stream mismatch')
            content=process.stdout.read(row['bytes'])
            if len(content)!=row['bytes'] or process.stdout.read(1)!=b'\n':raise ValueError('truncated staged blob stream')
            yield name,content
    finally:
        process.stdin.close();process.stdout.close()
        if process.wait()!=0:raise RuntimeError('Git blob audit failed')

def main():
    rows={}
    for row in git('ls-files','--stage','-z').split(b'\0'):
        if not row:continue
        meta,path=row.split(b'\t',1);mode,oid,stage=meta.split()
        if stage!=b'0' or mode not in (b'100644',b'100755'):raise ValueError('unmerged or linked staged entry')
        rows[path.decode('utf-8')]={'oid':oid.decode('ascii')}
    if not rows:raise ValueError('nothing staged')
    metadata=git('cat-file','--batch-check',input=('\n'.join(r['oid'] for r in rows.values())+'\n').encode())
    for row,line in zip(rows.values(),metadata.splitlines()):
        oid,kind,size=line.split();row['bytes']=int(size)
        if kind!=b'blob':raise ValueError('non-file staged entry')
    issues=[]
    for name,r in rows.items():
        parts=Path(name).parts
        if any(x in parts for x in ['.aws','Saved','Intermediate','Binaries','DerivedDataCache','__pycache__']) or any(x in parts for x in MACHINE):issues.append({'file':name,'rule':'excluded_path'})
        if Path(name).name in {'dev-settings.json','cloud-settings.json','hosts.yml','credentials','admin-shell.json'}:issues.append({'file':name,'rule':'private_settings'})
        if r['bytes']>=100*1024*1024:issues.append({'file':name,'rule':'github_file_size_limit'})
    for name,content in text_blobs(rows):
        if b'\x00' in content:continue
        for rule,pattern in RULES.items():
            for match in pattern.finditer(content):
                value=match.group(0).lower()
                if any(marker in value for marker in [b'example',b'placeholder',b'fixture',b'your_',b'not-a-real',b'<',b'${']):continue
                issues.append({'file':name,'rule':rule,'line':content[:match.start()].count(b'\n')+1})
    missing=[]
    for folder in ['Source','Config','Content','FdmRuntime','Tools','Docs','SceneryProfiles','SourceAssets']:
        for p in (ROOT/folder).rglob('*'):
            if any(x in p.parts for x in MACHINE) or p.suffix.lower() not in CODE or not p.is_file():continue
            name=p.relative_to(ROOT).as_posix()
            if name not in rows:missing.append(name)
    if missing:issues.extend({'file':name,'rule':'authored_code_not_staged'} for name in missing)
    expected_python=list((ROOT/'FdmRuntime/python').glob('python*.zip'))
    for p in expected_python:
        if p.relative_to(ROOT).as_posix() not in rows:issues.append({'file':p.relative_to(ROOT).as_posix(),'rule':'embedded_stdlib_missing'})
    report={'staged_files':len(rows),'staged_bytes':sum(r['bytes'] for r in rows.values()),'largest_files':sorted([{'file':n,'bytes':r['bytes']} for n,r in rows.items()],key=lambda r:r['bytes'],reverse=True)[:8], 'issues':issues,'passed':not issues,'scope':'staged blobs; signatures and authored-code coverage, not a guarantee against every possible secret format','stage_tree_sha256':hashlib.sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()}
    target=ROOT/'Saved/GitHubPublish/source-audit.json';target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,indent=2))
    if issues:raise SystemExit(1)

if __name__=='__main__':main()
