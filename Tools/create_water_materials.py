"""Build water only, preserving building/runway/terrain material ownership."""
from pathlib import Path
import runpy,json
import unreal as u
R=Path(__file__).resolve().parents[1];E=u.MaterialEditingLibrary
helper=runpy.run_path(str(R/'Tools/water_material_nodes.py'))
m=u.load_asset('/Game/Flightline/Materials/M_MAOcean');assert m
E.delete_all_material_expressions(m);m.set_editor_property('blend_mode',u.BlendMode.BLEND_OPAQUE);m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT);m.set_editor_property('two_sided',False)
coverage=E.create_material_expression(m,u.MaterialExpressionConstant);coverage.set_editor_property('r',1)
out=helper['water'](m,coverage);assert E.connect_material_property(out,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
E.recompile_material(m);assert u.EditorAssetLibrary.save_loaded_asset(m,False)
runpy.run_path(str(R/'Tools/create_regional_terrain_material.py'))
o=R/'Saved/Validation/Water-20261218';o.mkdir(parents=True,exist_ok=True)
(o/'material-import.json').write_text(json.dumps(dict(saved=True,model='Original filtered analytic wave slopes; bounded Fresnel HDR sky and scene sun reflections',wave_lengths_m=[34,11,3.2,.8],environment_reflection=True,dynamic_object_reflection=False,per_frame_capture=False,new_geometry=False,sky_license='CC0-1.0',sky_sha256='99451201586489ef3288c97bfac2a2ac232a5491c51a1faf0ec8ea39f3ccd533'),indent=2),encoding='utf-8')
u.log('FILTERED_WATER_MATERIALS_SAVED')
