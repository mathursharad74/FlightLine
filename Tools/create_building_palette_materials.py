from pathlib import Path
p=Path(__file__).with_name("create_regional_city_materials.py")
exec(compile(p.read_text(encoding="utf-8").split("for name,ridge in")[0],str(p),"exec"))
