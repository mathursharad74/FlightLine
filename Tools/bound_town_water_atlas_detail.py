from pathlib import Path
p=Path(__file__).resolve().parents[1]/'Tools/prepare_city_ground_visuals.py';s=p.read_text(encoding='utf-8');s=s.replace("roadrows=pq.read_table", "if townmode:wg=list(shapely.simplify(wg,.00002,preserve_topology=True)) # <=2.3m angular tolerance, below new raster pixel size; source data preserved.\n roadrows=pq.read_table");p.write_text(s,encoding='utf-8')
