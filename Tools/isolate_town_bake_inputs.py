from pathlib import Path
r=Path(__file__).resolve().parents[1];p=r/'Tools/prepare_town_shards.py';s=p.read_text(encoding='utf-8-sig');s=s.replace("'ground':sha(r/'SceneryRuntime/RegionalCities/Ground/index.json')", "'ground':hashlib.sha256(json.dumps([(x['key'],x['file'],x['sha256']) for x in json.loads((r/'SceneryRuntime/RegionalCities/Ground/index.json').read_text(encoding='utf-8'))['tiles']],sort_keys=True).encode()).hexdigest()")
p.write_text(s,encoding='utf-8')
p=r/'Tools/prepare_city_ground_visuals.py';s=p.read_text(encoding='utf-8');s=s.replace("(O/'index.json').write_text(json.dumps(extra,indent=2),encoding='utf-8');", "(O/'index.partial.json').write_text(json.dumps(extra,indent=2),encoding='utf-8');(O/'index.partial.json').replace(O/'index.json');")
p.write_text(s,encoding='utf-8')
