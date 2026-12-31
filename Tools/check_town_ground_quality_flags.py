from pathlib import Path
p=Path(__file__).resolve().parents[1]/'Tools/validate_town_database.py';s=p.read_text(encoding='utf-8');s=s.replace("shape['rectangles' if h[13]&1 else 'polygon_parts']+=1", "shape['rectangles' if h[13]&1 else 'polygon_parts']+=1;shape['bounded_ground_estimate_records']+=bool(h[13]&32)")
s=s.replace("assert total==d['counts']['baked_parts']==sum(d['height_sources'].values());anchors=[];", "assert total==d['counts']['baked_parts']==sum(d['height_sources'].values());assert shape['bounded_ground_estimate_records']==d['counts'].get('bounded_measured_neighbor_ground',0);anchors=[];")
p.write_text(s,encoding='utf-8')
