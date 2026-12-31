"""Import CC0 cabin PBR maps and create shadow-receiving cockpit materials."""
import json
from pathlib import Path
import unreal as u

root=Path(u.Paths.project_dir()).resolve()
folder='/Game/Flightline/Materials'
tools=u.AssetToolsHelpers.get_asset_tools()
edit=u.MaterialEditingLibrary
source=root/'SourceAssets/CockpitTextures'
textures={}
for row in json.loads((source/'manifest.json').read_text(encoding='utf-8-sig')):
    name='T_C172_'+Path(row['file']).stem
    task=u.AssetImportTask()
    for key,value in dict(filename=str(source/row['file']),destination_path=folder,destination_name=name,automated=True,replace_existing=True,save=True).items():task.set_editor_property(key,value)
    tools.import_asset_tasks([task])
    tex=u.load_asset(folder+'/'+name)
    if not tex:raise RuntimeError('No texture '+name)
    tex.set_editor_property('srgb',row['role']=='Diffuse')
    if row['role']=='nor_gl':
        tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property('flip_green_channel',True)
    elif row['role']=='Rough':tex.set_editor_property('compression_settings',u.TextureCompressionSettings.TC_MASKS)
    u.EditorAssetLibrary.save_loaded_asset(tex,False)
    textures[(row['asset'],row['role'])]=tex

def expression(mat,kind,x=0,y=0):return edit.create_material_expression(mat,kind,x,y)
def build(name,color,roughness,metallic=0,texture_asset=None,texture_scale=1):
    mat=u.load_asset(folder+'/'+name)
    if not mat:mat=tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    edit.delete_all_material_expressions(mat)
    mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_DEFAULT_LIT)
    mat.set_editor_property('two_sided',True)
    c=expression(mat,u.MaterialExpressionVectorParameter,-600,0)
    c.set_editor_property('parameter_name','Color');c.set_editor_property('default_value',u.LinearColor(*color,1))
    edit.connect_material_property(c,'RGB',u.MaterialProperty.MP_BASE_COLOR)
    for prop,value in [(u.MaterialProperty.MP_ROUGHNESS,roughness),(u.MaterialProperty.MP_METALLIC,metallic)]:
        node=expression(mat,u.MaterialExpressionConstant,-300,240);node.set_editor_property('r',value);edit.connect_material_property(node,'',prop)
    if texture_asset:
        uv=expression(mat,u.MaterialExpressionTextureCoordinate,-800,400)
        uv.set_editor_property('u_tiling',texture_scale);uv.set_editor_property('v_tiling',texture_scale)
        for role,prop,sampler in [('Diffuse',u.MaterialProperty.MP_BASE_COLOR,u.MaterialSamplerType.SAMPLERTYPE_COLOR),('nor_gl',u.MaterialProperty.MP_NORMAL,u.MaterialSamplerType.SAMPLERTYPE_NORMAL),('Rough',u.MaterialProperty.MP_ROUGHNESS,u.MaterialSamplerType.SAMPLERTYPE_MASKS)]:
            sample=expression(mat,u.MaterialExpressionTextureSample,-500,400)
            sample.set_editor_property('texture',textures[(texture_asset,role)]);sample.set_editor_property('sampler_type',sampler)
            edit.connect_material_expressions(uv,'',sample,'Coordinates')
            if role=='Diffuse':
                mul=expression(mat,u.MaterialExpressionMultiply,-200,0);edit.connect_material_expressions(sample,'RGB',mul,'A');edit.connect_material_expressions(c,'RGB',mul,'B');edit.connect_material_property(mul,'',prop)
            else:edit.connect_material_property(sample,'RGB' if role=='nor_gl' else 'R',prop)
    edit.recompile_material(mat);u.EditorAssetLibrary.save_loaded_asset(mat,False)

build('M_C172Panel',(.56,.52,.42),.64)
build('M_C172Vinyl',(.07,.07,.065),.62,texture_asset='fabric_leather_02',texture_scale=3)
build('M_C172Trim',(.44,.40,.31),.76)
build('M_C172Metal',(.48,.50,.51),.28,.85)
build('M_C172Fabric',(.56,.52,.43),.95,texture_asset='dirty_carpet',texture_scale=2)
build('M_C172Glass',(.025,.035,.04),.08)

