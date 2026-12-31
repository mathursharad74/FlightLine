"""Build a sanitized, per-user NSIS installer; optional isolated install QA.
Does not deploy AWS resources or modify the original offline/client folders.
"""
from pathlib import Path
import argparse,datetime,json,os,shutil,subprocess,time,re
from cache_service import digest,load_manifest,atomic_json,is_lan_origin

R=Path(__file__).resolve().parents[2]
ID='FlightlineCloudClient-6638D988-7C4A-442A-B2B6-DC02A4F089F0'

def quote(s):return str(s).replace('$','$$').replace('"','$\\"')

def main(test=False,use_host=False,lan_proof=None):
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    source=R/'WindowsBuild-Cloud';stage=R/'Saved/InstallerStaging'/stamp;stage.mkdir(parents=True)
    out=R/('InstallerRelease-LAN' if lan_proof else 'InstallerRelease');out.mkdir(exist_ok=True)
    use_host=use_host or lan_proof is not None
    evidence=R/'Saved/Validation/Installer'/stamp;evidence.mkdir(parents=True)
    config=json.loads((source/'cloud-settings.json').read_text());m=load_manifest(source/config['manifest'])
    config.update(enabled=False,origin='')
    if use_host:
        proof=json.loads((Path(lan_proof) if lan_proof else R/'Saved/AWSSetup/endpoint-verification.json').read_text())
        if proof['manifest_sha256']!=config['manifest_sha256'] or not (proof['origin'].startswith('https://') or lan_proof and proof.get('allow_lan_http') is True and is_lan_origin(proof['origin'])):raise ValueError('verified host does not match client')
        config.update(enabled=True,origin=proof['origin'])
        if lan_proof:config['allow_lan_http']=True
    selected=[]
    for name in m['files']:
        match=re.search(r'(-?\d+)_(-?\d+)',Path(name).stem)
        if not match:continue
        x,y=map(int,match.groups())
        if ('RegionalCities/Buildings/' in name and abs(x)<=4 and abs(y+1)<=4) or (any(v in name for v in ('Northeast/','RegionalCities/Ground/','TerrainColor/','CoastalSurfaces/')) and abs(x+569)<=1 and abs(y-338)<=1) or (any(v in name for v in ('Massachusetts/','Northeast/ma-vectors/')) and abs(x)<=2 and abs(y+1)<=2):selected.append(name)
    seed_ids={m['files'][n]['chunk'] for n in selected}
    seed_files={n for i in seed_ids for n in m['chunks'][i]['files']}
    for p in source.rglob('*'):
        if not p.is_file():continue
        rel=p.relative_to(source)
        if rel.parts[0]=='Flightline' and Path(*rel.parts[1:]).as_posix() in m['files']:continue
        if 'Saved' in rel.parts or '.cloud' in rel.parts or '__pycache__' in rel.parts or rel.name in {'cloud-settings.json','cloud-host-default.json','CLOUD-RELEASE.json'} or p.suffix.lower() in {'.log','.pdb','.tmp','.pyc'}:continue
        dest=stage/rel;dest.parent.mkdir(parents=True,exist_ok=True)
        try:os.link(p,dest)
        except OSError:shutil.copy2(p,dest)
    atomic_json(stage/'cloud-settings.json',config)
    service=stage/'CloudScenery/cache_service.py'
    service.unlink(missing_ok=True);shutil.copy2(Path(__file__).with_name('cache_service.py'),service)
    if use_host:atomic_json(stage/'cloud-host-default.json',{'schema':1,'enabled':True,'origin':config['origin'],'manifest_sha256':config['manifest_sha256'],'allow_lan_http':bool(lan_proof)})
    if lan_proof:shutil.copy2(stage/'Launch-Cloud.cmd',stage/'Launch-Server.cmd')
    chunks={i:1 for i in seed_ids}
    for name in seed_files:
        original=R/'WindowsBuild-VR-Candidate/Flightline'/name;dest=stage/'Flightline'/name;dest.parent.mkdir(parents=True,exist_ok=True)
        if not original.is_file() or original.stat().st_size!=m['files'][name]['bytes']:raise ValueError('original starter source missing or changed: '+name)
        try:os.link(original,dest)
        except OSError:shutil.copy2(original,dest)
    atomic_json(stage/'Flightline/.cloud/ledger.json',{'schema':1,'chunks':chunks})
    (stage/'installation-id.txt').write_text(ID,encoding='ascii')
    (stage/'INSTALL-README.txt').write_text('Flightline Windows client\n\nUse the Cloud shortcut after a host is configured; use Offline for cached scenery without downloads. The Boston starter cache is included. The original full offline installation is independent.\n\nP fly/pause; Space VR recenter; F10 Quest Link; G gear; F flaps; M mouse look. Connect your joystick; center/release it and use F9 to calibrate this PC. Calibration is not copied from the build machine.\n\nRequires a compatible Windows x64 PC, graphics drivers and Windows game prerequisites. Quest 3S requires Meta Quest Link installed separately.\n\nThe installed game manages at most5,000,000,000logical bytes. The downloaded setup EXE and Windows/driver caches are separate. Save files and extra downloaded scenery can remain after uninstall to preserve user data; remove the remaining install folder manually only if you intentionally want to discard those files.\n\nThis installer is unsigned. No publisher certificate or SmartScreen reputation is claimed.\n',encoding='utf-8')
    files=sorted(p for p in stage.rglob('*') if p.is_file())
    payload={p.relative_to(stage).as_posix():{'bytes':p.stat().st_size,'sha256':digest(p)} for p in files}
    for name in seed_files:
        if payload['Flightline/'+name]['sha256']!=m['files'][name]['sha256']:raise ValueError('starter source hash mismatch: '+name)
    atomic_json(stage/'installer-payload.json',payload);files.append(stage/'installer-payload.json')
    installer=out/'Flightline-Setup.exe'
    nsi=evidence/'Flightline.nsi'
    text='''Unicode true
!include "MUI2.nsh"
!include "FileFunc.nsh"
Name "Flightline"
RequestExecutionLevel user
InstallDir "$LOCALAPPDATA\\Flightline"
ShowInstDetails show
ShowUninstDetails show
SetCompressor /FINAL zlib
Var TestMode
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
Function .onInit
 StrCpy $TestMode "0"
 ${GetParameters} $0
 ClearErrors
 ${GetOptions} $0 "/TEST" $1
 IfErrors +2
 StrCpy $TestMode "1"
FunctionEnd
Function .onVerifyInstDir
 IfFileExists "$INSTDIR\\*.*" 0 allowed
 IfFileExists "$INSTDIR\\installation-id.txt" 0 invalid
 FileOpen $0 "$INSTDIR\\installation-id.txt" r
 FileRead $0 $1
 FileClose $0
 StrCmp $1 "FlightlineCloudClient-6638D988-7C4A-442A-B2B6-DC02A4F089F0" allowed
 invalid:
 Abort
 allowed:
FunctionEnd
Section "Flightline"
 SetShellVarContext current
'''
    text+='OutFile "'+quote(installer)+'"\n'
    # OutFile is a global command, not a section command.
    text=text.replace('Section "Flightline"\n SetShellVarContext current\nOutFile "'+quote(installer)+'"\n','OutFile "'+quote(installer)+'"\nSection "Flightline"\n SetShellVarContext current\n')
    for p in files:
        rel=p.relative_to(stage);dest=str(rel.parent).replace('/','\\')
        text+=' SetOutPath "$INSTDIR'+('\\'+quote(dest) if dest!='.' else '')+'"\n'
        preserve=rel.as_posix() in {'cloud-settings.json','Flightline/.cloud/ledger.json'}
        if preserve:text+=' SetOverwrite off\n'
        text+=' File "'+quote(p)+'"\n'
        if preserve:text+=' SetOverwrite on\n'
    text+=''' WriteUninstaller "$INSTDIR\\Uninstall.exe"
 StrCmp $TestMode "1" testing normal
 testing:
 FileOpen $0 "$INSTDIR\\installer-test-mode.txt" w
 FileWrite $0 "isolated installer QA"
 FileClose $0
 Goto done
 normal:
 CreateDirectory "$SMPROGRAMS\\Flightline"
 CreateShortcut "$SMPROGRAMS\\Flightline\\Flightline - Offline.lnk" "$INSTDIR\\Launch-Offline.cmd"
 CreateShortcut "$SMPROGRAMS\\Flightline\\Flightline - Cloud.lnk" "$INSTDIR\\Launch-Cloud.cmd"
 CreateShortcut "$SMPROGRAMS\\Flightline\\Uninstall.lnk" "$INSTDIR\\Uninstall.exe"
 CreateShortcut "$DESKTOP\\Flightline.lnk" "$INSTDIR\\Launch-Offline.cmd"
 WriteRegStr HKCU "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\FlightlineCloud" "DisplayName" "Flightline"
 WriteRegStr HKCU "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\FlightlineCloud" "UninstallString" '$\\"$INSTDIR\\Uninstall.exe$\\"'
 WriteRegStr HKCU "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\FlightlineCloud" "InstallLocation" "$INSTDIR"
 WriteRegDWORD HKCU "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\FlightlineCloud" "NoModify" 1
 WriteRegDWORD HKCU "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\FlightlineCloud" "NoRepair" 1
 done:
SectionEnd
Section "Uninstall"
 SetShellVarContext current
 FileOpen $0 "$INSTDIR\\installation-id.txt" r
 FileRead $0 $1
 FileClose $0
 StrCmp $1 "'''+ID+'''" owned
 Abort "Installation marker does not match; no files removed."
 owned:
 IfFileExists "$INSTDIR\\installer-test-mode.txt" skiplinks
 Delete "$DESKTOP\\Flightline.lnk"
 Delete "$SMPROGRAMS\\Flightline\\Flightline - Offline.lnk"
 Delete "$SMPROGRAMS\\Flightline\\Flightline - Cloud.lnk"
 Delete "$SMPROGRAMS\\Flightline\\Uninstall.lnk"
 RMDir "$SMPROGRAMS\\Flightline"
 DeleteRegKey HKCU "Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\FlightlineCloud"
 skiplinks:
'''
    for p in files:text+=' Delete "$INSTDIR\\'+quote(p.relative_to(stage))+'"\n'
    text+=' Delete "$INSTDIR\\installer-test-mode.txt"\n Delete "$INSTDIR\\Uninstall.exe"\n'
    directories=sorted({p.parent for p in stage.rglob('*') if p.is_file()},key=lambda p:len(p.parts),reverse=True)
    for p in directories:
        if p!=stage:text+=' RMDir "$INSTDIR\\'+quote(p.relative_to(stage))+'"\n'
    text+=' RMDir "$INSTDIR"\nSectionEnd\n'
    if config['enabled']:text=text.replace('CreateShortcut \"$DESKTOP\\Flightline.lnk\" \"$INSTDIR\\Launch-Offline.cmd\"','CreateShortcut \"$DESKTOP\\Flightline.lnk\" \"$INSTDIR\\Launch-Cloud.cmd\"')
    if lan_proof:
        text=text.replace('Flightline - Cloud.lnk','Flightline - LAN Scenery.lnk')
        text='\n'.join(line.replace('Launch-Cloud.cmd','Launch-Server.cmd') if line.lstrip().startswith('CreateShortcut ') else line for line in text.split('\n'))
    nsi.write_text(text,encoding='utf-8-sig')
    compiler=R/'Tools/NSIS/nsis-3.13/Bin/makensis.exe'
    with (evidence/'compile.log').open('w') as log:subprocess.run([str(compiler),'/V2',str(nsi)],stdout=log,stderr=subprocess.STDOUT,check=True)
    release={'filename':installer.name,'bytes':installer.stat().st_size,'sha256':digest(installer),'signature':'UNSIGNED','transport':'trusted_lan_http' if lan_proof else 'https_or_unconfigured','payload_files':len(files),'installed_payload_bytes':sum(p.stat().st_size for p in files),'native_binary_sha256':digest(stage/'Flightline/Binaries/Win64/Flightline.exe'),'cloud_origin_configured':bool(config['origin']),'cloud_origin':config['origin'],'cloud_enabled':config['enabled'],'budget_bytes':config['budget_bytes'],'personal_saved_data_included':False,'aws_credentials_included':False,'source':'NSIS3.13 official SourceForge mirror; zlib license with bundled compression notices','test_directory':str(evidence)}
    if test:
        target=evidence/'InstalledClient'
        command='"'+str(installer)+'" /S /TEST /D='+str(target)
        subprocess.run(command,check=True,timeout=180)
        for name,record in payload.items():
            p=target/name
            if not p.is_file() or digest(p)!=record['sha256']:raise ValueError('installed payload mismatch: '+name)
        if (target/'Flightline/Saved').exists():raise ValueError('personal saved data leaked into clean installer')
        sentinel=target/'Flightline/Saved/user-preservation.txt';sentinel.parent.mkdir(parents=True);sentinel.write_text('keep user data')
        old=json.loads((target/'cloud-settings.json').read_text());old['download_bytes_per_second']=1234567
        if use_host:old.update(origin='',enabled=False)
        atomic_json(target/'cloud-settings.json',old)
        subprocess.run(command,check=True,timeout=180)
        assert sentinel.read_text()=='keep user data' and json.loads((target/'cloud-settings.json').read_text())['download_bytes_per_second']==1234567
        smoke=[str(target/'Flightline/FdmRuntime/python/python.exe'),str(target/'CloudScenery/cache_service.py'),'--config',str(target/'cloud-settings.json'),'--mode','offline','--game-arg=-nohmd','--game-arg=-FlightlineDesktop','--game-arg=-unattended','--game-arg=-FlightlineJoystickValidation','--game-arg=-FlightlineInputOwnershipQA','--game-arg=-ResX=1280','--game-arg=-ResY=720','--game-arg=-ForceRes','--game-arg=-abslog='+str(evidence/'installed-game.log')]
        with (evidence/'installed-launcher.log').open('w') as log:subprocess.run(smoke,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=150)
        probe=json.loads((target/'Flightline/Saved/Validation/unreal-joystick.json').read_text(encoding='utf-8-sig'))
        assert probe['solver_ready'] and probe['maximum_axis_ownership_error']==0
        shutil.copytree(target/'Flightline/Saved/Validation',evidence/'InstalledValidation',dirs_exist_ok=True)
        cloud_validation={}
        if use_host:
            from cache_service import settings_for_mode
            persisted=json.loads((target/'cloud-settings.json').read_text());defaults=json.loads((target/'cloud-host-default.json').read_text())
            assert persisted['origin']=='' and persisted['enabled'] is False
            assert settings_for_mode(persisted,defaults,'cloud')['origin']==config['origin']
            assert settings_for_mode(persisted,defaults,'offline')==persisted
            # Use the normal launch path and verified remote host after simulating a
            # preparation-to-live upgrade. Stored offline settings remain intact.
            live=list(smoke);live[live.index('offline')]='cloud';live[-1]='--game-arg=-abslog='+str(evidence/'installed-cloud-game.log')
            with (evidence/'installed-cloud-launcher.log').open('w') as log:subprocess.run(live,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=150)
            state=json.loads((target/'Flightline/.cloud/state.json').read_text());cloud_probe=json.loads((target/'Flightline/Saved/Validation/unreal-joystick.json').read_text(encoding='utf-8-sig'))
            assert state['enabled'] and state['downloads']>0 and state['errors']==0 and cloud_probe['solver_ready']
            shutil.copytree(target/'Flightline/Saved/Validation',evidence/'InstalledCloudValidation',dirs_exist_ok=True)
            cloud_validation={'installed_cloud_upgrade_origin_resolved':True,('real_lan_downloads' if lan_proof else 'real_https_downloads'):state['downloads'],'cloud_transport_errors':state['errors']}
        subprocess.run('"'+str(target/'Uninstall.exe')+'" /S',check=True,timeout=90)
        for _ in range(60):
            if not (target/'Flightline/Binaries/Win64/Flightline.exe').exists():break
            time.sleep(.5)
        assert sentinel.read_text()=='keep user data' and not (target/'Flightline/Binaries/Win64/Flightline.exe').exists()
        release['validation']={'full_installed_hash_check':True,'upgrade_preserves_saved_and_settings':True,'installed_solver_ready':probe['solver_ready'],'cache_controller_clean_exit':True,'axis_ownership_error':probe['maximum_axis_ownership_error'],'joystick_connected':probe['connected'],'uninstall_removed_runtime_preserved_saved':True,'physical_VR':'NOT_TESTED'}
        release['validation'].update(cloud_validation)
    atomic_json(out/'installer-release.json',release)
    (out/'Flightline-Setup.exe.sha256').write_text(release['sha256']+'  Flightline-Setup.exe\n',encoding='ascii')
    atomic_json(evidence/'installer-release.json',release)
    print(json.dumps(release),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--test',action='store_true');p.add_argument('--use-verified-host',action='store_true');p.add_argument('--lan-proof');a=p.parse_args();main(a.test,a.use_verified_host,a.lan_proof)
