"""Merge independently prepared town tiles with the immutable shipped city baseline."""
from pathlib import Path
import json,struct,hashlib,collections,gzip,sys,shutil,time,threading,concurrent.futures as cf,re,os
from scenery_regions import expansion_regions
r=Path(__file__).resolve().parents[1];sys.path.insert(0,str(r/'FdmRuntime'));import geography
s=r/'SourceAssets/RegionalCities';t=r/'SourceAssets/RegionalTowns';o=r/'SceneryRuntime/RegionalCities';base=Path(os.environ.get('FLIGHTLINE_SCENERY_BASE_RUNTIME',str(r/'WindowsBuild-VR-Candidate/Flightline/SceneryRuntime/RegionalCities')));prior=json.loads((base/'index.json').read_text(encoding='utf-8'));plan=expansion_regions(r,json.loads((s/'urban-acquisition-plan.json').read_text(encoding='utf-8'))['regions']);sources=[(base,prior)];counts=collections.Counter();heights=collections.Counter();attribution=collections.Counter();tilefiles=collections.defaultdict(list)
for reg in plan:
 root=t/'Shards'/reg['key'];assert (root/'shard-identity.json').exists();j=json.loads((root/'index.json').read_text(encoding='utf-8'));sources.append((root,j))
for root,j in sources:
 counts.update(j['counts']);heights.update(j['height_sources'])
 for a in j['source_attribution']:attribution[(a['dataset'],a['license'])]+=a['uses']
 for tile in j['tiles']:tilefiles[tuple(tile['key'])].append((root,tile))
seen={};duplicate_ids=set();duplicate_stats=collections.Counter();seen_lock=threading.Lock();head=struct.Struct('<Q11f4BIII');tiles=[];total=0
def merge_tile(job):
 key,files=job
 buf=bytearray();num=rect=0;maxh=0
 for root,row in files:
  p=root/row['file'];raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==row['sha256'];assert raw[:8]==b'FLCITY2\0';n=struct.unpack_from('<I',raw,8)[0];assert n==row['buildings'];pos=12
  for _ in range(n):
   start=pos;h=head.unpack_from(raw,pos);pos+=head.size+h[-3]*8+h[-2]*4+h[-1]*4;assert pos<=len(raw);
   digest=hashlib.blake2b(raw[start:pos],digest_size=16).digest()
   with seen_lock:
    previous=seen.get(h[0])
    if previous is not None:
     assert previous==(key,digest),('Conflicting source part geometry across envelopes',key,h[0]);duplicate_ids.add(h[0]);duplicate_stats['records']+=1;duplicate_stats['rectangles']+=bool(h[13]&1);duplicate_stats['holes']+=max(0,h[-2]-1);continue
    seen[h[0]]=(key,digest)
   buf.extend(raw[start:pos]);num+=1;rect+=bool(h[13]&1);maxh=max(maxh,h[4])
  assert pos==len(raw)
 p=o/'Buildings'/f'{key[0]}_{key[1]}.bin';tmp=p.with_suffix('.partial');payload=b'FLCITY2\0'+struct.pack('<I',num)+buf;digest=hashlib.sha256(payload).hexdigest();tmp.write_bytes(payload);tmp.replace(p);return {'key':list(key),'file':str(p.relative_to(o)).replace('\\','/'),'sha256':digest,'buildings':num,'max_height_m':maxh,'rectangles':rect}
with cf.ThreadPoolExecutor(max_workers=6) as pool:
 items=iter(sorted(tilefiles.items()));pending=collections.deque();i=0
 for _ in range(24):
  item=next(items,None)
  if item is not None:pending.append(pool.submit(merge_tile,item))
 while pending:
  row=pending.popleft().result();tiles.append(row);total+=row['buildings'];i+=1
  if i%1000==0:print('MERGED_TOWN_TILES',i,'/',len(tilefiles),total,flush=True)
  item=next(items,None)
  if item is not None:pending.append(pool.submit(merge_tile,item))
assert total+duplicate_stats['records']==counts['baked_parts']==sum(heights.values());del seen;counts['baked_parts']=total;counts['rectangular_instances']-=duplicate_stats['rectangles'];counts['courtyard_rings']-=duplicate_stats['holes'];counts['exact_shared_boundary_parts_deduplicated']=duplicate_stats['records']
out=o/'building-provenance.jsonl.gz';tmp=out.with_suffix('.partial');uncompressed=hashlib.sha256();size=0
written_duplicates=set();provenance_records=0;skipped_records=0;pattern=re.compile(rb'^\{"id":"([^"]+)","part":([0-9]+),')
with gzip.open(tmp,'wb',compresslevel=1) as dst:
 for root,j in sources:
  src=gzip.open(root/'building-provenance.jsonl.gz','rb') if root==base else (root/'building-provenance.jsonl').open('rb')
  with src:
   for line in src:
    match=pattern.match(line);assert match,'Unknown provenance layout';sid=int.from_bytes(hashlib.blake2b(match[1]+b':'+match[2],digest_size=8).digest(),'little')
    if sid in duplicate_ids:
     if sid in written_duplicates:
      skipped_records+=1;record=json.loads(line);heights[record['height_source']]-=1
      for source in record.get('sources') or []:attribution[(source.get('dataset','unknown'),source.get('license','unknown'))]-=1
      continue
     written_duplicates.add(sid)
    uncompressed.update(line);size+=len(line);dst.write(line);provenance_records+=1
assert skipped_records==duplicate_stats['records'] and provenance_records==total==sum(heights.values())
with gzip.open(tmp,'rb') as src:assert hashlib.file_digest(src,'sha256').hexdigest()==uncompressed.hexdigest()
tmp.replace(out);prov={'file':out.name,'uncompressed_bytes':size,'uncompressed_sha256':uncompressed.hexdigest(),'compressed_sha256':hashlib.file_digest(out.open('rb'),'sha256').hexdigest(),'format':'One independently source-attributed building part per JSONL line; gzip1'};(o/'provenance-index.json').write_text(json.dumps(prov,indent=2),encoding='utf-8')
inv=json.loads((s/'city-inventory.json').read_text(encoding='utf-8'));cities=[];basecities={x['geoname_id']:x for x in prior['cities']}
for c in inv['cities']:
 e,n=geography.project(c['lat'],c['lon']);cities.append({**basecities.get(c['geoname_id'],{}),**c,'east_m':e,'north_m':n})
j={**prior,'counts':dict(counts),'height_sources':dict(heights),'source_attribution':[{'dataset':k[0],'license':k[1],'uses':v} for k,v in attribution.items()],'cities':cities,'tiles':tiles,'coverage_scope':'Full requested administrative footprint queries, including towns/hamlets/farms outside city envelopes. Rendered mapped footprints >=12m2; source omissions and explicit height estimates remain. Quebec measured ground follows mapped buildings and approach buffers, not all uninhabited terrain.','town_expansion':{'settlement_entries':len(cities),'additional_envelopes':len(plan),'baseline_parts':prior['counts']['baked_parts'],'added_parts':total-prior['counts']['baked_parts'],'source_catalogue':'GeoNames complete US/CA populated-settlement records without population cutoff; includes neighborhoods and hamlets'}}
(o/'index.json').write_text(json.dumps(j,indent=2,ensure_ascii=False),encoding='utf-8');(s/'bake-report.json').write_text(json.dumps(j,indent=2,ensure_ascii=False),encoding='utf-8');print('ALL_TOWNS_MERGED',len(cities),total,'parts',len(tiles),'tiles',flush=True)
