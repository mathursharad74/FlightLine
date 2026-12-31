"""AWS scenery setup. Plan is local; create/upload/enable require explicit actions.

Uses the official project-local AWS CLI. Never writes AWS credentials, creates
IAM users/keys, changes the full offline game, or deletes remote content.
"""
from pathlib import Path
import argparse,datetime,hashlib,json,os,shutil,subprocess,tempfile,urllib.request,urllib.error,html
from cache_service import Cache,load_manifest,digest,atomic_json

ROOT=Path(__file__).resolve().parents[2]
HOST=ROOT/'CloudSceneryHost'
SETUP=ROOT/'Saved/AWSSetup'
TEMPLATE=Path(__file__).with_name('aws-scenery-stack.json')

def cli(args,options,capture=True):
    executable=ROOT/'Tools/AWSCLI/Amazon/AWSCLIV2/aws.exe'
    if not executable.is_file():raise ValueError('project-local AWS CLI is missing')
    env=os.environ.copy();env['AWS_PAGER']='';env['AWS_CLI_AUTO_PROMPT']='off'
    command=[str(executable),*args,'--profile',options.profile,'--region',options.region,'--no-cli-pager']
    result=subprocess.run(command,env=env,check=True,stdout=subprocess.PIPE if capture else None,text=True,encoding='utf-8')
    return result.stdout if capture else ''

def outputs(options):
    response=json.loads(cli(['cloudformation','describe-stacks','--stack-name',options.stack,'--output','json'],options))
    rows=response['Stacks'][0]['Outputs'];result={v['OutputKey']:v['OutputValue'] for v in rows}
    if not result['BaseUrl'].startswith('https://') or not result['BaseUrl'].endswith('.cloudfront.net'):raise ValueError('unexpected CloudFront output')
    return result

def inventory():
    settings=json.loads((ROOT/'WindowsBuild-Cloud/cloud-settings.json').read_text(encoding='utf-8-sig'))
    manifest=HOST/'cloud-manifest.json.gz'
    if digest(manifest)!=settings['manifest_sha256']:raise ValueError('host/client manifest identity mismatch')
    m=load_manifest(manifest)
    if len(m['chunks'])!=len(list((HOST/'chunks').glob('*.zip'))):raise ValueError('host object inventory mismatch')
    return settings,m

