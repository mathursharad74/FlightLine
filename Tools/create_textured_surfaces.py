import unreal as u
from pathlib import Path
R=Path(__file__).resolve().parents[1];folder=R/'SourceAssets/SurfaceTextures'
E=u.MaterialEditingLibrary;dest='/Game/Flightline/Textures';tasks=[]
for file,name,gray in [('asphalt-aggregate.png','T_AsphaltAggregate',False),('asphalt-macro.png','T_AsphaltMacro',False),('coast-white.png','T_CoastWhite',True),('runway-rubber.png','T_RunwayRubber',True)]:
 task=u.AssetImportTask();task.set_editor_property('filename',str(folder/file));task.set_editor_property('destination_path',dest);task.set_editor_property('destination_name',name);task.set_editor_property('automated',True);task.set_editor_property('replace_existing',True);task.set_editor_property('save',True);u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task]);t=u.load_asset(dest+'/'+name);assert t
 t.set_editor_property('srgb',not gray);t.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_GRAYSCALE if gray else u.TextureCompressionSettings.TC_DEFAULT);t.set_editor_property('mip_gen_settings',u.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE);t.set_editor_property('address_x',u.TextureAddress.TA_CLAMP if gray else u.TextureAddress.TA_WRAP);t.set_editor_property('address_y',u.TextureAddress.TA_CLAMP if gray else u.TextureAddress.TA_WRAP);assert u.EditorAssetLibrary.save_loaded_asset(t,False)
def make(name,runway=False):
 m=u.load_asset('/Game/Flightline/Materials/'+name);assert m;E.delete_all_material_expressions(m);m.set_editor_property('shading_model',u.MaterialShadingModel.MSM_DEFAULT_LIT);m.set_editor_property('blend_mode',u.BlendMode.BLEND_OPAQUE if runway else u.BlendMode.BLEND_MASKED)
 def n(c):return E.create_material_expression(m,c)
 def link(a,p,b,q):assert E.connect_material_expressions(a,p,b,q),(str(type(a)),p,str(type(b)),q)
 def scalar(value):v=n(u.MaterialExpressionConstant);v.set_editor_property('r',value);return v
 def mul(a,b):v=n(u.MaterialExpressionMultiply);link(a,'',v,'A');link(b,'',v,'B');return v
 pos=n(u.MaterialExpressionWorldPosition);xy=n(u.MaterialExpressionComponentMask)
 for k,v in [('r',True),('g',True),('b',False),('a',False)]:xy.set_editor_property(k,v)
 link(pos,'',xy,'')
 textures=[]
 for asset,scale in [('T_AsphaltAggregate',1/400),('T_AsphaltMacro',1/6400)]:
  t=n(u.MaterialExpressionTextureSample);t.set_editor_property('texture',u.load_asset(dest+'/'+asset));t.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_COLOR);uv=mul(xy,scalar(scale));link(uv,'',t,'');textures.append(t)
 tone=n(u.MaterialExpressionConstant3Vector);tone.set_editor_property('constant',u.LinearColor(.056,.060,.066,1) if runway else u.LinearColor(.018,.018,.018,1));base=mul(mul(textures[0],textures[1]),tone)
 if runway:
  t=n(u.MaterialExpressionTextureSample);t.set_editor_property('texture',u.load_asset(dest+'/T_RunwayRubber'));t.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE);p=n(u.MaterialExpressionScalarParameter);p.set_editor_property('parameter_name','RunwayWear');p.set_editor_property('default_value',0);strength=mul(t,p);blend=n(u.MaterialExpressionLinearInterpolate);blend.set_editor_property('const_a',1);blend.set_editor_property('const_b',.55);link(strength,'',blend,'Alpha');base=mul(base,blend)
 else:
  p=n(u.MaterialExpressionScalarParameter);p.set_editor_property('parameter_name','RoadVisible');p.set_editor_property('default_value',1);assert E.connect_material_property(p,'',u.MaterialProperty.MP_OPACITY_MASK)
 assert E.connect_material_property(base,'',u.MaterialProperty.MP_BASE_COLOR);assert E.connect_material_property(scalar(.97 if runway else 1),'',u.MaterialProperty.MP_ROUGHNESS);assert E.connect_material_property(scalar(0),'',u.MaterialProperty.MP_SPECULAR);E.set_material_usage(m,u.MaterialUsage.MATUSAGE_NANITE);E.recompile_material(m);assert u.EditorAssetLibrary.save_loaded_asset(m,False)
make('M_HighwayAsphalt')
# The runway-specific builder owns physical paving scale, wear and paint.
import runpy
runpy.run_path(str(R/'Tools/create_runway_surfaces.py'))
u.log('TEXTURED_ASPHALT_SAVED: world4m/64m, complete mips, no normals, stable road visibility mask')
