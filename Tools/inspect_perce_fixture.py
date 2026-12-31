from pathlib import Path
import json
r=Path(__file__).resolve().parents[1];d=json.loads((r/'SourceAssets/RegionalCities/city-inventory.json').read_text(encoding='utf-8'));print(json.dumps([x for x in d['cities'] if x['jurisdiction']=='QC' and x['ascii'].casefold()=='perce'],ensure_ascii=True))