def upload_private_storage(options):
    if not options.apply:raise ValueError('upload-storage requires --apply for the approved S3 storage/upload charges')
    settings,m=inventory();record=json.loads((SETUP/'storage-only.json').read_text())
    bucket=record['BucketName'];prefix='scenery/'+settings['manifest_sha256']+'/'
    identity=json.loads(cli(['sts','get-caller-identity','--output','json'],options))
    cli(['s3api','head-bucket','--bucket',bucket,'--expected-bucket-owner',identity['Account']],options)
    block=json.loads(cli(['s3api','get-public-access-block','--bucket',bucket,'--output','json'],options))['PublicAccessBlockConfiguration']
    if not all(block.get(k) is True for k in ['BlockPublicAcls','BlockPublicPolicy','IgnorePublicAcls','RestrictPublicBuckets']):raise ValueError('retained storage bucket is not fully public-access blocked')
    tags=json.loads(cli(['s3api','get-bucket-tagging','--bucket',bucket,'--output','json'],options))['TagSet']
    if not any(t['Key']=='Project' and t['Value']=='FlightlineScenery' for t in tags):raise ValueError('retained bucket does not carry the expected project tag')
    dest='s3://'+bucket+'/'+prefix
    cli(['s3','sync',str(HOST/'chunks'),dest+'chunks/','--content-type','application/zip','--cache-control','public,max-age=31536000,immutable','--only-show-errors','--no-progress'],options,False)
    for name in ['CREDITS.txt','NOTICES.txt','TERRAIN-COLOR.md','REGIONAL-SCENERY-README.md','HOSTING-GUIDE.md']:
        if (HOST/name).is_file():cli(['s3','cp',str(HOST/name),dest+name,'--content-type','text/plain; charset=utf-8','--only-show-errors','--no-progress'],options,False)
    cli(['s3','cp',str(HOST/'cloud-manifest.json.gz'),dest+'cloud-manifest.json.gz','--content-type','application/gzip','--cache-control','public,max-age=31536000,immutable','--only-show-errors','--no-progress'],options,False)
    response=json.loads(cli(['s3api','list-objects-v2','--bucket',bucket,'--prefix',prefix+'chunks/','--output','json'],options))
    actual={v['Key']:v['Size'] for v in response.get('Contents',[])}
    expected={prefix+c['url']:c['bytes'] for c in m['chunks'].values()}
    if actual!=expected:raise ValueError('remote storage chunk inventory/size mismatch')
    ident=min(m['chunks'],key=lambda i:m['chunks'][i]['bytes'])
    with tempfile.TemporaryDirectory(prefix='flightline-s3-verify-') as folder:
        folder=Path(folder);manifest=folder/'manifest.gz';chunk=folder/'sample.zip'
        cli(['s3api','get-object','--bucket',bucket,'--key',prefix+'cloud-manifest.json.gz',str(manifest)],options)
        cli(['s3api','get-object','--bucket',bucket,'--key',prefix+m['chunks'][ident]['url'],str(chunk)],options)
        if digest(manifest)!=settings['manifest_sha256'] or digest(chunk)!=ident:raise ValueError('authenticated S3 sample verification failed')
    direct='https://'+bucket+'.s3.'+options.region+'.amazonaws.com/'+prefix+'cloud-manifest.json.gz'
    try:
        with urllib.request.urlopen(direct,timeout=15):raise ValueError('storage object is anonymously readable')
    except urllib.error.HTTPError as error:
        if error.code!=403:raise
    result={'BucketName':bucket,'region':options.region,'prefix':prefix,'chunk_count':len(actual),'chunk_bytes':sum(actual.values()),'manifest_sha256':settings['manifest_sha256'],'verified_chunk':ident,'anonymous_access':'403 denied','public_access_block':block,'cloudfront_status':'BLOCKED_ACCOUNT_VERIFICATION','uploaded':True,'verified_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
    atomic_json(SETUP/'storage-upload-receipt.json',result);record.update(uploaded=True,chunk_count=len(actual));atomic_json(SETUP/'storage-only.json',record)
    print('Private S3 storage upload and verification complete. Public delivery remains blocked pending AWS verification.')

def installer_action(options):
    release_dir=ROOT/'InstallerRelease';record=json.loads((release_dir/'installer-release.json').read_text())
    exe=release_dir/'Flightline-Setup.exe'
    if digest(exe)!=record['sha256'] or exe.stat().st_size!=record['bytes']:raise ValueError('installer identity mismatch; rebuild before publishing')
    values=outputs(options);key='downloads/'+record['sha256']+'/'
    url=values['BaseUrl']+'/'+key+'Flightline-Setup.exe'
    if options.action=='upload-installer':
        if not options.apply:raise ValueError('upload-installer requires --apply after publication/cost review')
        checks=record.get('validation',{})
        required=['full_installed_hash_check','upgrade_preserves_saved_and_settings','installed_solver_ready','cache_controller_clean_exit','uninstall_removed_runtime_preserved_saved','installed_cloud_upgrade_origin_resolved']
        if not all(checks.get(name) is True for name in required):raise ValueError('installer has not passed required real install/runtime/upgrade/uninstall checks')
        settings=json.loads((ROOT/'WindowsBuild-Cloud/cloud-settings.json').read_text())
        expected_origin=values['BaseUrl']+'/scenery/'+settings['manifest_sha256']+'/'
        if not record.get('cloud_origin_configured') or record.get('cloud_origin')!=expected_origin:raise ValueError('final installer needs the verified scenery origin: rebuild with --use-verified-host first')
        public={k:record[k] for k in ['filename','bytes','sha256','signature','installed_payload_bytes','native_binary_sha256','cloud_origin','cloud_enabled','budget_bytes']}
        public['validation']=record.get('validation',{})
        public_path=SETUP/'public-installer-release.json';atomic_json(public_path,public)
        page=SETUP/'installer-download.html'
        page.write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>Download Flightline</title><meta name="viewport" content="width=device-width,initial-scale=1"><body style="font:18px/1.6 system-ui;max-width:850px;margin:60px auto;padding:20px"><h1>Flightline for Windows</h1><p><a download href="'+html.escape(url,quote=True)+'">Download Flightline-Setup.exe</a> ('+str(round(record['bytes']/1e9,2))+' GB)</p><p>Installs the compact game and Boston starter cache. Additional scenery downloads on demand; cached Offline mode remains available. The installed client manages up to 5 GB.</p><p>Windows x64 and compatible graphics drivers required. Quest Link is installed separately for VR. This installer is unsigned; no verified publisher or SmartScreen reputation is claimed.</p><p>SHA-256: <code style="overflow-wrap:anywhere">'+record['sha256']+'</code></p><p><a href="'+html.escape(values['BaseUrl']+'/'+key+'installer-release.json',quote=True)+'">Release details</a></p></body></html>',encoding='utf-8')
        dest='s3://'+values['BucketName']+'/'+key
        cli(['s3','cp',str(exe),dest+'Flightline-Setup.exe','--content-type','application/octet-stream','--content-disposition','attachment; filename="Flightline-Setup.exe"','--cache-control','public,max-age=31536000,immutable','--only-show-errors','--no-progress'],options,False)
        for file,name,kind in [(release_dir/'Flightline-Setup.exe.sha256','Flightline-Setup.exe.sha256','text/plain'),(public_path,'installer-release.json','application/json')]:
            cli(['s3','cp',str(file),dest+name,'--content-type',kind,'--cache-control','public,max-age=31536000,immutable','--only-show-errors','--no-progress'],options,False)
        cli(['s3','cp',str(page),'s3://'+values['BucketName']+'/downloads/index.html','--content-type','text/html; charset=utf-8','--cache-control','public,max-age=300','--only-show-errors','--no-progress'],options,False)
        atomic_json(SETUP/'installer-upload-receipt.json',{'url':url,'sha256':record['sha256'],'download_page':values['BaseUrl']+'/downloads/index.html'})
        print('Installer uploaded; verify-installer will check its complete HTTPS download.');return
    receipt=json.loads((SETUP/'installer-upload-receipt.json').read_text())
    if receipt['url']!=url or receipt['sha256']!=record['sha256']:raise ValueError('installer upload receipt mismatch')
    h=hashlib.sha256();count=0
    with urllib.request.urlopen(urllib.request.Request(url,headers={'Accept-Encoding':'identity'}),timeout=30) as response:
        if response.url!=url:raise ValueError('unexpected installer redirect')
        while True:
            block=response.read(1024*1024)
            if not block:break
            count+=len(block)
            if count>record['bytes']:raise ValueError('download exceeds installer size')
            h.update(block)
    if count!=record['bytes'] or h.hexdigest()!=record['sha256']:raise ValueError('complete installer download does not match published artifact')
    atomic_json(SETUP/'installer-endpoint-verification.json',{'url':url,'bytes':count,'sha256':h.hexdigest(),'verified_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
    print('Full installer HTTPS download verified: '+url)

def main(options):
    SETUP.mkdir(parents=True,exist_ok=True)
    if options.action=='upload-storage':return upload_private_storage(options)
    if options.action in ('upload-installer','verify-installer'):return installer_action(options)
    settings,m=inventory();prefix='scenery/'+settings['manifest_sha256']
    if options.action=='plan':
        plan={'region':options.region,'stack':options.stack,'profile':options.profile,'template':str(TEMPLATE),
              'chunks':len(m['chunks']),'chunk_bytes':sum(c['bytes'] for c in m['chunks'].values()),
              'prefix':prefix,'manifest_sha256':settings['manifest_sha256'],
              'resources':[v['Type'] for v in json.loads(TEMPLATE.read_text())['Resources'].values()],
              'public_access':'CloudFront HTTPS GET/HEAD; S3 remains private. Anyone with an object URL can download.',
              'billing':'Standard pay-as-you-go S3/CloudFront. No EC2/domain/paid plan. Charges depend on usage; no hard spending cap.',
              'retention':'Bucket and scenery retained if the stack is deleted; storage billing continues until explicitly removed.',
              'installer_release':str(ROOT/'InstallerRelease/installer-release.json'),
              'installer_layout':'downloads/<installer-sha256>/Flightline-Setup.exe; downloads/index.html',
              'aws_calls_made':False,'resources_created':False,'client_enabled':False}
        atomic_json(SETUP/'scenery-plan.json',plan);print(json.dumps(plan,indent=2));return
    if options.action=='validate':
        cli(['sts','get-caller-identity','--output','json'],options)
        response=cli(['cloudformation','validate-template','--template-body','file://'+str(TEMPLATE),'--output','json'],options)
        (SETUP/'template-validation.json').write_text(response,encoding='utf-8');print('Authenticated account and CloudFormation template validated; no resources created.');return
    if options.action=='create':
        if not options.apply:raise ValueError('create requires --apply after review of scenery-plan.json and costs/public CDN access')
        command=['cloudformation','deploy','--template-file',str(TEMPLATE),'--stack-name',options.stack,'--no-fail-on-empty-changeset','--tags','Project=FlightlineScenery']
        if options.existing_bucket:command+=['--parameter-overrides','ExistingBucketName='+options.existing_bucket]
        cli(command,options,False)
        atomic_json(SETUP/'stack-outputs.json',outputs(options));print('Stack ready; scenery has not been uploaded or enabled.');return
    values=outputs(options);origin=values['BaseUrl']+'/'+prefix+'/'
    if options.action=='upload':
        if not options.apply:raise ValueError('upload requires --apply; this publishes read-only scenery URLs and transfers the hosting bundle')
        destination='s3://'+values['BucketName']+'/'+prefix+'/'
        cli(['s3','sync',str(HOST/'chunks'),destination+'chunks/','--content-type','application/zip','--cache-control','public,max-age=31536000,immutable','--only-show-errors','--no-progress'],options,False)
        for name in ['CREDITS.txt','NOTICES.txt','TERRAIN-COLOR.md','REGIONAL-SCENERY-README.md','HOSTING-GUIDE.md']:
            if (HOST/name).is_file():cli(['s3','cp',str(HOST/name),destination+name,'--content-type','text/plain; charset=utf-8','--only-show-errors','--no-progress'],options,False)
        cli(['s3','cp',str(HOST/'cloud-manifest.json.gz'),destination+'cloud-manifest.json.gz','--content-type','application/gzip','--cache-control','public,max-age=31536000,immutable','--only-show-errors','--no-progress'],options,False)
        atomic_json(SETUP/'upload-receipt.json',{'origin':origin,'manifest_sha256':settings['manifest_sha256'],'chunk_count':len(m['chunks']),'completed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
        print('Upload completed; client remains disabled. Verify the endpoint next.');return
    if options.action=='verify':
        receipt=json.loads((SETUP/'upload-receipt.json').read_text())
        if receipt['origin']!=origin or receipt['manifest_sha256']!=settings['manifest_sha256']:raise ValueError('upload receipt does not match selected stack/dataset')
        request=urllib.request.Request(origin+'cloud-manifest.json.gz',headers={'Accept-Encoding':'identity'})
        with urllib.request.urlopen(request,timeout=30) as reply:
            if reply.url!=request.full_url:raise ValueError('unexpected endpoint redirect')
            body=reply.read(80*1024*1024+1)
        if hashlib.sha256(body).hexdigest()!=settings['manifest_sha256']:raise ValueError('remote manifest hash mismatch')
        ident=min(m['chunks'],key=lambda i:m['chunks'][i]['bytes'])
        with tempfile.TemporaryDirectory(prefix='aws-scenery-verify-') as folder:
            cache=Cache(folder,m,origin,True,budget=256*1024*1024)
            if not cache.fetch(ident):raise ValueError('real cache download/verification failed')
        # Confirm the object cannot be read directly from S3 without credentials.
        s3='https://'+values['BucketName']+'.s3.'+options.region+'.amazonaws.com/'+prefix+'/cloud-manifest.json.gz'
        try:
            with urllib.request.urlopen(s3,timeout=15):raise ValueError('S3 object is anonymously accessible')
        except urllib.error.HTTPError as error:
            if error.code!=403:raise
        atomic_json(SETUP/'endpoint-verification.json',{'origin':origin,'manifest_sha256':settings['manifest_sha256'],'verified_chunk':ident,'s3_anonymous_access':'403 denied','verified_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()})
        print('HTTPS manifest and real cache chunk verified; direct S3 access denied. Client remains disabled.');return
    if options.action=='enable':
        if not options.apply:raise ValueError('enable requires --apply')
        proof=json.loads((SETUP/'endpoint-verification.json').read_text())
        if proof['origin']!=origin or proof['manifest_sha256']!=settings['manifest_sha256']:raise ValueError('endpoint proof does not match selected stack/dataset')
        target=ROOT/'WindowsBuild-Cloud/cloud-settings.json';backup=SETUP/('cloud-settings-before-enable-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S')+'.json')
        shutil.copy2(target,backup);settings.update(enabled=True,origin=origin)
        atomic_json(target,settings);print('Cloud scenery enabled; offline launch and 5GB budget preserved.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['plan','validate','create','upload','upload-storage','verify','enable','upload-installer','verify-installer'])
    parser.add_argument('--profile',default='flightline');parser.add_argument('--region',default='us-east-1');parser.add_argument('--stack',default='flightline-scenery');parser.add_argument('--apply',action='store_true');parser.add_argument('--existing-bucket')
    try:main(parser.parse_args())
    except (ValueError,OSError,subprocess.CalledProcessError) as error:parser.exit(1,'AWS scenery setup: '+str(error)+'\n')
