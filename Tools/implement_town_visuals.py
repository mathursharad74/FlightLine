from pathlib import Path
p=Path(__file__).resolve().parents[1]/'Tools/prepare_city_ground_visuals.py';s=p.read_text(encoding='utf-8-sig');s=s.replace("for kind in ['imagery','shoreline']", "townmode='--towns' in sys.argv\nif townmode:regions=[reg for reg in regions if reg['key'].startswith('towns-')]\nfor kind in ['imagery','shoreline']")
s=s.replace('visual=[];keys=[]','visual=list(prior_visuals.values()) if townmode else [];keys=[]')
s=s.replace('for key in rows:\n tile=', 'for key in rows:\n if townmode and key in prior_visuals:continue\n tile=')
p.write_text(s,encoding='utf-8')
