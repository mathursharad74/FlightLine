"""Publish only a validated code/loose-data update; retain accepted cooked assets."""
from pathlib import Path
import hashlib,json,shutil
R=Path(__file__).resolve().parents[1]
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,j):p.write_text(json.dumps(j,indent=2)+'\n',encoding='utf-8')
def main():
    evidence=R/'Saved/Validation/TerrainColor-20261217'
    tests=evidence/'DetailPreserved';j=read(tests/'automated-results.json')
    assert j['passed'] and read(tests/'visual-review.json')['accepted_for_promotion']
    assert read(evidence/'geography.json')['passed'] and read(evidence/'data-audit.json')['passed']
    assert sha(R/'Binaries/Win64/Flightline.exe')==j['build_sha256']
    data=R/'SceneryRuntime/TerrainColor';idx=read(data/'index.json')
    assert sha(data/'index.json')==j['index_sha256']
    base=R/'WindowsBuild-VR-Candidate';exe=base/'Flightline/Binaries/Win64/Flightline.exe'
    oldsha=sha(exe);assert oldsha=='381524b0afef63608858b95f4b1f393c680aed48e30ad2c288a9e3b240e78427','Unexpected current package; review before promotion'
    for name,digest in j['cooked_assets_sha256'].items():assert sha(base/'Flightline/Content/Paks'/name)==digest
    protected={p:sha(base/'Flightline/Saved'/p) for p in ['Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini']}
    rollback=R/'Saved/Rollback/TerrainColor-20261217';rollback.mkdir(parents=True,exist_ok=False)
    for rel in ['Flightline/Binaries/Win64/Flightline.exe','Flightline/CREDITS.txt','REGIONAL-SCENERY-RELEASE.json']:
        src=base/rel
        if src.exists():dst=rollback/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
    target=base/'Flightline/SceneryRuntime/TerrainColor';assert not target.exists()
    pending=target.with_name('TerrainColor.incoming');assert not pending.exists()
    shutil.copytree(data,pending)
    for row in idx['tiles']:assert sha(pending/row['file'])==row['sha256']
    assert sha(pending/'index.json')==j['index_sha256'];pending.rename(target)
    shutil.copy2(R/'CREDITS.txt',base/'Flightline/CREDITS.txt')
    shutil.copy2(R/'TERRAIN-COLOR.md',base/'TERRAIN-COLOR.md')
    temp=exe.with_suffix('.terrain-update');shutil.copy2(R/'Binaries/Win64/Flightline.exe',temp);assert sha(temp)==j['build_sha256'];temp.replace(exe)
    for p,digest in protected.items():assert sha(base/'Flightline/Saved'/p)==digest
    report=dict(ready_for_desktop_play=True,update='Geographic satellite terrain color with mapped streets retained',
        build_sha256=sha(exe),previous_build_sha256=oldsha,rollback_directory=str(rollback.relative_to(R)),
        source='NASA Earth Observatory / GIBS, historical2004 MODIS nominal500m; MassGIS2023 photos retain priority',
        index_sha256=j['index_sha256'],added_color_tiles=len(idx['tiles']),new_data_hash_verified=True,
        base_cooked_assets_unchanged=j['cooked_assets_sha256'],
        inherited_base_manifest_sha256='19f2556c838adff93c3133da5aa6e04d1a6968f675544b3cdac569d757130028',
        native_tests_passed=j['native_succeeded'],visual_review=str((tests/'visual-review.json').relative_to(R)),
        acceptance_report=str((tests/'automated-results.json').relative_to(R)),
        boston_frame_ratios=j['boston_ratios'],flights=j['flights'],protected_preferences_sha256=protected,
        runtime_online_access_added=False,physical_headset_tested=False,
        limitations=['Historical coarse satellite color is not contemporary high-resolution imagery or dynamic seasons.',
                    'Existing schematic buildings, shoreline/drainage artifacts and bright/hazy lighting remain.',
                    'User-reported nose/HUD/shadow flicker remains under separate investigation; this update is not a flicker fix.'])
    write(evidence/'release.json',report);write(base/'TERRAIN-COLOR-RELEASE.json',report)
    write(base/'REGIONAL-SCENERY-RELEASE.json',report)
    status=R/'Docs/FlightGear-Parity/STATUS.json';s=read(status)
    s['terrain_color'].update(state='PROMOTED_DESKTOP',playable_release_changed=True,native_tests_passed=j['native_succeeded'],release_report='Saved/Validation/TerrainColor-20261217/release.json',limitations=report['limitations'])
    s['regional_readiness_report']='Saved/Validation/TerrainColor-20261217/release.json'
    s['phase']='Real-data regional terrain color promoted after native, geographic, visual and moving-flight checks; nose/HUD/shadow flicker remains OPEN'
    s['visual_disturbance_qa']['playable_binary_changed']=True
    s['visual_disturbance_qa']['unrelated_build_update']='Terrain color only; no flicker fix claimed'
    write(status,s)
    print(json.dumps({'promoted':True,'build_sha256':sha(exe),'rollback':str(rollback),'protected_preferences_preserved':True}),flush=True)
if __name__=='__main__':main()
