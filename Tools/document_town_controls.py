from pathlib import Path
r=Path(__file__).resolve().parents[1];p=r/'Build-Unreal.ps1';s=p.read_text(encoding='utf-8-sig').replace("'REGIONAL-CITIES.md'","'REGIONAL-CITIES.md','TOWNS.md'");p.write_text(s,encoding='utf-8')
p=r/'REGIONAL-CITIES.md';s=p.read_text(encoding='utf-8-sig').replace('# Regional cities','# Regional cities\n\nThe initial257-center expansion below is now extended by the all-town pack. See TOWNS.md for current coverage and search controls.',1);p.write_text(s,encoding='utf-8')
