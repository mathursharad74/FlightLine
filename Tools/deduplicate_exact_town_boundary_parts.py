from pathlib import Path
p=Path(__file__).resolve().parents[1]/'Tools/merge_town_shards.py';s=p.read_text(encoding='utf-8');s=s.replace('threading,concurrent.futures as cf','threading,concurrent.futures as cf,re');s=s.replace('seen=set();seen_lock=', 'seen={};duplicate_ids=set();duplicate_stats=collections.Counter();seen_lock=')
s=s.replace("   with seen_lock:\n    assert h[0] not in seen,('Duplicate source part across disjoint envelopes',key,h[0]);seen.add(h[0])\n   buf.extend", "   digest=hashlib.blake2b(raw[start:pos],digest_size=16).digest()\n   with seen_lock:\n    previous=seen.get(h[0])\n    if previous is not None:\n     assert previous==(key,digest),('Conflicting source part geometry across envelopes',key,h[0]);duplicate_ids.add(h[0]);duplicate_stats['records']+=1;duplicate_stats['rectangles']+=bool(h[13]&1);duplicate_stats['holes']+=max(0,h[-2]-1);continue\n    seen[h[0]]=(key,digest)\n   buf.extend")
s=s.replace("assert total==counts['baked_parts']==sum(heights.values());del seen", "assert total+duplicate_stats['records']==counts['baked_parts']==sum(heights.values());del seen;counts['baked_parts']=total;counts['rectangular_instances']-=duplicate_stats['rectangles'];counts['courtyard_rings']-=duplicate_stats['holes'];counts['exact_shared_boundary_parts_deduplicated']=duplicate_stats['records']")
a=s.index("with gzip.open(tmp,'wb',compresslevel=1) as dst:");z=s.index("with gzip.open(tmp,'rb') as src:",a)
s=s[:a]+'''written_duplicates=set();provenance_records=0;skipped_records=0;pattern=re.compile(rb'^\\{"id":"([^"]+)","part":([0-9]+),')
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
''' +s[z:];p.write_text(s,encoding='utf-8')
