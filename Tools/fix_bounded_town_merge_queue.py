from pathlib import Path
p=Path(__file__).resolve().parents[1]/'Tools/merge_town_shards.py';s=p.read_text(encoding='utf-8');a=s.index('with cf.ThreadPoolExecutor(max_workers=6) as pool:');z=s.index("assert total==counts['baked_parts']",a);s=s[:a]+'''with cf.ThreadPoolExecutor(max_workers=6) as pool:
 items=iter(sorted(tilefiles.items()));pending=collections.deque();i=0
 for _ in range(24):
  item=next(items,None)
  if item is not None:pending.append(pool.submit(merge_tile,item))
 while pending:
  row=pending.popleft().result();tiles.append(row);total+=row['buildings'];i+=1
  if i%1000==0:print('MERGED_TOWN_TILES',i,'/',len(tilefiles),total,flush=True)
  item=next(items,None)
  if item is not None:pending.append(pool.submit(merge_tile,item))
''' +s[z:];p.write_text(s,encoding='utf-8')
