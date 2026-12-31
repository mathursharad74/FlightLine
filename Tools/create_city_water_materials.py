import unreal as u,json
from pathlib import Path
edit=u.MaterialEditingLibrary;folder='/Game/Flightline/Materials';tools=u.AssetToolsHelpers.get_asset_tools()
def material(name):
 m=u.load_asset(folder+'/'+name) or tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
 edit.delete_all_material_expressions(m);m.set_editor_property('blend_mode',u.BlendMode.BLEND_OPAQUE);m.set_editor_property('two_sided',False)
 return m
def node(m,cls,x=0,y=0):return edit.create_material_expression(m,cls,x,y)
def color(m,rgb,x=-600,y=0):
 n=node(m,u.MaterialExpressionConstant3Vector,x,y);n.set_editor_property('constant',u.LinearColor(*rgb,1));return n
def scalar(m,v,x=-600,y=200):
 n=node(m,u.MaterialExpressionConstant,x,y);n.set_editor_property('r',v);return n
def connect(a,p,b,q):assert edit.connect_material_expressions(a,p,b,q)
def output(a,p,m,prop):assert edit.connect_material_property(a,p,prop)
rows=[]
for kind,rgb,rough in [('Brick',(.42,.13,.065),.86),('Stone',(.43,.36,.25),.9),('Glass',(.045,.135,.19),.52),('Roof',(.065,.085,.105),.92)]:
 m=material('M_'+kind);m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_DEFAULT_LIT)
 base=color(m,rgb);t=u.load_asset(folder+'/T_Facade_'+kind)
 if t:
  t.set_editor_property('filter',u.TextureFilter.TF_TRILINEAR);t.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE);u.EditorAssetLibrary.save_loaded_asset(t,False)
  sample=node(m,u.MaterialExpressionTextureSample,-600,-200);sample.set_editor_property('texture',t);sample.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_COLOR)
  blend=node(m,u.MaterialExpressionLinearInterpolate,-250,0);blend.set_editor_property('const_alpha',.62);connect(sample,'RGB',blend,'A');connect(base,'',blend,'B');base=blend
 output(base,'',m,u.MaterialProperty.MP_BASE_COLOR);output(scalar(m,rough),'',m,u.MaterialProperty.MP_ROUGHNESS);output(scalar(m,.25),'',m,u.MaterialProperty.MP_SPECULAR)
 edit.set_material_usage(m,u.MaterialUsage.MATUSAGE_NANITE);edit.recompile_material(m);assert u.EditorAssetLibrary.save_loaded_asset(m,False)
 rows.append(dict(material=kind,color_linear=rgb,roughness=rough,source='Original material-class palette; existing original procedural facade textures'))
import runpy
runpy.run_path(str(Path(__file__).resolve().parent/'create_water_materials.py'))
root=Path(u.Paths.project_dir())/'Saved/Validation/WaterCity-20261215';root.mkdir(parents=True,exist_ok=True)
(root/'materials.json').write_text(json.dumps(dict(buildings=rows,water='Filtered analytic water slopes with reflected licensed HDR sky and scene sun; see Water-20261218 reports. Dynamic object reflections are not implemented.'),indent=2))
u.log('CITY_WATER_MATERIALS_SAVED: colored opaque buildings and stable water')
