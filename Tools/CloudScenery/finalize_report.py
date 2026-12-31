"""Record measured compact-client evidence; never promotes over full offline."""
from pathlib import Path
import json,shutil,datetime
from cache_service import digest,atomic_json

R=Path(__file__).resolve().parents[2];O=R/'Saved/Validation/CloudScenery-20261219'

def main():
    p=json.loads((O/'package-validation.json').read_text())
    flights=p['moving_flights'];a=flights['WarmOfflineFlight']['wall_frame'];b=flights['SlowCloudFlight']['wall_frame']
    performance={'scope':'Two automated desktop flights, same route/cached departure, normal renderer; slow cloud adds arriving detail. Not worn VR or proof of zero streaming stalls.',
        'warm_elapsed_seconds':flights['WarmOfflineFlight']['elapsed_seconds'],'slow_cloud_elapsed_seconds':flights['SlowCloudFlight']['elapsed_seconds'],
        'p95_ratio':b['p95_ms']/a['p95_ms'],'p99_ratio':b['p99_ms']/a['p99_ms'],
        'warm_wall':a,'slow_cloud_wall':b}
    performance['gate_passed']=performance['p95_ratio']<=1.15 and performance['p99_ratio']<=1.25 and b['max_ms']<=max(50,a['max_ms']*1.25) and b['over_100ms']<=a['over_100ms']
    performance['startup_wall_frames']={n:json.loads((O/n/'unreal-live-flight-performance.json').read_text(encoding='utf-8-sig'))['startup_wall_frame'] for n in flights}
    native=json.loads((O/'Native/index.json').read_text(encoding='utf-8-sig'))
    assert native['succeeded']==46 and native['failed']==0
    assert 'Ran 28 tests' in (O/'cache-tests-final.log').read_text() and '\nOK' in (O/'cache-tests-final.log').read_text()
    assert '\nOK' in (O/'publisher-tests.log').read_text()
    install=R/'WindowsBuild-Cloud';offline=R/'WindowsBuild-VR-Candidate';settings=json.loads((install/'cloud-settings.json').read_text())
    assert not settings['enabled'] and settings['origin']=='' and settings['budget_bytes']==5_000_000_000
    assert digest(offline/'Flightline/Binaries/Win64/Flightline.exe')=='aaf337a35ed9358441955610c18af87b95ab546d46d815b99de5323f9aacd241'
    preserved={}
    for name in ['Controls/Logitech046D-C215-center.txt','Flightline/session-v1.json','Config/Windows/GameUserSettings.ini']:
        source=offline/'Flightline/Saved'/name;dest=install/'Flightline/Saved'/name
        assert source.read_bytes()==dest.read_bytes();preserved[name]=digest(dest)
    cooked={}
    for source in (offline/'Flightline/Content/Paks').glob('*'):
        if source.is_file():
            relative=source.relative_to(offline);target=install/relative
            assert target.is_file() and digest(source)==digest(target);cooked[str(relative)]=digest(target)
    shutil.copy2(Path(__file__).with_name('cache_service.py'),install/'CloudScenery/cache_service.py')
    report={'recorded_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'package':'WindowsBuild-Cloud','native_binary_sha256':digest(install/'Flightline/Binaries/Win64/Flightline.exe'),
        'native_tests_passed':46,'cache_fault_tests_passed':28,'publisher_contract_tests_passed':1,
        'hosting':json.loads((R/'CloudSceneryHost/PUBLISH-REPORT.json').read_text()),
        'production_origin_configured':False,'uploaded':False,'budget_bytes':5_000_000_000,
        'offline_smoke':{k:v for k,v in p.items() if k not in ('moving_flights','warm_artifacts','slow_cloud_artifacts')},
        'performance':performance,'physical_headset_acceptance':'PENDING_WORN_FOCUSED_TEST',
        'joystick_acceptance':'PENDING_DEVICE_CONNECTION' if not p['joystick_connected'] else 'STARTUP_DETECTION_ONLY',
        'protected_settings_sha256':preserved,'unchanged_cooked_assets_sha256':cooked,
        'full_offline_unchanged':True,'full_offline_binary_sha256':digest(offline/'Flightline/Binaries/Win64/Flightline.exe'),
        'limits':['Public HTTPS hosting has not been configured or tested.',
                  'Existing non-download VR stutter/tearing is not certified fixed.',
                  'The 5GB application budget excludes the separate offline, hosting and developer folders and Windows/driver caches.',
                  'Slow connections/high flight speeds can outrun downloads; uncached detail is deferred.',
                  'Scenery remains the existing regional source derivatives, with existing datum/detail limitations.']}
    report['logical_install_bytes']=sum(f.stat().st_size for f in install.rglob('*') if f.is_file())
    assert report['logical_install_bytes']<report['budget_bytes']
    atomic_json(O/'readiness.json',report);atomic_json(install/'CLOUD-RELEASE.json',report)
    # Include the installed release record itself in the final logical size.
    report['logical_install_bytes']=sum(f.stat().st_size for f in install.rglob('*') if f.is_file())
    atomic_json(O/'readiness.json',report);atomic_json(install/'CLOUD-RELEASE.json',report)
    status_path=R/'Docs/FlightGear-Parity/STATUS.json';status=json.loads(status_path.read_text(encoding='utf-8-sig'))
    status['updated']=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    status['phase']='Optional compact cloud client prepared; full offline retained; hosting unconfigured'
    status['next']='Choose an HTTPS host; connect joystick and complete worn Quest Link acceptance. Review cloud readiness performance gate before promotion.'
    status['cloud_scenery']={'package':'WindowsBuild-Cloud','report':'Saved/Validation/CloudScenery-20261219/readiness.json','budget_bytes':5_000_000_000,
       'logical_install_bytes':report['logical_install_bytes'],'uploaded':False,'origin_configured':False,
       'native_tests_passed':46,'cache_tests_passed':28,'desktop_performance_gate_passed':performance['gate_passed'],
       'physical_headset_acceptance':report['physical_headset_acceptance'],'joystick_acceptance':report['joystick_acceptance']}
    status_path.write_text(json.dumps(status,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'install_bytes':report['logical_install_bytes'],'performance':performance,'origin_configured':False,'vr_acceptance':report['physical_headset_acceptance']}))

if __name__=='__main__':main()