# Keep the instrument ink exposure-corrected, but mask everything outside the
# actual instrument faces so the physical panel can receive sunlight/shadows.
face=u.load_asset(folder+'/M_CockpitFace')
if not face:face=tools.create_asset('M_CockpitFace',folder,u.Material,u.MaterialFactoryNew())
edit.delete_all_material_expressions(face)
face.set_editor_property('shading_model',u.MaterialShadingModel.MSM_UNLIT)
face.set_editor_property('blend_mode',u.BlendMode.BLEND_MASKED)
face.set_editor_property('opacity_mask_clip_value',.05)
face.set_editor_property('two_sided',True)
sample=expression(face,u.MaterialExpressionTextureSampleParameter2D,-400,0)
sample.set_editor_property('parameter_name','GaugeTexture');sample.set_editor_property('texture',u.load_asset('/Engine/EngineResources/WhiteSquareTexture'))
inverse=expression(face,u.MaterialExpressionEyeAdaptationInverse,-200,0)
inputs=edit.get_material_expression_input_names(inverse)
if not edit.connect_material_expressions(sample,'RGB',inverse,str(inputs[0])):raise RuntimeError('Exposure compensation failed')
edit.connect_material_property(inverse,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
edit.connect_material_property(sample,'A',u.MaterialProperty.MP_OPACITY_MASK)
edit.recompile_material(face);u.EditorAssetLibrary.save_loaded_asset(face,False)
u.log('C172 cockpit materials built with CC0 cabin textures and masked live faces')
# Subtle high-frequency panel grain; preserve the readable cream painted finish.
panel=u.load_asset(folder+'/M_C172Panel')
uv=expression(panel,u.MaterialExpressionTextureCoordinate,-800,650)
uv.set_editor_property('u_tiling',12);uv.set_editor_property('v_tiling',6)
normal=expression(panel,u.MaterialExpressionTextureSample,-500,650)
normal.set_editor_property('texture',textures[('fabric_leather_02','nor_gl')]);normal.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
edit.connect_material_expressions(uv,'',normal,'Coordinates')
flat=expression(panel,u.MaterialExpressionConstant3Vector,-500,820);flat.set_editor_property('constant',u.LinearColor(0,0,1,1))
blend=expression(panel,u.MaterialExpressionLinearInterpolate,-200,650)
blend.set_editor_property('const_alpha',.06)
edit.connect_material_expressions(flat,'',blend,'A');edit.connect_material_expressions(normal,'RGB',blend,'B');edit.connect_material_property(blend,'',u.MaterialProperty.MP_NORMAL)
edit.recompile_material(panel);u.EditorAssetLibrary.save_loaded_asset(panel,False)

# Thin transparent cabin/gauge glass with stronger reflections at grazing angles.
for name,tint,rough in [('M_C172Window',(.8,.9,1),.12),('M_C172GaugeLens',(.12,.14,.15),.12)]:
    mat=u.load_asset(folder+'/'+name)
    if not mat:mat=tools.create_asset(name,folder,u.Material,u.MaterialFactoryNew())
    edit.delete_all_material_expressions(mat)
    mat.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property('shading_model',u.MaterialShadingModel.MSM_DEFAULT_LIT)
    mat.set_editor_property('two_sided',True)
    mode=getattr(u.TranslucencyLightingMode,'TLM_SURFACE_PER_PIXEL_LIGHTING',None)
    if mode is not None:mat.set_editor_property('translucency_lighting_mode',mode)
    color=expression(mat,u.MaterialExpressionConstant3Vector,-400,0);color.set_editor_property('constant',u.LinearColor(*tint,1));edit.connect_material_property(color,'',u.MaterialProperty.MP_BASE_COLOR)
    r=expression(mat,u.MaterialExpressionConstant,-400,150);r.set_editor_property('r',rough);edit.connect_material_property(r,'',u.MaterialProperty.MP_ROUGHNESS)
    spec=expression(mat,u.MaterialExpressionConstant,-400,220);spec.set_editor_property('r',.1 if name=='M_C172Window' else .5);edit.connect_material_property(spec,'',u.MaterialProperty.MP_SPECULAR)
    fresnel=expression(mat,u.MaterialExpressionFresnel,-650,300)
    opacity=expression(mat,u.MaterialExpressionMultiply,-400,300);opacity.set_editor_property('const_b',.025 if name=='M_C172Window' else .12);edit.connect_material_expressions(fresnel,'',opacity,'A')
    base=expression(mat,u.MaterialExpressionAdd,-200,300);base.set_editor_property('const_b',.002 if name=='M_C172Window' else .018);edit.connect_material_expressions(opacity,'',base,'A');edit.connect_material_property(base,'',u.MaterialProperty.MP_OPACITY)
    edit.recompile_material(mat);u.EditorAssetLibrary.save_loaded_asset(mat,False)
u.log('C172 panel grain and thin cockpit glass saved')

# Fine matte off-white headliner: use micrograin normal, not coarse carpet color.
build('M_C172Headliner',(.68,.65,.56),.9)
headliner=u.load_asset(folder+'/M_C172Headliner')
uv=expression(headliner,u.MaterialExpressionTextureCoordinate,-800,450);uv.set_editor_property('u_tiling',14);uv.set_editor_property('v_tiling',14)
normal=expression(headliner,u.MaterialExpressionTextureSample,-600,450);normal.set_editor_property('texture',textures[('fabric_leather_02','nor_gl')]);normal.set_editor_property('sampler_type',u.MaterialSamplerType.SAMPLERTYPE_NORMAL);edit.connect_material_expressions(uv,'',normal,'Coordinates')
flat=expression(headliner,u.MaterialExpressionConstant3Vector,-600,600);flat.set_editor_property('constant',u.LinearColor(0,0,1,1))
blend=expression(headliner,u.MaterialExpressionLinearInterpolate,-300,450);blend.set_editor_property('const_alpha',.1);edit.connect_material_expressions(flat,'',blend,'A');edit.connect_material_expressions(normal,'RGB',blend,'B');edit.connect_material_property(blend,'',u.MaterialProperty.MP_NORMAL)
edit.recompile_material(headliner);u.EditorAssetLibrary.save_loaded_asset(headliner,False)
u.log('Fine matte C172 headliner saved')

